"""Calc 18: a usual month and cash ahead (docs/calculations.md, requirements 14.1 to 14.9).

Each spending transaction's kind (Scheduled, Everyday or One-time), the usual month built
from them, the set-aside for one-time costs, the cash cushion, each month by kind, and cash
carried forward over the next 12 months.

Everything here works on plain inputs (lists of entries, recurring bills, balances), so it
can be tested without a profile. All amounts are whole minor units; every division rounds
half to even to the cent, as Calc 1 does.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal
from fractions import Fraction

from household.calculations import periods, recurring

SCHEDULED, EVERYDAY, ONE_TIME = "scheduled", "everyday", "one_time"
KINDS = (SCHEDULED, EVERYDAY, ONE_TIME)

LOAN_MATCH = Fraction(1, 100)  # a recurring payment within 1% of a loan's payment is the loan's
BIG_ONE_TIME_MINOR = 25000  # a one-time cost of 250.00 or more is listed on its own
AHEAD_MONTHS = 5  # months shown after this one
CASH_MONTHS = 12  # month ends carried forward
SLOW_RHYTHMS = (recurring.QUARTERLY, recurring.YEARLY)  # bills named on the cash line


def _round(value: Fraction) -> int:
    return round(value)  # a Fraction rounds half to even


def _tenth(top: int, bottom: int) -> float:
    """top divided by bottom, to 0.1, half to even."""
    return float((Decimal(top) / Decimal(bottom)).quantize(Decimal("0.1"), ROUND_HALF_EVEN))


def month_end(day: date) -> date:
    return day.replace(day=periods.days_in_month(day))


# -- kinds (14.1) -------------------------------------------------------------------------


def kind_of(vendor_key: str, everyday_category: bool, scheduled_keys: Iterable[str]) -> str:
    """Scheduled when the vendor's money out is recurring; otherwise Everyday when the
    category is Everyday; otherwise One-time. Spending with no category is not Everyday."""
    if vendor_key in set(scheduled_keys):
        return SCHEDULED
    return EVERYDAY if everyday_category else ONE_TIME


@dataclass(frozen=True)
class Spent:
    """One spending entry, with its kind and whether its category is Essential."""

    on: date
    kind: str
    essential: bool
    amount_minor: int  # money out as a positive figure; a refund is negative
    name: str = ""  # the vendor
    category: str | None = None  # None is "To sort"


# -- recurring bills (14.2, 14.5) ---------------------------------------------------------


@dataclass(frozen=True)
class Bill:
    """A recurring item, in or out, as the usual month and cash ahead need it."""

    name: str
    rhythm: str
    amount_minor: int  # positive
    last_on: date
    next_on: date
    essential: bool = False
    days: tuple[int, int] | None = None  # twice a month: its two days of the month

    @property
    def a_month_minor(self) -> int:
        """Its amount over a year divided by 12, to the cent (14.2)."""
        return _round(Fraction(self.amount_minor * recurring.VISITS_A_YEAR[self.rhythm], 12))


def monthly_total(bills: Iterable[Bill]) -> tuple[int, int]:
    """What a usual month holds of these bills, and the Essential part of it."""
    chosen = list(bills)
    return (
        sum(b.a_month_minor for b in chosen),
        sum(b.a_month_minor for b in chosen if b.essential),
    )


@dataclass(frozen=True)
class LoanPayment:
    name: str
    payment_minor: int
    next_on: date
    account_id: int | None = None


def match_loans(
    loan_payments: Iterable[LoanPayment], bills_out: Iterable[Bill]
) -> list[tuple[LoanPayment, Bill | None]]:
    """Each loan with the recurring money out that is its payment, within 1% (14.5), or None.
    A recurring payment is the payment of one loan only: the nearest."""
    free = list(bills_out)
    found: list[tuple[LoanPayment, Bill | None]] = []
    for loan in loan_payments:
        near = [
            bill
            for bill in free
            if abs(bill.amount_minor - loan.payment_minor) <= LOAN_MATCH * loan.payment_minor
        ]
        if near:
            bill = min(near, key=lambda b: abs(b.amount_minor - loan.payment_minor))
            free.remove(bill)
            found.append((loan, bill))
        else:
            found.append((loan, None))
    return found


def loan_bill(loan: LoanPayment) -> Bill:
    """A Scheduled Essential monthly bill named after a loan whose payment was not found."""
    return Bill(loan.name, recurring.MONTHLY, loan.payment_minor, loan.next_on, loan.next_on, True)


def unmatched_loans(loan_payments: Iterable[LoanPayment], bills_out: Iterable[Bill]) -> list[Bill]:
    """A Scheduled Essential monthly bill, named after the loan, for each loan whose payment
    is within 1% of no recurring money out (14.5)."""
    return [loan_bill(loan) for loan, bill in match_loans(loan_payments, bills_out) if bill is None]


# -- the usual month (14.3, 14.4, 14.6, 14.7) ------------------------------------------------


def everyday_rows(spent: Iterable[Spent], months: list[date]) -> list[tuple[bool, list[int]]]:
    """Each Everyday category's Everyday spending in each month used (0 where none), as
    (essential, spending by month). Scheduled and One-time entries are left out (14.3)."""
    by_category: dict[str | None, dict[date, int]] = {}
    essential: dict[str | None, bool] = {}
    for item in spent:
        month = periods.month_start(item.on)
        if item.kind == EVERYDAY and month in months:
            row = by_category.setdefault(item.category, dict.fromkeys(months, 0))
            row[month] += item.amount_minor
            essential[item.category] = item.essential
    return [(essential[name], [row[m] for m in months]) for name, row in by_category.items()]


def usual_everyday(rows: Iterable[tuple[bool, list[int]]]) -> tuple[int, int]:
    """The sum over the Everyday categories of the median of each one's Everyday spending
    by month (as Calc 7), and the Essential part of it. Each row is (essential, spending in
    each month used)."""
    total = essential = 0
    for is_essential, months in rows:
        usual = periods.usual_month(months) or 0
        total += usual
        essential += usual if is_essential else 0
    return total, essential


def set_aside(one_time: Iterable[Spent], months_used: int) -> tuple[int, int]:
    """The One-time spending of the months used divided by their number, to the cent, and
    its Essential part (14.4). With no whole month there is none."""
    if months_used <= 0:
        return 0, 0
    chosen = [s for s in one_time if s.kind == ONE_TIME]
    total = _round(Fraction(sum(s.amount_minor for s in chosen), months_used))
    essential = _round(Fraction(sum(s.amount_minor for s in chosen if s.essential), months_used))
    return total, essential


def to_investments(put_in_minor: int, months_used: int) -> int:
    """Money put into Brokerage accounts over the months used, a month's share, never below 0."""
    if months_used <= 0:
        return 0
    return max(0, _round(Fraction(put_in_minor, months_used)))


@dataclass(frozen=True)
class Usual:
    income: int
    spending: int
    essential: int
    left_over: int
    left_over_percent: float | None
    to_investments: int
    cash_growth: int
    parts: list[tuple[str, bool, int]]  # (kind, essential, amount): the six parts, in order


def usual_month(
    income: int,
    scheduled: tuple[int, int],
    everyday: tuple[int, int],
    one_time: tuple[int, int],
    to_investments_minor: int,
) -> Usual:
    """The usual month (14.6). Each of the three spending kinds is (all, Essential part)."""
    kinds = (scheduled, everyday, one_time)
    spending = sum(total for total, _ in kinds)
    left = income - spending
    parts = [(kind, True, ess) for kind, (_, ess) in zip(KINDS, kinds, strict=True)]
    parts += [(kind, False, total - ess) for kind, (total, ess) in zip(KINDS, kinds, strict=True)]
    return Usual(
        income=income,
        spending=spending,
        essential=sum(ess for _, ess in kinds),
        left_over=left,
        left_over_percent=_tenth(left * 100, income) if income > 0 else None,
        to_investments=to_investments_minor,
        cash_growth=left - to_investments_minor,
        parts=parts,
    )


def cushion(cash_minor: int, essential_minor: int) -> float | None:
    """Cash divided by a usual month's Essential spending, in months to 0.1 (14.7)."""
    if essential_minor <= 0:
        return None
    return _tenth(cash_minor, essential_minor)


# -- when bills fall (14.8, 14.9) -------------------------------------------------------------

_STEP_DAYS = {recurring.WEEKLY: 7, recurring.BIWEEKLY: 14}
_STEP_MONTHS = {recurring.MONTHLY: 1, recurring.QUARTERLY: 3, recurring.YEARLY: 12}


def due_dates(bill: Bill, start: date, end: date) -> list[date]:
    """The days a bill falls on from `start` through `end`, stepping on from its next date
    by its rhythm (Calc 6), and back from it for the days of a month already gone."""
    anchor = bill.next_on
    found: list[date] = []
    if bill.rhythm in _STEP_DAYS:
        step = _STEP_DAYS[bill.rhythm]
        day = anchor + timedelta(days=((start - anchor).days // step) * step)
        while day < start:
            day = day + timedelta(days=step)
        while day <= end:
            found.append(day)
            day = day + timedelta(days=step)
    elif bill.rhythm == recurring.TWICE_MONTHLY:
        usual = sorted(bill.days or {bill.last_on.day, anchor.day})
        month = periods.month_start(start)
        while month <= end:
            for number in usual:
                day = month.replace(day=min(number, periods.days_in_month(month)))
                if start <= day <= end:
                    found.append(day)
            month = periods.month_start(month, -1)
    else:
        step = _STEP_MONTHS[bill.rhythm]
        for number in range(-40, 41):
            day = recurring.add_months(anchor, number * step)
            if start <= day <= end:
                found.append(day)
    return sorted(set(found))


def due_in(bills: Iterable[Bill], start: date, end: date) -> int:
    """The sum of what falls due from `start` through `end`."""
    return sum(b.amount_minor * len(due_dates(b, start, end)) for b in bills)


# -- cash ahead (14.8) ------------------------------------------------------------------------


@dataclass(frozen=True)
class Flow:
    """What a usual month takes from cash beside the bills: everyday spending, the
    set-aside and money to investments."""

    everyday: int
    set_aside: int
    to_investments: int

    @property
    def total(self) -> int:
        return self.everyday + self.set_aside + self.to_investments


@dataclass
class Point:
    on: date
    cash_minor: int
    bills: list[tuple[str, int]] = field(default_factory=list)  # named bills: slow rhythms


def cash_ahead(
    today: date,
    cash_minor: int,
    bills: list[Bill],
    income: list[Bill],
    flow: Flow,
    months: int = CASH_MONTHS,
) -> list[Point]:
    """Cash today and at each of the next `months` month ends. Each point is the one before,
    plus income due and less bills due in between (after today only), less the flow; the
    first month's flow is scaled by the days left over the days in the month."""
    points = [Point(today, cash_minor)]
    before, cash = today, cash_minor
    month = today
    for number in range(months):
        end = month_end(month)
        first = before + timedelta(days=1)
        due_bills = due_in(bills, first, end)
        due_income = due_in(income, first, end)
        if number == 0:
            left = (end - today).days
            taken = _round(Fraction(flow.total * left, periods.days_in_month(today)))
        else:
            taken = flow.total
        cash = cash + due_income - due_bills - taken
        named = sorted(
            (
                (b.name, b.amount_minor)
                for b in bills
                if b.rhythm in SLOW_RHYTHMS
                for _ in due_dates(b, first, end)
            ),
            key=lambda found: (found[0].casefold(), found[1]),
        )
        points.append(Point(end, cash, named))
        before = end
        month = periods.month_start(end, -1)
    return points


# -- months by kind (14.9) ----------------------------------------------------------------------


@dataclass(frozen=True)
class MonthRow:
    month: date  # the 1st
    ahead: bool
    income: int
    scheduled: int
    everyday: int
    one_time: int


def months_by_kind(
    spent: Iterable[Spent],
    earned: Iterable[tuple[date, int]],
    past: list[date],
    today: date,
    bills: list[Bill],
    income: list[Bill],
    flow: Flow,
) -> list[MonthRow]:
    """Each past month's spending of each kind and income as posted, then this month and
    the 5 after it: the bills and income due in the month (this month whole, days gone
    included, so its bar compares with the past months), a usual month's everyday spending
    and the set-aside."""
    by_kind: dict[tuple[date, str], int] = defaultdict(int)
    for item in spent:
        by_kind[(periods.month_start(item.on), item.kind)] += item.amount_minor
    posted: dict[date, int] = defaultdict(int)
    for on, amount in earned:
        posted[periods.month_start(on)] += amount
    rows = [
        MonthRow(
            month,
            False,
            posted.get(month, 0),
            by_kind.get((month, SCHEDULED), 0),
            by_kind.get((month, EVERYDAY), 0),
            by_kind.get((month, ONE_TIME), 0),
        )
        for month in past
    ]
    for number in range(AHEAD_MONTHS + 1):
        month = periods.month_start(today, -number)
        end = month_end(month)
        rows.append(
            MonthRow(
                month,
                True,
                due_in(income, month, end),
                due_in(bills, month, end),
                flow.everyday,
                flow.set_aside,
            )
        )
    return rows


# -- the one-time costs list ---------------------------------------------------------------------


@dataclass(frozen=True)
class OneTimeRow:
    on: date | None  # None for a group of smaller costs
    name: str  # the vendor, or the category's name for a group
    category: str | None
    essential: bool
    count: int
    amount_minor: int


def one_time_costs(one_time: Iterable[Spent]) -> list[OneTimeRow]:
    """Each One-time entry of 250.00 or more, largest first; the rest grouped by category,
    one row each with its count and total, after them. The rows add up to all the One-time
    spending given."""
    chosen = [s for s in one_time if s.kind == ONE_TIME]
    big = sorted(
        (s for s in chosen if s.amount_minor >= BIG_ONE_TIME_MINOR),
        key=lambda s: (-s.amount_minor, s.on, s.name.casefold()),
    )
    rows = [OneTimeRow(s.on, s.name, s.category, s.essential, 1, s.amount_minor) for s in big]
    groups: dict[str | None, list[Spent]] = defaultdict(list)
    for s in chosen:
        if s.amount_minor < BIG_ONE_TIME_MINOR:
            groups[s.category].append(s)
    grouped = [
        OneTimeRow(
            None,
            category or "To sort",
            category,
            members[0].essential,
            len(members),
            sum(m.amount_minor for m in members),
        )
        for category, members in groups.items()
    ]
    grouped.sort(key=lambda r: (-r.amount_minor, r.name.casefold()))
    return rows + grouped
