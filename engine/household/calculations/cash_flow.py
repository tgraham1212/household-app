"""Cash flow sums (Calc 8 in docs/calculations.md; requirements 11.2, 11.14 to 11.25).

Every figure is an exact sum of whole minor units. Spending and income are positive figures
for money that went out or came in; a refund in a spending category lowers its spending.
Transactions in a not-counted group are in no sum.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from fractions import Fraction

from household.calculations import categories, periods
from household.calculations.categories import Category, Choices
from household.calculations.recurring import Item


@dataclass(frozen=True)
class Entry:
    """One transaction, with its category and what it counts as."""

    id: int
    on: date
    amount_minor: int
    counts_as: str  # spending, income or not_counted
    category: Category | None  # None is "To sort"
    vendor: str
    account_id: int

    @property
    def spent_minor(self) -> int:
        return -self.amount_minor if self.counts_as == "spending" else 0

    @property
    def earned_minor(self) -> int:
        return self.amount_minor if self.counts_as == "income" else 0


def entries(transactions: Iterable[Mapping], choices: Choices) -> list[Entry]:
    """Each transaction with its category (Calc 5). Transactions without an amount are
    left out."""
    found = []
    for row in transactions:
        if row["amount_minor"] is None:
            continue
        sorted_ = categories.sort(row, choices)
        found.append(
            Entry(
                id=row["id"],
                on=date.fromisoformat(row["posted_on"]),
                amount_minor=row["amount_minor"],
                counts_as=categories.counts_as(sorted_, row["amount_minor"]),
                category=sorted_.category,
                vendor=sorted_.vendor,
                account_id=row["account_id"],
            )
        )
    return found


def _between(items: Iterable[Entry], start: date, end: date) -> list[Entry]:
    return [entry for entry in items if start <= entry.on <= end]


# -- totals -----------------------------------------------------------------------------


def spent(items: Iterable[Entry], start: date, end: date) -> int:
    return sum(entry.spent_minor for entry in _between(items, start, end))


def earned(items: Iterable[Entry], start: date, end: date) -> int:
    return sum(entry.earned_minor for entry in _between(items, start, end))


def spending_by_category_and_month(
    items: Iterable[Entry], months: list[date]
) -> dict[int | None, dict[date, int]]:
    """Spending of each category (None for "To sort") in each month given, 0 where none."""
    found: dict[int | None, dict[date, int]] = defaultdict(lambda: dict.fromkeys(months, 0))
    wanted = set(months)
    for entry in items:
        month = periods.month_start(entry.on)
        if entry.counts_as == "spending" and month in wanted:
            key = entry.category.id if entry.category else None
            found[key][month] += entry.spent_minor
    return dict(found)


def by_group(
    by_category: Mapping[int | None, Mapping[date, int]], choices: Choices
) -> dict[int | None, dict[date, int]]:
    """Category rows summed into their groups (None for "To sort")."""
    found: dict[int | None, dict[date, int]] = {}
    for category_id, months in by_category.items():
        group = choices.categories[category_id].group_id if category_id is not None else None
        row = found.setdefault(group, dict.fromkeys(months, 0))
        for month, amount in months.items():
            row[month] += amount
    return found


def spending_by_day(items: Iterable[Entry], month: date) -> dict[date, int]:
    """Spending on each day of one month, 0 where none (requirement 11.16)."""
    days = [month.replace(day=d) for d in range(1, periods.days_in_month(month) + 1)]
    found = dict.fromkeys(days, 0)
    for entry in items:
        if entry.on in found:
            found[entry.on] += entry.spent_minor
    return found


def spending_by_day_and_group(
    items: Iterable[Entry], month: date
) -> dict[date, dict[int | None, int]]:
    """Spending of each group (None for "To sort") on each day of one month. Every day is a
    key; a group with no entry that day is absent. A refund lowers its group's day."""
    days = [month.replace(day=d) for d in range(1, periods.days_in_month(month) + 1)]
    found: dict[date, dict[int | None, int]] = {day: {} for day in days}
    for entry in items:
        if entry.on in found and entry.counts_as == "spending":
            key = entry.category.group_id if entry.category else None
            found[entry.on][key] = found[entry.on].get(key, 0) + entry.spent_minor
    return found


def income_by_day(items: Iterable[Entry], month: date) -> dict[date, int]:
    """The money that came in on each day of one month, 0 where none."""
    days = [month.replace(day=d) for d in range(1, periods.days_in_month(month) + 1)]
    found = dict.fromkeys(days, 0)
    for entry in items:
        if entry.on in found:
            found[entry.on] += entry.earned_minor
    return found


def income_by_source(items: Iterable[Entry], months: list[date]) -> dict[str, dict[date, int]]:
    """Income from each vendor in each month given (requirement 11.19)."""
    found: dict[str, dict[date, int]] = defaultdict(lambda: dict.fromkeys(months, 0))
    wanted = set(months)
    for entry in items:
        month = periods.month_start(entry.on)
        if entry.counts_as == "income" and month in wanted:
            found[entry.vendor][month] += entry.earned_minor
    return dict(found)


# -- the usual month ---------------------------------------------------------------------


def usual_months(
    items: list[Entry], history_from: date | None, today: date
) -> tuple[dict[int | None, int], int]:
    """Each spending category's usual month (requirement 11.14), and how many whole months
    it rests on. With no whole month there is no usual month."""
    months = periods.whole_months(history_from, today)
    if not months:
        return {}, 0
    rows = spending_by_category_and_month(items, months)
    usual = {key: periods.usual_month([row[m] for m in months]) for key, row in rows.items()}
    return usual, len(months)


def usual_income_month(
    items: list[Entry], history_from: date | None, today: date
) -> tuple[int | None, int]:
    """Income's usual month: the median of each whole month's income before this one, up to
    12 (requirement 11.19), and how many months it rests on. One figure for all income;
    None and 0 with no whole month."""
    months = periods.whole_months(history_from, today)
    if not months:
        return None, 0
    totals = dict.fromkeys(months, 0)
    for entry in items:
        month = periods.month_start(entry.on)
        if month in totals:
            totals[month] += entry.earned_minor
    return periods.usual_month([totals[m] for m in months]), len(months)


def usual_to_day(usual_minor: int, days_in_month: int) -> list[int]:
    """The usual month spread evenly: for day d, usual x d / days, to the cent with halves
    rounded away from zero. The last figure is the usual month exactly (Decision 2)."""
    found = []
    for day in range(1, days_in_month + 1):
        exact = Fraction(usual_minor * day, days_in_month)
        away = int(abs(exact) + Fraction(1, 2))  # floor of |x| + 1/2
        found.append(away if exact >= 0 else -away)
    return found


# -- this month --------------------------------------------------------------------------


@dataclass(frozen=True)
class Coming:
    item: Item
    counts_as: str
    category: Category | None


@dataclass(frozen=True)
class MonthAhead:
    coming: list[Coming]
    spend_to_come_minor: int
    income_to_come_minor: int
    spent_so_far_minor: int
    earned_so_far_minor: int

    @property
    def left_at_month_end_minor(self) -> int:
        return (
            self.earned_so_far_minor
            + self.income_to_come_minor
            - self.spent_so_far_minor
            - self.spend_to_come_minor
        )


def month_ahead(items: list[Entry], recurring: Iterable[Coming], today: date) -> MonthAhead:
    """What is still to come this month and what should be left at its end (11.25)."""
    end = today.replace(day=periods.days_in_month(today))
    coming = sorted(
        (c for c in recurring if c.item.next_on and today < c.item.next_on <= end),
        key=lambda c: (c.item.next_on, c.item.vendor.casefold()),
    )

    def signed(c: Coming, toward: str) -> int:
        return c.item.amount_minor if c.item.direction == toward else -c.item.amount_minor

    spend = sum(signed(c, "out") for c in coming if c.counts_as == "spending")
    income = sum(signed(c, "in") for c in coming if c.counts_as == "income")
    start = periods.month_start(today)
    return MonthAhead(
        coming, spend, income, spent(items, start, today), earned(items, start, today)
    )
