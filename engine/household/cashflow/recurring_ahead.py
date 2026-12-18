"""Recurring items ahead (Calc 6 in docs/calculations.md; requirements 11.32 to 11.34).

The days each recurring item falls due over the next 12 calendar months, what the bills due in
the next 30 days come to, and the bills month by month. The days come from the same reckoning
Projections uses (`usual_month.due_dates`), so both screens agree. Every day counted is after
today. Money in and uncounted transfers draw dots but are never part of the bills.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from household.calculations import periods, usual_month
from household.calculations.recurring import Item

SOON_DAYS = 30
MONTHS_AHEAD = 12


@dataclass(frozen=True)
class Row:
    """A recurring item with what it counts as: "spending", "income" or "not_counted"."""

    item: Item
    counts_as: str


def window(today: date) -> tuple[date, date]:
    """The day after today through the last day of the 12th calendar month from this one."""
    last = periods.month_start(today, -MONTHS_AHEAD) - timedelta(days=1)
    return today + timedelta(days=1), last


def due(item: Item, today: date) -> list[date]:
    """The days in the window the item falls due, oldest first; none when its next date is
    unknown. Transfers are included here (Projections leaves them out of its own sums)."""
    if item.next_on is None or item.rhythm is None:
        return []
    bill = usual_month.Bill(
        item.vendor, item.rhythm, item.amount_minor, item.last_on, item.next_on, days=item.days
    )
    start, end = window(today)
    return usual_month.due_dates(bill, start, end)


def _sign(row: Row) -> int:
    """Money out counted as spending is a bill; money in counted as spending (a refund)
    takes from it, the rule the money out a month follows."""
    return 1 if (row.item.direction == "out") == (row.counts_as == "spending") else -1


def _spending(rows: Sequence[Row]) -> list[Row]:
    return [row for row in rows if row.counts_as == "spending"]


def count_bills(rows: Sequence[Row]) -> int:
    """How many recurring items count as spending."""
    return len(_spending(rows))


def due_soon(rows: Sequence[Row], today: date) -> dict:
    """What the bills due on the 30 days after today come to, how many payments, and the
    last of those days."""
    through = today + timedelta(days=SOON_DAYS)
    amount = count = 0
    for row in _spending(rows):
        days = [day for day in due(row.item, today) if day <= through]
        amount += _sign(row) * row.item.amount_minor * len(days)
        count += len(days)
    return {"amount_minor": amount, "count": count, "through": through}


def months_ahead(rows: Sequence[Row], today: date) -> list[dict]:
    """The 12 calendar months from this one, each with what the bills due after today in that
    month come to."""
    months = [periods.month_start(today, -n) for n in range(MONTHS_AHEAD)]
    totals = dict.fromkeys(months, 0)
    for row in _spending(rows):
        for day in due(row.item, today):
            totals[periods.month_start(day)] += _sign(row) * row.item.amount_minor
    return [{"month": month.strftime("%Y-%m"), "bills_minor": totals[month]} for month in months]
