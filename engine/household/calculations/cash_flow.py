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
