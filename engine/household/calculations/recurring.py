"""Recurring items (Calc 6 in docs/calculations.md; requirements 11.10 to 11.13).

Money in and money out are looked at separately for each vendor. A vendor seen often enough,
on a recognised rhythm, with a steady amount (or for a slow rhythm, a roughly steady one) is
recurring. One on a rhythm whose amounts vary too much waits for the owner to say.
"""

from __future__ import annotations

import calendar
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from fractions import Fraction
from statistics import median

from household.calculations.vendors import vendor_key

WEEKLY, BIWEEKLY, TWICE_MONTHLY = "weekly", "every_two_weeks", "twice_monthly"
MONTHLY, QUARTERLY, YEARLY = "monthly", "every_three_months", "yearly"

# Tried in this order; (rhythm, shortest gap, longest gap) in days.
_GAP_RHYTHMS = [
    (WEEKLY, 6, 8),
    (BIWEEKLY, 13, 15),
    (TWICE_MONTHLY, None, None),  # by the days of the month instead
    (MONTHLY, 27, 33),
    (QUARTERLY, 85, 97),
    (YEARLY, 355, 375),
]
RHYTHMS = [rhythm for rhythm, _, _ in _GAP_RHYTHMS]
VISITS_A_YEAR = {WEEKLY: 52, BIWEEKLY: 26, TWICE_MONTHLY: 24, MONTHLY: 12, QUARTERLY: 4, YEARLY: 1}
# Monthly and slower may vary by up to 35% and still be recurring ("about").
_SLOW = {MONTHLY, QUARTERLY, YEARLY}
_FIT_SHARE = Fraction(8, 10)
_STEADY, _ABOUT = Fraction(10, 100), Fraction(35, 100)
_NEAR_DAY = 3  # days either side of a usual day of the month
# Every week and every two weeks: a gap outside the window still fits when it and the gap
# next to it come to 2 rhythm lengths within 1 day (a payday moved by a holiday).
_PAIRED = {WEEKLY: 7, BIWEEKLY: 14}


@dataclass(frozen=True)
class Visit:
    id: int
    vendor: str
    on: date
    amount_minor: int


@dataclass
class Item:
    vendor: str
    key: str
    direction: str  # "in" or "out"
    rhythm: str | None
    amount_minor: int  # the median, as a positive figure, rounded half to even
    approximate: bool
    last_on: date
    next_on: date | None
    visits: int
    low_minor: int
    high_minor: int
    decided_by_owner: bool = False
    days: tuple[int, int] | None = None  # twice a month: its two days of the month
    transaction_ids: list[int] = field(default_factory=list)

    @property
    def per_year_minor(self) -> int:
        return self.amount_minor * VISITS_A_YEAR[self.rhythm] if self.rhythm else 0


@dataclass
class Found:
    recurring: list[Item]
    to_sort: list[Item]


# -- dates ----------------------------------------------------------------------------


def add_months(day: date, months: int) -> date:
    """The same day `months` later, or that month's last day when it is shorter."""
    total = day.year * 12 + day.month - 1 + months
    year, month = divmod(total, 12)
    last = calendar.monthrange(year, month + 1)[1]
    return date(year, month + 1, min(day.day, last))


def _twice_monthly_next(day: date, days: tuple[int, int]) -> date:
    """The next of the two usual days of the month after `day`."""
    for months in (0, 1):
        month = add_months(day.replace(day=1), months)
        last = calendar.monthrange(month.year, month.month)[1]
        for usual in days:
            candidate = month.replace(day=min(usual, last))
            if candidate > day:
                return candidate
    raise AssertionError("unreachable")


def next_date(last: date, rhythm: str, days: tuple[int, int] | None = None) -> date:
    """The last date plus the rhythm (requirement 11.13)."""
    if rhythm == WEEKLY:
        return last + timedelta(days=7)
    if rhythm == BIWEEKLY:
        return last + timedelta(days=14)
    if rhythm == TWICE_MONTHLY:
        return _twice_monthly_next(last, days or (last.day, last.day))
    return add_months(last, {MONTHLY: 1, QUARTERLY: 3, YEARLY: 12}[rhythm])


def _ended(last: date, rhythm: str, today: date) -> bool:
    """No visit for more than two rhythm lengths."""
    if rhythm == TWICE_MONTHLY:
        return today > add_months(last, 1)
    if rhythm in (WEEKLY, BIWEEKLY):
        return (today - last).days > 2 * (7 if rhythm == WEEKLY else 14)
    return today > add_months(last, 2 * {MONTHLY: 1, QUARTERLY: 3, YEARLY: 12}[rhythm])


# -- rhythms --------------------------------------------------------------------------


def _usual_days(dates: list[date]) -> tuple[int, int] | None:
    """Two days of the month at least 10 apart, every date within 3 days of one of them,
    each used at least once."""
    distinct = sorted({d.day for d in dates})
    for first in distinct:
        for second in distinct:
            if second - first < 10:
                continue
            near_first = [d for d in dates if abs(d.day - first) <= _NEAR_DAY]
            near_second = [d for d in dates if abs(d.day - second) <= _NEAR_DAY]
            if near_first and near_second and len(set(near_first) | set(near_second)) == len(dates):
                return (
                    round(median(d.day for d in near_first)),
                    round(median(d.day for d in near_second)),
                )
    return None


def _fits(share: int, of: int) -> bool:
    return of > 0 and Fraction(share, of) >= _FIT_SHARE


def _gap_fits(gaps: list[int], at: int, rhythm: str, shortest: int, longest: int) -> bool:
    gap = gaps[at]
    if shortest <= gap <= longest:
        return True
    length = _PAIRED.get(rhythm)
    if length is None:
        return False
    beside = [gaps[n] for n in (at - 1, at + 1) if 0 <= n < len(gaps)]
    return any(abs(gap + other - 2 * length) <= 1 for other in beside)


def find_rhythm(dates: list[date]) -> tuple[str | None, tuple[int, int] | None]:
    """The first rhythm that fits the dates (oldest first), and for twice a month its two
    usual days."""
    gaps = [(later - earlier).days for earlier, later in zip(dates, dates[1:], strict=False)]
    for rhythm, shortest, longest in _GAP_RHYTHMS:
        if len(dates) < (2 if rhythm == YEARLY else 3):
            continue
        if rhythm == TWICE_MONTHLY:
            days = _usual_days(dates)
            if days and _fits(sum(10 <= gap <= 20 for gap in gaps), len(gaps)):
                return rhythm, days
            continue
        fitting = sum(_gap_fits(gaps, at, rhythm, shortest, longest) for at in range(len(gaps)))
        if _fits(fitting, len(gaps)):
            return rhythm, None
    return None, None


def _nearest_rhythm(dates: list[date]) -> str | None:
    """For a vendor the owner marked Recurring with no rhythm that fits: the rhythm whose
    gaps are nearest the median gap."""
    if len(dates) < 2:
        return MONTHLY
    gap = median((later - earlier).days for earlier, later in zip(dates, dates[1:], strict=False))
    centres = {WEEKLY: 7, BIWEEKLY: 14, MONTHLY: 30, QUARTERLY: 91, YEARLY: 365}
    return min(centres, key=lambda rhythm: abs(centres[rhythm] - gap))


# -- amounts --------------------------------------------------------------------------


def _within(amounts: list[int], middle: Fraction, share: Fraction) -> bool:
    """At least 80% of the amounts are within `share` of the middle amount (with 3 or 4
    amounts, every one)."""
    near = sum(abs(amount - middle) <= share * middle for amount in amounts)
    return _fits(near, len(amounts))


def _round_half_even(value: Fraction) -> int:
    return round(value)  # Fraction rounds half to even


# -- the whole --------------------------------------------------------------------------


def find(
    visits: Iterable[Visit],
    decisions: Mapping[str, str],
    today: date,
    keep_ended: bool = False,
) -> Found:
    """Recurring items and vendors to sort, from posted transactions with an amount.
    `decisions` maps a vendor key to the owner's "recurring" or "one_time". Ended items are
    left out unless `keep_ended` is given (the register still says how an ended item
    repeated)."""
    grouped: dict[tuple[str, str], list[Visit]] = {}
    for visit in visits:
        if visit.amount_minor == 0:
            continue
        direction = "out" if visit.amount_minor < 0 else "in"
        grouped.setdefault((vendor_key(visit.vendor), direction), []).append(visit)

    found = Found([], [])
    for (key, direction), group in grouped.items():
        group.sort(key=lambda visit: (visit.on, visit.id))
        decision = decisions.get(key)
        if decision == "one_time":
            continue
        # The rhythm, the count and the ended check go by the days seen: a second deposit
        # on the same day, such as a bonus on payday, is an amount but not a visit.
        dates = sorted({visit.on for visit in group})
        amounts = [abs(visit.amount_minor) for visit in group]
        middle = Fraction(median(Fraction(amount) for amount in amounts))
        rhythm, days = find_rhythm(dates)
        if decision == "recurring":
            rhythm = rhythm or _nearest_rhythm(dates)
            steady = False
            listed = found.recurring
        elif rhythm is None:
            continue
        elif _within(amounts, middle, _STEADY):
            steady, listed = True, found.recurring
        elif rhythm in _SLOW and _within(amounts, middle, _ABOUT):
            steady, listed = False, found.recurring
        else:
            steady, listed = False, found.to_sort
        last = dates[-1]
        if not keep_ended and _ended(last, rhythm, today):
            continue
        listed.append(
            Item(
                vendor=group[-1].vendor,
                key=key,
                direction=direction,
                rhythm=rhythm,
                amount_minor=_round_half_even(middle),
                approximate=not steady,
                last_on=last,
                next_on=next_date(last, rhythm, days),
                days=days,
                visits=len(dates),
                low_minor=min(amounts),
                high_minor=max(amounts),
                decided_by_owner=decision is not None,
                transaction_ids=[visit.id for visit in group],
            )
        )
    for listed in (found.recurring, found.to_sort):
        listed.sort(key=lambda item: (RHYTHMS.index(item.rhythm), item.vendor.casefold()))
    return found
