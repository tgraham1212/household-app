"""The refresh: read every connection, then store what was read (requirement 10.4).

For each connection in turn the refresh asks Plaid for the login's state,
its accounts and balances, the transactions since the stored bookmark, and,
where the connection has such accounts, positions, investment activity and
card and loan details. Everything read is held in memory until every
connection has been tried. Then:

- if anything differs from what the profile holds, one safety copy is made
  and everything is written and saved in one go (requirement 9.4);
- if nothing differs, only the times of the refresh are written;
- a connection that failed contributes nothing and keeps its earlier data and
  bookmark (requirement 10.6);
- if the profile was closed meanwhile, or Plaid could not be reached at all,
  nothing is written.

After the connections, and before anything is stored, the refresh reads
market prices from Tiingo for the days no one priced (investments/market.py,
requirements 12.1 to 12.6 and 12.43); they are stored in the same save. The
running app counts Tiingo requests across refreshes (12.5).

Then it asks RentCast for the value of each property due for one (real_estate/reading.py,
requirements 13.4 to 13.9), counting each request on this PC before it is sent, and reads
Zillow's home value index when it is due (13.11); both are stored in the same save.

One refresh runs at a time, in a background worker (`Refresher`).
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta

from household.connections import store
from household.connections.store import ConnectionProblem
from household.investments import market
from household.profiles import ProfileStore
from household.protection import NotOpen, ProtectionError
from household.protection.opened import OpenProfile
from household.real_estate import reading as home_reading
from household.sources.base import (
    CouldNotReach,
    NeedsSignIn,
    NotReady,
    Refused,
    SourceError,
)
from household.sources.plaid import SIGN_IN_CODES, PlaidSource

# Every refresh asks for this many days of investment activity: Plaid can add older items
# after the first refresh (requirement 10.17).
ACTIVITY_DAYS = 730
# Refusals of one part (investments, or card and loan details) that leave the rest of the
# connection readable: the institution does not offer the part, or it is not collected yet.
_PART_NOT_GIVEN = {
    "PRODUCTS_NOT_SUPPORTED",
    "NO_INVESTMENT_ACCOUNTS",
    "NO_LIABILITY_ACCOUNTS",
    "ADDITIONAL_CONSENT_REQUIRED",
}

UNREACHABLE = "Plaid could not be reached."
LOCKED = "The profile was locked, so nothing was stored."


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class _Failed(Exception):
    def __init__(self, outcome: str, code: str | None, message: str) -> None:
        super().__init__(message)
        self.outcome, self.code = outcome, code


# -- reading (nothing is stored here) -------------------------------------------


def _part(read: Callable[[], list[dict]], notes: list[str], name: str) -> list[dict] | None:
    """Read one optional part. A part that is not given is noted, not a failure."""
    try:
        return read()
    except NotReady:
        notes.append(f"{name}: not ready yet at Plaid; a later refresh will have it")
    except Refused as error:
        if error.code not in _PART_NOT_GIVEN:
            raise
        notes.append(f"{name}: not given by this institution")
    return None


def _read(source: PlaidSource, row: dict, today: date) -> dict:
    login = source.fetch_login()
    extra = store.other_products(login)
    if extra:
        raise _Failed(
            "not_read_only",
            ", ".join(extra),
            f"Not read: the login now carries {', '.join(extra)}, and only read access "
            "is accepted.",
        )
    if login["error_code"] in SIGN_IN_CODES:
        raise NeedsSignIn("The institution asks for a new sign-in.", login["error_code"])
    notes: list[str] = []
    accounts = source.fetch_accounts()
    changes = source.fetch_transaction_changes(row["transactions_bookmark"])
    if not changes["complete"]:
        notes.append("Older transactions are still arriving at Plaid; refresh again later")
    kinds = {account["kind"] for account in accounts}
    positions = activity = details = None
    if "investment" in kinds:
        positions = _part(source.fetch_holdings, notes, "Positions")
        start = today - timedelta(days=ACTIVITY_DAYS)
        activity = _part(
            lambda: source.fetch_investment_activity(start, today), notes, "Investment activity"
        )
    if kinds & {"credit_card", "loan"}:
        details = _part(source.fetch_liabilities, notes, "Card and loan details")
    return {
        "login": login,
        "accounts": accounts,
        "changes": changes,
        "positions": positions,
        "activity": activity,
        "details": details,
        "notes": notes,
        "skipped": source.skipped,
    }


# -- storing --------------------------------------------------------------------


def _same(existing, values: dict) -> bool:
    return existing is not None and all(existing[key] == value for key, value in values.items())


def _put(connection, table: str, key: dict, values: dict) -> bool:
    """Make the row with `key` hold `values`. Returns whether anything was written."""
    where = " AND ".join(f"{column} IS ?" for column in key)
    existing = connection.execute(
        f"SELECT * FROM {table} WHERE {where}", tuple(key.values())  # noqa: S608 - fixed names
    ).fetchone()
    if _same(existing, values):
        return False
    if existing is None:
        columns = [*key, *values]
        connection.execute(
            f"INSERT INTO {table} ({', '.join(columns)})"  # noqa: S608 - fixed names
            f" VALUES ({', '.join('?' for _ in columns)})",
            (*key.values(), *values.values()),
        )
    else:
        connection.execute(
            f"UPDATE {table} SET {', '.join(f'{c} = ?' for c in values)}"  # noqa: S608
            f" WHERE {where}",
            (*values.values(), *key.values()),
        )
    return True


def _security_id(connection, security: dict, counts: dict) -> int:
    values = {
        "ticker": security["ticker"],
        "name": security["name"],
        "kind": security["kind"],
        "currency": security["currency"],
        "cash_like": None if security["cash_like"] is None else int(security["cash_like"]),
    }
    key = {"source_id": security["source_id"]}
    counts["written"] += _put(connection, "securities", key, values)
    return connection.execute(
        "SELECT id FROM securities WHERE source_id = ?", (security["source_id"],)
    ).fetchone()["id"]


def _transaction_values(record: dict) -> dict:
    return {
        "posted_on": record["posted_on"],
        "description": record["description"],
        "amount_minor": record["amount_minor"],
        "currency": record["currency"],
        "pending": int(record["pending"]),
        "purchased_on": record["purchased_on"],
        "merchant": record["merchant"],
        "category": record["category"],
        "subcategory": record["subcategory"],
        "channel": record["channel"],
    }


def _store(connection, row: dict, reading: dict, today: date, counts: dict) -> None:
    """Write one connection's reading. `counts` gains what was written."""
    on = today.isoformat()
    account_ids: dict[str, int] = {}
    for account in reading["accounts"]:
        key = {"connection_id": row["id"], "source_id": account["source_id"]}
        existing = connection.execute(
            "SELECT id, kind, kind_set_by_owner FROM accounts"
            " WHERE connection_id = ? AND source_id = ?",
            tuple(key.values()),
        ).fetchone()
        # The owner's choice of kind is kept (requirement 10.10).
        kind = existing["kind"] if existing and existing["kind_set_by_owner"] else account["kind"]
        counts["written"] += _put(
            connection,
            "accounts",
            key,
            {
                "name": account["name"],
                "kind": kind,
                "currency": account["currency"],
                "official_name": account["official_name"],
                "mask": account["mask"],
                "reported_type": account["reported_type"],
                "reported_subtype": account["reported_subtype"],
            },
        )
        account_id = connection.execute(
            "SELECT id FROM accounts WHERE connection_id = ? AND source_id = ?",
            tuple(key.values()),
        ).fetchone()["id"]
        account_ids[account["source_id"]] = account_id
        # One balance record per account per day; a later read replaces it (10.8).
        counts["written"] += _put(
            connection,
            "balances",
            {"account_id": account_id, "on_date": on},
            {
                "current_minor": account["current_minor"],
                "available_minor": account["available_minor"],
                "limit_minor": account["limit_minor"],
                "currency": account["currency"],
            },
        )
    counts["accounts"] += len(account_ids)
    if not account_ids:
        return
    marks = ", ".join("?" for _ in account_ids)
    ours = tuple(account_ids.values())

    def drop(source_id: str) -> int:
        return connection.execute(
            f"DELETE FROM transactions WHERE source_id = ? AND account_id IN ({marks})",  # noqa: S608
            (source_id, *ours),
        ).rowcount

    changes = reading["changes"]
    for record in [*changes["added"], *changes["changed"]]:
        account_id = account_ids.get(record["account_source_id"])
        if account_id is None:
            counts["skipped"] += 1
            continue
        carried = None
        if record["replaces"]:
            # The posted form of a payment first read as pending: the pending one goes (10.7),
            # and the owner's category change goes with it to the posted one (11.7).
            pending = connection.execute(
                f"SELECT owner_category_id FROM transactions"  # noqa: S608 - fixed names
                f" WHERE source_id = ? AND account_id IN ({marks})",
                (record["replaces"], *ours),
            ).fetchone()
            carried = pending["owner_category_id"] if pending else None
            drop(record["replaces"])
        key = {"account_id": account_id, "source_id": record["source_id"]}
        counts["transactions"] += _put(connection, "transactions", key, _transaction_values(record))
        if carried is not None:
            connection.execute(
                "UPDATE transactions SET owner_category_id = ?"
                " WHERE account_id = ? AND source_id = ? AND owner_category_id IS NULL",
                (carried, account_id, record["source_id"]),
            )
    for source_id in changes["withdrawn"]:
        counts["withdrawn"] += drop(source_id)

    if reading["positions"] is not None:
        by_account: dict[int, dict[int, dict]] = {
            account_id: {}
            for source_id, account_id in account_ids.items()
            if any(a["source_id"] == source_id and a["kind"] == "investment"
                   for a in reading["accounts"])
        }
        for position in reading["positions"]:
            account_id = account_ids.get(position["account_source_id"])
            if account_id is None:
                counts["skipped"] += 1
                continue
            security_id = _security_id(connection, position["security"], counts)
            by_account.setdefault(account_id, {})[security_id] = {
                "quantity": position["quantity"],
                "price": position["price"],
                "price_on": position["price_on"],
                "value_minor": position["value_minor"],
                "cost_basis_minor": position["cost_basis_minor"],
                "currency": position["currency"],
            }
        for account_id, held in by_account.items():
            # One record per position per day: today's are replaced as a set (10.8).
            stored = {
                found["security_id"]: found
                for found in connection.execute(
                    "SELECT * FROM positions WHERE account_id = ? AND on_date = ?",
                    (account_id, on),
                )
            }
            if stored.keys() == held.keys() and all(
                _same(stored[security_id], values) for security_id, values in held.items()
            ):
                continue
            connection.execute(
                "DELETE FROM positions WHERE account_id = ? AND on_date = ?", (account_id, on)
            )
            for security_id, values in held.items():
                _put(
                    connection,
                    "positions",
                    {"account_id": account_id, "security_id": security_id, "on_date": on},
                    values,
                )
            counts["written"] += 1
        counts["positions"] += sum(len(held) for held in by_account.values())

    for item in reading["activity"] or []:
        account_id = account_ids.get(item["account_source_id"])
        if account_id is None:
            counts["skipped"] += 1
            continue
        security = item["security"]
        counts["activity"] += _put(
            connection,
            "investment_activity",
            {"account_id": account_id, "source_id": item["source_id"]},
            {
                "security_id": _security_id(connection, security, counts) if security else None,
                "on_date": item["on"],
                "kind": item["kind"],
                "subkind": item["subkind"],
                "quantity": item["quantity"],
                "price": item["price"],
                "amount_minor": item["amount_minor"],
                "fees_minor": item["fees_minor"],
                "currency": item["currency"],
                "description": item["description"],
            },
        )

    for details in reading["details"] or []:
        account_id = account_ids.get(details["account_source_id"])
        if account_id is None:
            counts["skipped"] += 1
            continue
        table = "card_details" if details["details_of"] == "card" else "loan_details"
        values = {
            key: value
            for key, value in details.items()
            if key not in ("details_of", "account_source_id")
        }
        counts["written"] += _put(connection, table, {"account_id": account_id}, values)


def _summary(counts: dict) -> str:
    parts = [f"{counts['accounts']} accounts"]
    if counts["transactions"]:
        parts.append(f"{counts['transactions']} new or changed transactions")
    if counts["withdrawn"]:
        parts.append(f"{counts['withdrawn']} withdrawn")
    if counts["positions"]:
        parts.append(f"{counts['positions']} positions")
    if counts["activity"]:
        parts.append(f"{counts['activity']} new or changed investment activity items")
    if counts["skipped"]:
        parts.append(f"{counts['skipped']} records skipped because they could not be read")
    return ", ".join(parts)


def refresh(
    profile: OpenProfile,
    profiles: ProfileStore,
    today: date | None = None,
    now: str | None = None,
    progress: Callable[[str], None] = lambda institution: None,
    budget: market.Budget | None = None,
    step: Callable[[str], None] = lambda text: None,
) -> dict:
    """Read every connection of the open profile and store what was read.

    Returns what happened, connection by connection. Plaid is contacted only
    from here, and only for the profile's own connections.
    """
    today = today or date.today()
    now = now or _now()
    with profile.read() as connection:
        rows = [
            dict(row)
            for row in connection.execute(
                "SELECT id, login_id, institution, transactions_bookmark FROM connections"
                " ORDER BY institution, id"
            )
        ]
    result: dict = {"at": now, "stored": False, "connections": []}
    if not rows:
        result["message"] = "There are no connections to refresh."
        return result
    keys = store.keys()

    tried: list[tuple[dict, dict | None, _Failed | None]] = []
    for row in rows:
        if profile.closed:
            raise NotOpen(LOCKED)
        progress(row["institution"])
        token = store.token_for(row["login_id"])
        if token is None:
            tried.append((row, None, _Failed("not_here", None, "Not connected on this PC.")))
            continue
        try:
            reading = _read(PlaidSource(keys, token), row, today)
            tried.append((row, reading, None))
        except _Failed as failed:
            tried.append((row, None, failed))
        except NeedsSignIn as error:
            tried.append(
                (row, None, _Failed("needs_sign_in", error.code,
                                    "The institution asks for a new sign-in. Renew it."))
            )
        except CouldNotReach:
            tried.append((row, None, _Failed("unreachable", None, UNREACHABLE)))
        except SourceError as error:
            code = error.code or "UNKNOWN"
            tried.append((row, None, _Failed("refused", code, f"Refused by Plaid ({code}).")))

    if all(failed is not None and failed.outcome == "unreachable" for _, _, failed in tried):
        result["message"] = UNREACHABLE
        result["connections"] = [
            {"institution": row["institution"], "ok": False, "message": UNREACHABLE, "notes": []}
            for row, _, _ in tried
        ]
        return result

    # Market prices, for the days no one priced (requirements 12.1 to 12.6 and 12.43).
    # Nothing is stored until the profile is changed below.
    readings = [reading for _, reading, _ in tried if reading is not None]
    with profile.read() as connection:
        known = market.what_is_known(connection, readings, today)
    if profile.closed:
        raise NotOpen(LOCKED)
    prices = market.read(known, today, datetime.fromisoformat(now), budget)
    result["prices"] = prices["message"]

    # Home values from RentCast, for the properties due (requirements 13.4 to 13.9).
    if profile.closed:
        raise NotOpen(LOCKED)
    with profile.read() as connection:
        due = home_reading.due(connection, today)
        wanted = home_reading.index_wanted(connection, today)
    estimates = home_reading.read_estimates(due, profiles, today)
    index = home_reading.read_index(wanted, step)
    result["home_values"] = home_reading.message(estimates, index)

    if profile.closed:
        raise NotOpen(LOCKED)
    with profile.change() as connection:
        written = market.store(connection, prices, today)
        written += home_reading.store_estimates(connection, estimates["estimates"])
        written += home_reading.store_index(connection, index, today)
        for row, reading, failed in tried:
            if reading is None:
                if failed.outcome != "not_here":
                    connection.execute(
                        "UPDATE connections SET tried_at = ?, outcome = ?, outcome_code = ?"
                        " WHERE id = ?",
                        (now, failed.outcome, failed.code, row["id"]),
                    )
                result["connections"].append(
                    {"institution": row["institution"], "ok": False, "message": str(failed),
                     "notes": []}
                )
                continue
            counts = dict.fromkeys(
                ("written", "accounts", "transactions", "withdrawn", "positions", "activity"), 0
            )
            counts["skipped"] = reading["skipped"]
            _store(connection, row, reading, today, counts)
            written += counts["written"] + counts["transactions"] + counts["withdrawn"]
            written += counts["activity"]
            login = reading["login"]
            connection.execute(
                "UPDATE connections SET institution = ?, permission_ends_on = ?,"
                " transactions_bookmark = ?, refreshed_at = ?, tried_at = ?, outcome = 'ok',"
                " outcome_code = NULL WHERE id = ?",
                (login["institution"], login["permission_ends_on"],
                 reading["changes"]["bookmark"], now, now, row["id"]),
            )
            result["connections"].append(
                {"institution": login["institution"], "ok": True, "message": _summary(counts),
                 "notes": reading["notes"]}
            )
        if written:
            # The file on disk is still as it was before this refresh: copy it first. If the
            # copy cannot be made, this block is undone and nothing changes (requirement 9.4).
            profiles.before_bulk_rewrite(profile.name)
            result["stored"] = True
    failed_count = sum(1 for one in result["connections"] if not one["ok"])
    read_count = len(result["connections"]) - failed_count
    result["message"] = (
        f"{read_count} of {len(result['connections'])} connections were read."
        if failed_count
        else ("Everything is up to date." if not result["stored"] else "All connections were read.")
    )
    return result


# -- the last result (requirement 10.29) -----------------------------------------


def kept_result(profile: OpenProfile) -> dict | None:
    """The latest finished refresh's result, as it was kept in the profile; None before any."""
    with profile.read() as connection:
        row = connection.execute("SELECT result FROM last_refresh WHERE id = 1").fetchone()
    return json.loads(row["result"]) if row is not None else None


def _keep(profile: OpenProfile, result: dict) -> None:
    """Keep `result` in the profile in place of the one before. Not a bulk rewrite, so no
    safety copy is made. A profile locked in the meantime keeps its earlier result."""
    try:
        with profile.change() as connection:
            connection.execute(
                "INSERT INTO last_refresh (id, at, result) VALUES (1, ?, ?)"
                " ON CONFLICT (id) DO UPDATE SET at = excluded.at, result = excluded.result",
                (result.get("at"), json.dumps(result)),
            )
    except (NotOpen, ProtectionError):
        # The result is still shown from memory; nothing else changes.
        pass


# -- the background worker ------------------------------------------------------


def _run_in_thread(work: Callable[[], None]) -> None:
    threading.Thread(target=work, name="refresh", daemon=True).start()


class Refresher:
    """Runs one refresh at a time in the background and reports how it is going."""

    def __init__(
        self,
        profiles: ProfileStore,
        today: Callable[[], date] = date.today,
        now: Callable[[], str] = _now,
        run: Callable[[Callable[[], None]], None] = _run_in_thread,
    ) -> None:
        self._profiles = profiles
        self._today, self._now, self._run = today, now, run
        self._lock = threading.Lock()
        self._state: dict = {"state": "idle"}
        # The profile whose refresh starts when the running one ends (requirement 10.30).
        self._waiting: OpenProfile | None = None
        # Tiingo requests sent in the last hour, across this app's refreshes (12.5).
        self._budget = market.Budget()

    def state(self) -> dict:
        """idle; running (with the institution in hand); or finished (with the result)."""
        with self._lock:
            return dict(self._state)

    def _set(self, **state: object) -> None:
        with self._lock:
            self._state = state

    def forget(self) -> None:
        """Drop the last result, so the next profile to be opened does not see it."""
        with self._lock:
            if self._state.get("state") != "running":
                self._state = {"state": "idle"}

    def start(self, profile: OpenProfile) -> None:
        with self._lock:
            if self._state.get("state") == "running":
                raise ConnectionProblem("busy", "A refresh is already running.")
            self._state = {"state": "running", "institution": None}
        self._run(lambda: self._work(profile))

    def start_after(self, profile: OpenProfile) -> None:
        """Start a refresh of `profile`, or, while one is running, as soon as it ends.

        For the refresh at sign-in and unlock (requirement 10.30): a refresh of a profile
        that has just locked may still be ending. Only one waits; a newer one replaces it.
        """
        with self._lock:
            if self._state.get("state") == "running":
                self._waiting = profile
                return
        self.start(profile)

    def _next(self) -> None:
        """Start the refresh that was waiting, if its profile is still open."""
        with self._lock:
            waiting, self._waiting = self._waiting, None
        if waiting is not None and not waiting.closed:
            self.start(waiting)

    def _work(self, profile: OpenProfile) -> None:
        at = self._now()
        try:
            result = refresh(
                profile,
                self._profiles,
                self._today(),
                at,
                progress=lambda institution: self._set(state="running", institution=institution),
                budget=self._budget,
                step=lambda text: self._set(state="running", institution=None, step=text),
            )
        except NotOpen:
            result = {"stored": False, "connections": [], "message": LOCKED}
        except (ConnectionProblem, ProtectionError) as error:
            result = {"stored": False, "connections": [], "message": str(error)}
        except Exception:  # noqa: BLE001 - a worker must always leave a final state
            result = {
                "stored": False,
                "connections": [],
                "message": "The refresh stopped on an unexpected error. Nothing was stored.",
            }
        # Kept in the profile, unless the profile has closed: a lock keeps the one before.
        if result["message"] != LOCKED and not profile.closed:
            result.setdefault("at", at)
            _keep(profile, result)
        self._set(state="finished", result=result)
        self._next()
