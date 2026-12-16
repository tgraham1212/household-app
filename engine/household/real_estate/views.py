"""The Assets tab's answers and Settings › Real estate's (design Decision 8): net worth over
time (Calcs 9 and 17), the debts (Calc 15) and the properties (Calc 16). Each is worked out
on the request from what the profile holds; nothing is stored and nothing is sent.
"""

from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal

from household.calculations import home_values, loans
from household.calculations import net_worth_history as nw
from household.connections.views import money
from household.investments import views as investment_views
from household.protection.opened import OpenProfile
from household.real_estate.records import RealEstateProblem, loan_choices

CURRENCY = "USD"
PERIODS = {"1Y": 12, "2Y": 24, "ALL": None}
DEFAULT_PERIOD = "2Y"
TABLE_COLUMNS = 5


def _money(minor: int | None) -> dict | None:
    return money(minor, CURRENCY)


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def _months_before(day: date, count: int) -> date:
    """The end of the month `count` months before `day`'s month."""
    month = day.year * 12 + day.month - 1 - count
    return _month_end(month // 12, month % 12 + 1)


def _earliest_day(accounts: list[nw.Account]) -> date | None:
    days = [day for account in accounts for day in account.balances]
    days += [day for account in accounts for day, _ in account.transactions]
    return date.fromisoformat(min(days)) if days else None


def _line_days(accounts: list[nw.Account], period: str, today: date) -> list[date]:
    """The month ends the line runs through, the last being today."""
    months = PERIODS[period]
    if months is None:
        earliest = _earliest_day(accounts) or today
        months = (today.year - earliest.year) * 12 + today.month - earliest.month + 1
    days = [_months_before(today, back) for back in range(months - 1, 0, -1)]
    return [*days, today]


def _period(period: str) -> str:
    chosen = period.upper()
    if chosen not in PERIODS:
        raise RealEstateProblem("invalid", "A period is one of 1Y, 2Y or All.")
    return chosen


def _signed(end: nw.MonthEnd, accounts: list[nw.Account], properties: list[nw.Property]):
    """Each row of the table on a month end, as it adds to net worth: (label, kind, minor)."""
    rows = [("Bank accounts", "bank", end.bank_minor), ("Investments", "investments",
            end.investments_minor)]  # fmt: skip
    rows += [(prop.name, "property", end.properties.get(prop.id)) for prop in properties]
    rows.append(("Credit cards", "cards", -end.cards_minor))
    for account in accounts:
        if account.kind == "loan":
            owed = end.loans.get(account.id)
            rows.append((account.name, "loan", None if owed is None else -owed))
    return rows


def _columns(count: int) -> list[int]:
    """Up to 5 evenly spaced places in a list of `count`, the first and the last included."""
    if count <= TABLE_COLUMNS:
        return list(range(count))
    return [round(number * (count - 1) / (TABLE_COLUMNS - 1)) for number in range(TABLE_COLUMNS)]


def _percent(change: int, start: int) -> float | None:
    if start == 0:
        return None
    return float((Decimal(change) * 100 / abs(Decimal(start))).quantize(Decimal("0.1")))


def net_worth(profile: OpenProfile, today: date, period: str = DEFAULT_PERIOD) -> dict:
    """Assets › Net worth (requirements 13.24 to 13.28 and 13.16)."""
    period = _period(period)
    histories = investment_views.histories(profile, today)
    with profile.read() as connection:
        accounts, properties = nw.load(connection, histories)
    line = _line_days(accounts, period, today)
    start = _months_before(line[0], 1)
    days = [day.isoformat() for day in [start, *line]]
    ends = nw.month_ends(accounts, properties, days)
    moved = nw.what_moved(accounts, ends)
    first, last = ends[0], ends[-1]
    change = last.total_minor - first.total_minor
    columns = [ends[at] for at in _columns(len(ends))]
    table = []
    for place, (label, kind, _) in enumerate(_signed(last, accounts, properties)):
        values = [_signed(end, accounts, properties)[place][2] for end in columns]
        known = values[0] is not None and values[-1] is not None
        table.append(
            {"label": label, "kind": kind, "values": [_money(value) for value in values],
             "change": _money(values[-1] - values[0]) if known else None}
        )  # fmt: skip
    return {
        "period": "All" if period == "ALL" else period,
        "today": today.isoformat(),
        "net_worth": _money(last.total_minor),
        "change": _money(change),
        "change_percent": _percent(change, first.total_minor),
        "saved": _money(sum(month.saved_minor for month in moved)),
        "markets": _money(sum(month.markets_minor for month in moved)),
        "home_values": _money(sum(month.home_values_minor for month in moved)),
        "start": {"on": first.day, "net_worth": _money(first.total_minor)},
        "month_ends": [{"on": end.day, "net_worth": _money(end.total_minor)} for end in ends[1:]],
        "months": [
            {
                "on": month.day,
                "change": _money(month.change_minor),
                "saved": _money(month.saved_minor),
                "markets": _money(month.markets_minor),
                "home_values": _money(month.home_values_minor),
            }
            for month in moved
        ],  # fmt: skip
        "table": {"on": [end.day for end in columns], "rows": table},
        "held": [
            {"name": held.name, "kind": held.kind, "worked_out_from": held.worked_out_from}
            for held in nw.held_parts(accounts, properties, days)
        ],
        "zillow": any(prop.index for prop in properties if prop.today_minor is not None),
    }


# -- Debts (requirements 13.29 and 13.30) -------------------------------------------


def _latest_balance(connection, account_id: int) -> int | None:
    found = connection.execute(
        "SELECT current_minor FROM balances WHERE account_id = ? ORDER BY on_date DESC LIMIT 1",
        (account_id,),
    ).fetchone()
    return None if found is None else found["current_minor"]


def debts(profile: OpenProfile) -> dict:
    """Each loan with its payment and payoff by year, the one linked to a primary residence
    first and the rest by amount owed; then the cards with their total."""
    with profile.read() as connection:
        homes = {
            row["loan_account_id"]: row
            for row in connection.execute(
                "SELECT name, use, loan_account_id FROM properties"
                " WHERE loan_account_id IS NOT NULL ORDER BY use = 'primary', id DESC"
            )
        }
        found_loans = []
        for row in connection.execute(
            "SELECT accounts.id, accounts.name, interest_rate, next_payment_minor,"
            " next_payment_on, maturity_on, original_minor, term_months FROM accounts"
            " LEFT JOIN loan_details ON loan_details.account_id = accounts.id"
            " WHERE accounts.kind = 'loan' AND accounts.currency = ?",
            (CURRENCY,),
        ):
            loan = loans.Loan(
                row["interest_rate"],
                row["next_payment_minor"],
                row["next_payment_on"],
                row["maturity_on"],
                row["original_minor"],
                row["term_months"],
            )
            owed = _latest_balance(connection, row["id"])
            payment = loans.principal_and_interest(loan, owed)
            home = homes.get(row["id"])
            found_loans.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "property": home["name"] if home else None,
                    "primary": bool(home and home["use"] == "primary"),
                    "owed": _money(owed),
                    "rate": row["interest_rate"],
                    "principal_and_interest": _money(payment),
                    "escrow": _money(loans.escrow(loan, payment)),
                    "payment": _money(row["next_payment_minor"]),
                    "next_due_on": row["next_payment_on"],
                    "paid_off": loans.paid_off(loan, owed) if payment is not None else None,
                    "years": [
                        {
                            "year": year["year"],
                            "principal": _money(year["principal_minor"]),
                            "interest": _money(year["interest_minor"]),
                        }
                        for year in loans.schedule(loan, owed)
                    ],  # fmt: skip
                }
            )
        cards = []
        for row in connection.execute(
            "SELECT accounts.id, accounts.name, statement_balance_minor, minimum_payment_minor,"
            " next_due_on, purchase_rate FROM accounts"
            " LEFT JOIN card_details ON card_details.account_id = accounts.id"
            " WHERE accounts.kind = 'credit_card' AND accounts.currency = ? ORDER BY accounts.id",
            (CURRENCY,),
        ):
            cards.append(
                {"id": row["id"], "name": row["name"],
                 "owed": _money(_latest_balance(connection, row["id"])),
                 "statement": _money(row["statement_balance_minor"]),
                 "minimum": _money(row["minimum_payment_minor"]),
                 "due_on": row["next_due_on"], "rate": row["purchase_rate"]}
            )  # fmt: skip
    found_loans.sort(
        key=lambda loan: (not loan["primary"], -(loan["owed"] or {"minor": -1})["minor"])
    )
    for loan in found_loans:
        del loan["primary"]
    owed = [card["owed"]["minor"] for card in cards if card["owed"] is not None]
    return {"loans": found_loans, "cards": cards, "cards_owed": _money(sum(owed))}


# -- Settings › Real estate (requirements 13.1 to 13.3, 13.15 and 13.16) --------------


def _rate(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def properties(profile: OpenProfile) -> dict:
    """Each property with its figures and the 3 growth rates, and the loans to link."""
    found = []
    with profile.read() as connection:
        for row in connection.execute("SELECT * FROM properties ORDER BY use = 'second', id"):
            estimates = [
                dict(estimate)
                for estimate in connection.execute(
                    "SELECT on_date, value_minor, low_minor, high_minor FROM home_estimates"
                    " WHERE property_id = ? ORDER BY on_date",
                    (row["id"],),
                )
            ]
            value = home_values.today_value(row["value_source"], row["own_value_minor"], estimates)
            owed = (
                _latest_balance(connection, row["loan_account_id"])
                if row["loan_account_id"] is not None
                else None
            )
            if value is None or (row["loan_account_id"] is not None and owed is None):
                equity = None
            else:
                equity = value - (owed or 0)
            index = nw.property_index(connection, row["zip"])
            growth = home_values.growth(index)
            latest = estimates[-1] if estimates else None
            found.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "use": row["use"],
                    "street": row["street"],
                    "city": row["city"],
                    "state": row["state"],
                    "zip": row["zip"],
                    "beds": row["beds"],
                    "baths": row["baths"],
                    "square_feet": row["square_feet"],
                    "bought_in": row["bought_in"],
                    "value_source": row["value_source"],
                    "own_value": _money(row["own_value_minor"]),
                    "loan_account_id": row["loan_account_id"],
                    "value": _money(value),
                    "estimate": None
                    if latest is None
                    else {
                        "on": latest["on_date"],
                        "value": _money(latest["value_minor"]),
                        "low": _money(latest["low_minor"]),
                        "high": _money(latest["high_minor"]),
                    },
                    "owed": _money(owed),
                    "equity": _money(equity),
                    "growth": None
                    if growth is None
                    else {
                        "slowest": _rate(growth["slowest"]),
                        "typical": _rate(growth["typical"]),
                        "fastest": _rate(growth["fastest"]),
                    },
                    "indexed": bool(index),
                }
            )
        choices = loan_choices(connection)
    return {
        "properties": found,
        "loans": choices,
        "zillow": any(prop["indexed"] for prop in found),
    }
