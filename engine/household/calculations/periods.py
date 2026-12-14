"""Periods and the usual (Calc 7 in docs/calculations.md; requirements 11.14, 11.23, 11.24).

Every period starts on the 1st of a month and runs through today. A category's usual month
is the median of its spending in the whole months before this one; a usual period scales it
by the whole months in the period plus the share of this month gone so far.
"""

from __future__ import annotations

import calendar
from datetime import date
from fractions import Fraction
from statistics import median

PERIODS = ("MTD", "3M", "6M", "YTD", "1Y")
DEFAULT_PERIOD = "MTD"
_MONTHS = {"MTD": 1, "3M": 3, "6M": 6, "1Y": 12}
USUAL_MONTHS = 12  # the most whole months a usual month rests on


def month_start(day: date, months_back: int = 0) -> date:
    """The 1st of the month `months_back` months before the month of `day`."""
    total = day.year * 12 + day.month - 1 - months_back
    return date(total // 12, total % 12 + 1, 1)


def days_in_month(day: date) -> int:
    return calendar.monthrange(day.year, day.month)[1]


def period_start(period: str, today: date) -> date:
    """The first day of a period that runs through today (requirement 11.23)."""
    if period == "YTD":
        return date(today.year, 1, 1)
    if period not in _MONTHS:
        raise ValueError(f"There is no period {period!r}.")
    return month_start(today, _MONTHS[period] - 1)


def months_in(start: date, today: date) -> list[date]:
    """The 1st of each month from `start` through the month of today, oldest first."""
    found, month = [], month_start(start)
    while month <= today:
        found.append(month)
        month = month_start(month, -1)
    return found


def whole_months(history_from: date | None, today: date) -> list[date]:
    """The whole months before this one that a usual month rests on, oldest first: up to
    12, and only those that began on or after the day history begins."""
    if history_from is None:
        return []
    found = [month_start(today, back) for back in range(USUAL_MONTHS, 0, -1)]
    return [month for month in found if month >= history_from]


def _round(value: Fraction) -> int:
    return round(value)  # to the nearest whole minor unit, half to even


def usual_month(monthly_minor: list[int]) -> int | None:
    """The median of the months given, in minor units; None with no whole month."""
    if not monthly_minor:
        return None
    return _round(Fraction(median(Fraction(amount) for amount in monthly_minor)))


def period_share(period: str, today: date) -> Fraction:
    """How many usual months a period holds: its whole months plus today's share of this
    month (requirement 11.24)."""
    whole = len(months_in(period_start(period, today), today)) - 1
    return whole + Fraction(today.day, days_in_month(today))


def usual_for_period(usual_month_minor: int, period: str, today: date) -> int:
    """A category's usual for a period, to the nearest cent."""
    return _round(usual_month_minor * period_share(period, today))
