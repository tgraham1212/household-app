"""What the accounts and holdings views are given. Transactions are given by
`household.cashflow.views`, with their categories.

These only read the open profile, apart from `set_kind`, which records the
owner's choice of an account's kind. An investment account also carries whether
it is Retirement or Brokerage (`household.investments.accounts`). Amounts leave
as whole minor units with a currency, or as nothing at all when the institution
gave none (requirements 4.3 and 10.9).
"""

from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal

from household.calculations import net_worth_history as nw
from household.connections import convert
from household.connections.store import ConnectionProblem
from household.investments import accounts as investment_accounts
from household.protection.opened import OpenProfile

# The order the kinds are shown in.
KIND_ORDER = {kind: place for place, kind in enumerate(convert.KINDS)}


def money(minor: int | None, currency: str | None) -> dict | None:
    if minor is None or currency is None:
        return None
    return {"minor": minor, "currency": currency}


_ACCOUNT = (
    "SELECT accounts.id, accounts.name, accounts.kind, accounts.kind_set_by_owner,"
    " accounts.mask, accounts.reported_type, accounts.reported_subtype, accounts.investment_type,"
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
        # Retirement or Brokerage, for an investment account only (requirement 12.8).
        "investment_type": (
            investment_accounts.type_of(row["reported_subtype"], row["investment_type"])
            if row["kind"] == "investment"
            else None
        ),
        "investment_type_set_by_owner": row["investment_type"] is not None,
    }


MONTHS = 12
CURRENCY = nw.CURRENCY


def _month_key(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def _months_ending(today: date) -> list[tuple[str, date]]:
    """The last 12 months, oldest first, each with its last day; this month's is today."""
    found = []
    for back in range(MONTHS - 1, 0, -1):
        number = today.year * 12 + today.month - 1 - back
        year, month = number // 12, number % 12 + 1
        found.append((f"{year:04d}-{month:02d}", _month_end(year, month)))
    return [*found, (_month_key(today), today)]


def _worked(profile: OpenProfile, today: date) -> dict[int, nw.Account]:
    """Each account as the net worth view works it, with the investment accounts' rebuilt
    histories (Calc 11) handed in."""
    from household.investments import views as investment_views  # a cycle if read at the top

    histories = investment_views.histories(profile, today)
    with profile.read() as connection:
        found, _ = nw.load(connection, histories)
    return {account.id: account for account in found}


def _months_of(account: nw.Account | None, today: date) -> list[tuple[str, int]]:
    """An account's month-end balances over the last 12 months, oldest first, ending with this
    month at the latest balance (Calc 17). They begin at the later of 12 months ago and the
    account's first day of history, its first transaction or first recorded balance. A month
    that Calc 17 only holds flat, as before its history begins, is not shown."""
    if account is None or not account.balances:
        return []
    first = min([*account.balances, *(on for on, _ in account.transactions)])[:7]
    found = []
    for month, last_day in _months_ending(today)[:-1]:
        if month < first:
            continue
        part = nw.part_of(account, last_day.isoformat())
        if part.minor is not None and not part.held:
            found.append((month, part.minor))
    latest = account.balances[max(account.balances)]
    return [*found, (_month_key(today), latest)]


def _change(months: list[tuple[str, int]]) -> float | None:
    """The latest balance over the first, less 1, in percent to 0.1."""
    if len(months) < 2 or months[0][1] == 0:
        return None
    first, last = months[0][1], months[-1][1]
    return float((Decimal(last - first) * 100 / abs(Decimal(first))).quantize(Decimal("0.1")))


def accounts(profile: OpenProfile, today: date) -> list[dict]:
    """Every account, by kind then name, with its latest balance and that balance's date,
    how many transactions it holds (requirement 11.37), and its month-end balances over
    12 months with their change (requirement 10.13)."""
    worked = _worked(profile, today)
    with profile.read() as connection:
        counts = {
            row["account_id"]: row["n"]
            for row in connection.execute(
                "SELECT account_id, COUNT(*) AS n FROM transactions GROUP BY account_id"
            )
        }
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
            account["transactions"] = counts.get(row["id"], 0)
            months = _months_of(worked.get(row["id"]), today)
            # Oldest first, ending with this month: {"month": "YYYY-MM", "balance": money}.
            account["months"] = [
                {"month": month, "balance": money(minor, CURRENCY)} for month, minor in months
            ]
            # The change over those months, in percent to 0.1, or None.
            account["change"] = _change(months)
            found.append(account)
    return sorted(
        found,
        key=lambda a: (KIND_ORDER[a["kind"]], (a["institution"] or "").lower(), a["name"].lower()),
    )


def account_months(profile: OpenProfile, account_id: int, today: date) -> dict:
    """One account's last 12 months, newest first: its money in, money out and balance at
    each month's end, the current month so far (requirement 10.28). Only posted transactions
    count, in the Register's signs, so a card's payments are money in and its charges out."""
    with profile.read() as connection:
        found = connection.execute("SELECT 1 FROM accounts WHERE id = ?", (account_id,))
        if found.fetchone() is None:
            raise ConnectionProblem("missing", "There is no such account.")
        holds = connection.execute(
            "SELECT 1 FROM transactions WHERE account_id = ? LIMIT 1", (account_id,)
        ).fetchone()
    account = _worked(profile, today).get(account_id)
    months = _months_of(account, today)
    this_month = _month_key(today)
    # Each month: {"month", "in", "out", "balance", "so_far"}; in and out are None for an
    # account that holds no transactions.
    shown = []
    for month, minor in reversed(months):
        amounts = [
            amount for on, amount in (account.transactions if account else []) if on[:7] == month
        ]
        shown.append(
            {
                "month": month,
                "in": money(sum(a for a in amounts if a > 0), CURRENCY) if holds else None,
                "out": money(sum(a for a in amounts if a < 0), CURRENCY) if holds else None,
                "balance": money(minor, CURRENCY),
                "so_far": month == this_month,
            }
        )
    return {"account_id": account_id, "months": shown}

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
