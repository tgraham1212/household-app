"""Net worth (Calc 9 in docs/calculations.md; requirement 11.26).

Net worth on a day is each account's latest balance on or before that day, held for most
kinds of account and owed for credit cards and loans, plus each property's value.
"""

from __future__ import annotations

import calendar
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date

OWED_KINDS = frozenset({"credit_card", "loan"})


@dataclass
class NetWorth:
    on: date
    total_minor: int
    left_out: list[str] = field(default_factory=list)  # named: balance or value not known


def net_worth(
    accounts: Iterable[Mapping],
    balances: Iterable[Mapping],
    on: date,
    currency: str = "USD",
    properties: Iterable[Mapping] = (),
) -> NetWorth:
    """`accounts` rows hold id, name, kind and currency; `balances` rows hold account_id,
    on_date and current_minor; `properties` rows hold name, value_minor and currency. An
    account with no balance on or before the day is not yet known and is not counted; one
    whose latest balance was not given, or is in another currency, is left out and named.
    A property with no value known, or in another currency, is left out and named too."""
    latest: dict[int, Mapping] = {}
    day = on.isoformat()
    for row in balances:
        if row["on_date"] <= day:
            held = latest.get(row["account_id"])
            if held is None or row["on_date"] > held["on_date"]:
                latest[row["account_id"]] = row
    found = NetWorth(on, 0)
    for account in accounts:
        balance = latest.get(account["id"])
        if balance is None:
            continue
        if balance["current_minor"] is None or account["currency"] != currency:
            found.left_out.append(account["name"])
            continue
        sign = -1 if account["kind"] in OWED_KINDS else 1
        found.total_minor += sign * balance["current_minor"]
    for prop in properties:
        if prop["value_minor"] is None or prop["currency"] != currency:
            found.left_out.append(prop["name"])
        else:
            found.total_minor += prop["value_minor"]
    found.left_out.sort(key=str.casefold)
    return found


def month_ends(
    accounts: list[Mapping], balances: list[Mapping], months: list[date], today: date
) -> list[NetWorth]:
    """Net worth at the end of each month given, or today for this month."""
    found = []
    for month in months:
        end = month.replace(day=calendar.monthrange(month.year, month.month)[1])
        found.append(net_worth(accounts, balances, min(end, today)))
    return found
