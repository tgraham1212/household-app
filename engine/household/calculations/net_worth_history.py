"""Net worth at each month end, its parts, and what moved it (Calc 17; requirements 13.18,
13.19, 13.23, 13.24, 13.25 and 13.28).

Each part on a day:

- a bank, other or credit card account: worked back from the first balance recorded on or
  after the day through the transactions posted between (13.18), and held at its
  worked-back balance on its earliest transaction's day before it (13.19);
- an investment account: its value in change 2a's rebuilt history (Calc 11), or its earliest
  recorded balance on a day with no rebuilt value;
- a loan: worked back one payment at a time (Calc 15);
- a property: its value moved along its area's index (Calc 16).

After the last recorded day, every account keeps its last recorded balance, as in Calc 9.
Nothing here is stored: it is worked out again on each request.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Protocol

from household.calculations import home_values, loans

OWED_KINDS = frozenset({"credit_card", "loan"})
BANK_KINDS = frozenset({"checking", "savings", "other"})
CURRENCY = "USD"


class InvestmentHistory(Protocol):
    put_in: dict[str, int]
    # Days valued at a holding's first known price, carried back (12.10).
    estimated: set[str]

    def value_on(self, day: str) -> int | None: ...


@dataclass
class Account:
    id: int
    name: str
    kind: str
    # Recorded balances by day: the institution's current balance, owed for cards and loans.
    balances: dict[str, int] = field(default_factory=dict)
    # Posted transactions: (day, amount), money out negative (Calc 3).
    transactions: list[tuple[str, int]] = field(default_factory=list)
    loan: loans.Loan | None = None
    history: InvestmentHistory | None = None
    # An investment account with no recorded holdings and no activity holds nothing (13.31).
    holds_anything: bool = True


@dataclass
class Property:
    id: int
    name: str
    today_minor: int | None
    index: dict[str, Decimal]
    bought_in: str | None
    loan_account_id: int | None = None


@dataclass
class Held:
    """A figure held, not worked out, on some days of a period (13.28)."""

    name: str
    kind: str  # "account", "loan", "investment" or "property"
    worked_out_from: str | None  # the first day whose figure is worked out; None for never


@dataclass
class Part:
    minor: int | None
    held: bool = False


def _anchor_on_or_after(balances: dict[str, int], day: str) -> tuple[str, int] | None:
    later = [on for on in balances if on >= day]
    return (min(later), balances[min(later)]) if later else None


def _latest(balances: dict[str, int]) -> tuple[str, int] | None:
    return (max(balances), balances[max(balances)]) if balances else None


def bank_balance(account: Account, day: str) -> Part:
    """A bank, other or credit card account's balance at the end of `day` (13.18, 13.19).

    balance(D) = anchor − Σ amount for an account that holds money, and
    owed(D) = anchor + Σ amount for a card, over the transactions posted after D and on or
    before the anchor's day."""
    if not account.balances:
        return Part(None)
    anchor = _anchor_on_or_after(account.balances, day)
    if anchor is None:
        return Part(_latest(account.balances)[1])
    earliest = min((on for on, _ in account.transactions), default=None)
    held = False
    if earliest is None:
        # No transactions: exact between recorded balances, held before the first one.
        held = day < min(account.balances)
    elif day < earliest:
        day, held = earliest, True
        anchor = _anchor_on_or_after(account.balances, day)
    anchor_on, anchor_minor = anchor
    moved = sum(amount for on, amount in account.transactions if day < on <= anchor_on)
    sign = 1 if account.kind == "credit_card" else -1
    return Part(anchor_minor + sign * moved, held)


def loan_balance(account: Account, day: str) -> Part:
    """A loan's balance at the end of `day`, worked back from its first balance recorded on
    or after it (13.23). With its payment not known, it is held at that balance."""
    if not account.balances:
        return Part(None)
    anchor = _anchor_on_or_after(account.balances, day)
    if anchor is None:
        return Part(_latest(account.balances)[1])
    anchor_on, anchor_minor = anchor
    if anchor_on == day:
        return Part(anchor_minor)
    loan = account.loan or loans.Loan(None, None, None, None)
    payment = loans.principal_and_interest(loan, _latest(account.balances)[1])
    if payment is None:
        return Part(anchor_minor, held=True)
    return Part(loans.past_balance(loan, anchor_minor, anchor_on, day, payment))


def investment_value(account: Account, day: str) -> Part:
    """An investment account's rebuilt value, held on a day valued at an estimate, or its
    earliest recorded balance on a day with none (13.24, 13.28); an empty account is 0
    (13.31)."""
    if _empty(account):
        return Part(0)
    value = account.history.value_on(day) if account.history is not None else None
    if value is not None:
        return Part(value, held=day in getattr(account.history, "estimated", ()))
    if not account.balances:
        return Part(None)
    earliest = min(account.balances)
    if day >= earliest:
        return Part(account.balances[max(on for on in account.balances if on <= day)])
    return Part(account.balances[earliest], held=True)


def _empty(account: Account) -> bool:
    """No recorded holdings, no activity and only zero balances (13.31)."""
    return (
        not account.holds_anything
        and bool(account.balances)
        and all(minor == 0 for minor in account.balances.values())
    )


def part_of(account: Account, day: str) -> Part:
    if account.kind == "investment":
        return investment_value(account, day)
    if account.kind == "loan":
        return loan_balance(account, day)
    return bank_balance(account, day)


@dataclass
class MonthEnd:
    day: str
    bank_minor: int
    investments_minor: int
    cards_minor: int
    properties: dict[int, int | None]
    loans: dict[int, int | None]
    total_minor: int


def month_end(accounts: list[Account], properties: list[Property], day: str) -> MonthEnd:
    """Net worth at the end of `day`: the bank and other accounts, the investments and the
    properties, less the cards and loans (13.24)."""
    bank = investments = cards = 0
    loan_parts: dict[int, int | None] = {}
    for account in accounts:
        found = part_of(account, day).minor
        if account.kind == "loan":
            loan_parts[account.id] = found
        elif found is None:
            continue
        elif account.kind == "investment":
            investments += found
        elif account.kind == "credit_card":
            cards += found
        else:
            bank += found
    homes = {
        prop.id: home_values.past_value(prop.today_minor, prop.index, day, prop.bought_in)
        for prop in properties
    }
    total = bank + investments - cards
    total += sum(value for value in homes.values() if value is not None)
    total -= sum(value for value in loan_parts.values() if value is not None)
    return MonthEnd(day, bank, investments, cards, homes, loan_parts, total)


def month_ends(
    accounts: list[Account], properties: list[Property], days: list[str]
) -> list[MonthEnd]:
    return [month_end(accounts, properties, day) for day in days]


@dataclass
class Moved:
    day: str
    change_minor: int
    saved_minor: int
    markets_minor: int
    home_values_minor: int


def _put_in(account: Account, start: str, end: str) -> int:
    if account.history is None:
        return 0
    return sum(amount for on, amount in account.history.put_in.items() if start < on <= end)


def what_moved(accounts: list[Account], ends: list[MonthEnd]) -> list[Moved]:
    """Each month's change split into markets (the investments' change less money put in),
    home values (the change of properties held at both month ends) and saved, the rest
    (13.25). A property's first month counts in saved, with what paid for it."""
    moved = []
    investing = [account for account in accounts if account.kind == "investment"]
    for before, after in zip(ends, ends[1:], strict=False):
        change = after.total_minor - before.total_minor
        markets = after.investments_minor - before.investments_minor
        markets -= sum(_put_in(account, before.day, after.day) for account in investing)
        homes = sum(
            after.properties[pid] - before.properties[pid]
            for pid in after.properties
            if after.properties[pid] is not None and before.properties.get(pid) is not None
        )
        moved.append(Moved(after.day, change, change - markets - homes, markets, homes))
    return moved


def held_parts(accounts: list[Account], properties: list[Property], days: list[str]) -> list[Held]:
    """Each account or loan held at its earliest balance on some of `days`, with the first
    day worked out, and each property held at today's value because it has no index (13.28)."""
    found = []
    for account in accounts:
        held_days = [day for day in days if part_of(account, day).held]
        if not held_days:
            continue
        later = [day for day in days if day > held_days[-1]]
        kind = {"loan": "loan", "investment": "investment"}.get(account.kind, "account")
        estimated = getattr(account.history, "estimated", None)
        if account.kind in BANK_KINDS | {"credit_card"} and account.transactions:
            # Worked out from its earliest transaction's day.
            worked_out = min(on for on, _ in account.transactions)
        elif account.kind == "investment" and estimated and held_days[-1] <= max(estimated):
            # Worked out from the day after its last estimate (13.28).
            worked_out = (date.fromisoformat(max(estimated)) + timedelta(days=1)).isoformat()
        else:
            worked_out = later[0] if later else None
        found.append(Held(account.name, kind, worked_out))
    for prop in properties:
        if prop.today_minor is not None and not prop.index:
            found.append(Held(prop.name, "property", None))
    return found


def property_index(connection, zip_code: str) -> dict[str, Decimal]:
    """A property's index: its ZIP code's series joined to its metro area's (Calc 16)."""

    def series(area: str, region: str) -> dict[str, str]:
        rows = connection.execute(
            "SELECT month_end, value FROM home_index WHERE area = ? AND region = ?",
            (area, region),
        )
        return {row["month_end"]: row["value"] for row in rows}

    metro = connection.execute("SELECT metro FROM zip_metros WHERE zip = ?", (zip_code,)).fetchone()
    return home_values.joined_index(
        series("zip", zip_code), series("metro", metro["metro"]) if metro else {}
    )


def load(
    connection, histories: dict[int, InvestmentHistory]
) -> tuple[list[Account], list[Property]]:
    """The accounts and properties of a profile, in US dollars, with the investment
    accounts' rebuilt histories handed in. Pending transactions are left out: an
    institution's current balance counts only posted ones."""
    accounts = {
        row["id"]: Account(row["id"], row["name"], row["kind"])
        for row in connection.execute(
            "SELECT id, name, kind FROM accounts WHERE currency = ? ORDER BY id", (CURRENCY,)
        )
    }
    for row in connection.execute(
        "SELECT account_id, on_date, current_minor FROM balances WHERE current_minor IS NOT NULL"
    ):
        if row["account_id"] in accounts:
            accounts[row["account_id"]].balances[row["on_date"]] = row["current_minor"]
    for row in connection.execute(
        "SELECT account_id, posted_on, amount_minor FROM transactions"
        " WHERE pending = 0 AND amount_minor IS NOT NULL ORDER BY posted_on"
    ):
        if row["account_id"] in accounts:
            accounts[row["account_id"]].transactions.append((row["posted_on"], row["amount_minor"]))
    for row in connection.execute(
        "SELECT account_id, interest_rate, next_payment_minor, next_payment_on, maturity_on,"
        " original_minor, term_months FROM loan_details"
    ):
        if row["account_id"] in accounts:
            accounts[row["account_id"]].loan = loans.Loan(
                row["interest_rate"],
                row["next_payment_minor"],
                row["next_payment_on"],
                row["maturity_on"],
                row["original_minor"],
                row["term_months"],
            )
    for account_id, history in histories.items():
        if account_id in accounts:
            accounts[account_id].history = history
    holding = {
        row[0]
        for row in connection.execute(
            "SELECT account_id FROM positions UNION SELECT account_id FROM investment_activity"
        )
    }
    for account in accounts.values():
        if account.kind == "investment" and account.id not in holding:
            account.holds_anything = False
    properties = []
    for row in connection.execute(
        "SELECT id, name, zip, bought_in, value_source, own_value_minor, loan_account_id"
        " FROM properties WHERE currency = ? ORDER BY id",
        (CURRENCY,),
    ):
        estimates = [
            dict(estimate)
            for estimate in connection.execute(
                "SELECT on_date, value_minor FROM home_estimates WHERE property_id = ?",
                (row["id"],),
            )
        ]
        properties.append(
            Property(
                row["id"],
                row["name"],
                home_values.today_value(row["value_source"], row["own_value_minor"], estimates),
                property_index(connection, row["zip"]),
                row["bought_in"],
                row["loan_account_id"],
            )
        )
    return list(accounts.values()), properties
