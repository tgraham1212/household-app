"""What the accounts, transactions and holdings views are given.

These only read the open profile, apart from `set_kind`, which records the
owner's choice of an account's kind. Amounts leave as whole minor units with a
currency, or as nothing at all when the institution gave none
(requirements 4.3 and 10.9).
"""

from __future__ import annotations

from household.connections import convert
from household.connections.store import ConnectionProblem
from household.protection.opened import OpenProfile

PAGE = 100
# The order the kinds are shown in.
KIND_ORDER = {kind: place for place, kind in enumerate(convert.KINDS)}


def money(minor: int | None, currency: str | None) -> dict | None:
    if minor is None or currency is None:
        return None
    return {"minor": minor, "currency": currency}


_ACCOUNT = (
    "SELECT accounts.id, accounts.name, accounts.kind, accounts.kind_set_by_owner,"
    " accounts.mask, accounts.reported_type, accounts.reported_subtype,"
    " COALESCE(connections.institution, accounts.institution) AS institution"
    " FROM accounts LEFT JOIN connections ON connections.id = accounts.connection_id"
)


def _account(row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "kind": row["kind"],
        "kind_set_by_owner": bool(row["kind_set_by_owner"]),
        "institution": row["institution"],
        "mask": row["mask"],
        "reported": row["reported_subtype"] or row["reported_type"],
    }


def accounts(profile: OpenProfile) -> list[dict]:
    """Every account, by kind then name, with its latest balance and that balance's date."""
    with profile.read() as connection:
        found = []
        for row in connection.execute(_ACCOUNT):
            latest = connection.execute(
                "SELECT * FROM balances WHERE account_id = ? ORDER BY on_date DESC LIMIT 1",
                (row["id"],),
            ).fetchone()
            account = _account(row)
            account["balance"] = latest and money(latest["current_minor"], latest["currency"])
            account["available"] = latest and money(latest["available_minor"], latest["currency"])
            account["limit"] = latest and money(latest["limit_minor"], latest["currency"])
            account["balance_on"] = latest["on_date"] if latest else None
            found.append(account)
    return sorted(
        found,
        key=lambda a: (KIND_ORDER[a["kind"]], (a["institution"] or "").lower(), a["name"].lower()),
    )


def set_kind(profile: OpenProfile, account_id: int, kind: str | None) -> None:
    """The owner sets an account's kind, which later refreshes keep (requirement 10.10).

    With no kind given, the account goes back to following what its institution reports.
    """
    if kind is not None and kind not in convert.KINDS:
        raise ConnectionProblem("invalid", f"{kind!r} is not a kind of account.")
    with profile.change() as connection:
        row = connection.execute(
            "SELECT reported_type, reported_subtype, connection_id FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()
        if row is None:
            raise ConnectionProblem("missing", "There is no such account.")
        if kind is None:
            if row["connection_id"] is None:
                raise ConnectionProblem("invalid", "This account has no institution to follow.")
            kind = convert.kind_of(row["reported_type"], row["reported_subtype"])
            chosen = 0
        else:
            chosen = 1
        connection.execute(
            "UPDATE accounts SET kind = ?, kind_set_by_owner = ? WHERE id = ?",
            (kind, chosen, account_id),
        )


def transactions(profile: OpenProfile, account_id: int | None, page: int = 1) -> dict:
    """One page of transactions, newest first, and where their history begins.

    With an account, only that account's; with none, every account's together, each
    transaction naming its account.
    """
    # Fixed text: only the question mark carries a value.
    which = "WHERE account_id = ?" if account_id is not None else "WHERE ? IS NULL"
    with profile.read() as connection:
        row = None
        if account_id is not None:
            row = connection.execute(f"{_ACCOUNT} WHERE accounts.id = ?", (account_id,)).fetchone()
            if row is None:
                raise ConnectionProblem("missing", "There is no such account.")
        total, begins = connection.execute(
            f"SELECT COUNT(*), MIN(posted_on) FROM transactions {which}",  # noqa: S608
            (account_id,),
        ).fetchone()
        pages = max(1, -(-total // PAGE))
        page = min(max(1, page), pages)
        listed = [
            {
                "id": found["id"],
                "account_id": found["account_id"],
                "posted_on": found["posted_on"],
                "description": found["description"],
                "merchant": found["merchant"],
                "category": found["category"],
                "pending": bool(found["pending"]),
                "amount": money(found["amount_minor"], found["currency"]),
            }
            for found in connection.execute(
                f"SELECT * FROM transactions {which}"  # noqa: S608
                " ORDER BY posted_on DESC, id DESC LIMIT ? OFFSET ?",
                (account_id, PAGE, (page - 1) * PAGE),
            )
        ]
    return {
        "account": _account(row) if row is not None else None,
        "transactions": listed,
        "total": total,
        "page": page,
        "pages": pages,
        "history_begins_on": begins,
    }


def holdings(profile: OpenProfile) -> list[dict]:
    """The latest positions of each investment account, largest first, with the total."""
    groups = []
    with profile.read() as connection:
        rows = connection.execute(
            f"{_ACCOUNT} WHERE accounts.kind = 'investment'"  # noqa: S608 - fixed text
            " OR accounts.id IN (SELECT account_id FROM positions)"
        ).fetchall()
        for row in rows:
            # The day of the account's latest read. A day on which it held nothing has a
            # balance record and no positions, and is rightly shown as empty.
            as_of = connection.execute(
                "SELECT MAX(on_date) FROM (SELECT on_date FROM balances WHERE account_id = :id"
                " UNION ALL SELECT on_date FROM positions WHERE account_id = :id)",
                {"id": row["id"]},
            ).fetchone()[0]
            positions = [
                {
                    "name": found["name"],
                    "symbol": found["ticker"],
                    "quantity": found["quantity"],
                    "price": found["price"],
                    "price_on": found["price_on"],
                    "currency": found["currency"],
                    "value": money(found["value_minor"], found["currency"]),
                    "cost_basis": money(found["cost_basis_minor"], found["currency"]),
                }
                for found in connection.execute(
                    "SELECT positions.*, securities.name, securities.ticker FROM positions"
                    " JOIN securities ON securities.id = positions.security_id"
                    " WHERE account_id = ? AND on_date = ?"
                    " ORDER BY value_minor IS NULL, value_minor DESC, securities.name",
                    (row["id"], as_of),
                )
            ]
            valued = [p["value"] for p in positions if p["value"] is not None]
            currencies = {value["currency"] for value in valued}
            total = (
                money(sum(value["minor"] for value in valued), currencies.pop())
                if len(currencies) == 1
                else None
            )
            groups.append({**_account(row), "as_of": as_of, "total": total, "positions": positions})
    return sorted(groups, key=lambda g: ((g["institution"] or "").lower(), g["name"].lower()))
