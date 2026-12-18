"""Returns (Calc 12, requirements 12.12 to 12.17).

A return is time-weighted, as funds report theirs: money put in or taken out does not
count as a gain, and when it was added does not move the return. The S&P 500's return is
that of `SPY` with its dividends reinvested. Returns are exact `Decimal` ratios; they are
rounded only to be shown.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

from household.calculations.holdings_history import History
from household.calculations.prices import PriceBook
from household.sources.tiingo import BENCHMARK

PERIODS = ("3M", "6M", "YTD", "1Y", "2Y")
DEFAULT_PERIOD = "1Y"
_MONTHS = {"3M": 3, "6M": 6, "1Y": 12, "2Y": 24}


def months_back(day: date, months: int) -> date:
    """The same day `months` months before, or that month's last day when it is shorter."""
    total = day.year * 12 + day.month - 1 - months
    year, month = total // 12, total % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def period_start(period: str, today: date) -> date:
    """The day whose close a period starts from (12.13). The period runs through today."""
    if period == "YTD":
        return date(today.year - 1, 12, 31)
    if period not in _MONTHS:
        raise ValueError(f"There is no period {period!r}.")
    return months_back(today, _MONTHS[period])


@dataclass(frozen=True)
class Series:
    """Values and money put in, by day, for one account or a group of them."""

    days: list[str]
    values: list[int | None]
    put_in: dict[str, int]
    dividends: dict[str, int]

    def value_on(self, day: str) -> int | None:
        """The value at the end of `day`, or of the latest day before it."""
        found = None
        for on, value in zip(self.days, self.values, strict=True):
            if on > day:
                break
            found = value
        return found


def known_values(history: History) -> list[int | None]:
    """The history's values, with a day valued at an estimate left blank (12.54)."""
    return [
        None if day in history.estimated else value
        for day, value in zip(history.days, history.values, strict=True)
    ]


def series(history: History) -> Series:
    return Series(history.days, known_values(history), history.put_in, history.dividends)


def combined(histories: list[History]) -> Series:
    """A group of accounts as one: their values and money put in added day by day.

    A day on which any of them has no value, or only an estimate, has no value for the group.
    """
    if not histories:
        return Series([], [], {}, {})
    days = histories[0].days
    known = [known_values(history) for history in histories]
    values: list[int | None] = []
    for at in range(len(days)):
        each = [found[at] for found in known]
        values.append(None if any(value is None for value in each) else sum(each))
    put_in: dict[str, int] = {}
    dividends: dict[str, int] = {}
    for history in histories:
        for day, amount in history.put_in.items():
            put_in[day] = put_in.get(day, 0) + amount
        for day, amount in history.dividends.items():
            dividends[day] = dividends.get(day, 0) + amount
    return Series(days, values, put_in, dividends)


def _within(amounts: dict[str, int], start: str, end: str) -> int:
    """The sum of the amounts after the close of `start`, through `end`."""
    return sum(amount for day, amount in amounts.items() if start < day <= end)


def money_put_in(found: Series, start: str, end: str) -> int:
    """Money put in less money taken out over a period (12.12)."""
    return _within(found.put_in, start, end)


def dividends(found: Series, start: str, end: str) -> int:
    return _within(found.dividends, start, end)


@dataclass(frozen=True)
class Return:
    ratio: Decimal | None  # 0.15 for 15%; None when there is nothing to measure
    since: str | None  # the first day measured, when later than the period's start


def time_weighted(found: Series, start: str, end: str) -> Return:
    """The product over each day of (value less money put in that day) over the day
    before's value, less 1 (12.14).

    The return starts at the first day with a value above zero on or after `start`, so an
    account younger than the period is measured from its first value. A day without a
    value is passed over, and its money put in is counted with the next day that has one.
    """
    growth = Decimal(1)
    previous: int | None = None
    first: str | None = None
    waiting = 0
    for day, value in zip(found.days, found.values, strict=True):
        if day < start or day > end:
            continue
        if previous is None:
            if value:
                previous, first = value, day
            continue
        waiting += found.put_in.get(day, 0)
        if value is None:
            continue
        if previous > 0:
            growth *= Decimal(value - waiting) / Decimal(previous)
        previous, waiting = value, 0
    if first is None:
        return Return(None, None)
    return Return(growth - 1, first if first > start else None)


def cumulative(found: Series, start: str, end: str) -> list[tuple[str, Decimal | None]]:
    """The time-weighted return from `start` to each day through `end`, for the chart: the
    same product as `time_weighted`, taken day by day. None before the first value."""
    growth = Decimal(1)
    previous: int | None = None
    waiting = 0
    found_days = []
    for day, value in zip(found.days, found.values, strict=True):
        if day < start or day > end:
            continue
        if previous is None:
            if value:
                previous = value
                found_days.append((day, Decimal(0)))
            else:
                found_days.append((day, None))
            continue
        waiting += found.put_in.get(day, 0)
        if value is not None:
            if previous > 0:
                growth *= Decimal(value - waiting) / Decimal(previous)
            previous, waiting = value, 0
        found_days.append((day, growth - 1))
    return found_days


def market_return(book: PriceBook, start: str, end: str) -> Decimal | None:
    """The S&P 500's return: `SPY`'s adjusted close at the end over that at the start,
    less 1, each the latest on or before the day (12.15)."""
    first = book.adjusted_close(BENCHMARK, start)
    last = book.adjusted_close(BENCHMARK, end)
    if not first or last is None:
        return None
    return last / first - 1


def market_series(book: PriceBook, days: list[str]) -> list[Decimal | None]:
    """The S&P 500's return from the first day to each day, for the chart."""
    if not days:
        return []
    return [market_return(book, days[0], day) for day in days]


def points(account: Decimal | None, market: Decimal | None) -> Decimal | None:
    """An account's return against the S&P 500, in percentage points to 0.1 (12.16)."""
    if account is None or market is None:
        return None
    return ((account - market) * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)


def percent(ratio: Decimal | None) -> Decimal | None:
    """A return as a percentage to 0.1, for showing."""
    if ratio is None:
        return None
    return (ratio * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)


@dataclass(frozen=True)
class Breakdown:
    start: int
    put_in: int
    dividends: int
    price_changes: int
    end: int

    @property
    def gain(self) -> int:
        """The change in value that is not money put in."""
        return self.end - self.start - self.put_in


def breakdown(found: Series, start: str, end: str) -> Breakdown | None:
    """The change in value split into money put in, dividends and price changes, which with
    the start value add up exactly to the end value (12.17)."""
    first, last = found.value_on(start), found.value_on(end)
    if first is None or last is None:
        return None
    put_in, paid = money_put_in(found, start, end), dividends(found, start, end)
    return Breakdown(first, put_in, paid, last - first - put_in - paid, last)
