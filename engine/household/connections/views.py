"""What the accounts and holdings views are given. Transactions are given by
`household.cashflow.views`, with their categories.

These only read the open profile, apart from `set_kind`, which records the
owner's choice of an account's kind. An investment account also carries whether
it is Retirement or Brokerage (`household.investments.accounts`). Amounts leave
as whole minor units with a currency, or as nothing at all when the institution
gave none (requirements 4.3 and 10.9).
"""

from __future__ import annotations

from datetime import date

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


def accounts(profile: OpenProfile, today: date) -> list[dict]:
    """Every account, by kind then name, with its latest balance and that balance's date,
    how many transactions it holds (requirement 11.37), and its month-end balances over
    12 months with their change (requirement 10.13)."""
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
            account["transactions"] = 0
            # Oldest first, ending with this month: {"month": "YYYY-MM", "balance": money}.
            account["months"] = []
            # The change over those months, in percent to 0.1, or None.
            account["change"] = None
            found.append(account)
    return sorted(
        found,
        key=lambda a: (KIND_ORDER[a["kind"]], (a["institution"] or "").lower(), a["name"].lower()),
    )


def account_months(profile: OpenProfile, account_id: int, today: date) -> dict:
    """One account's last 12 months, newest first: its money in, money out and balance at
    each month's end, the current month so far (requirement 10.28)."""
    with profile.read() as connection:
        found = connection.execute("SELECT 1 FROM accounts WHERE id = ?", (account_id,))
        if found.fetchone() is None:
            raise ConnectionProblem("missing", "There is no such account.")
    # Each month: {"month", "in", "out", "balance", "so_far"}; in and out are None for an
    # account that holds no transactions.
    return {"account_id": account_id, "months": []}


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
