"""A property's value today, its past values along the area's index, and its growth range
(Calc 16, requirements 13.3, 13.12, 13.14 and 13.15).

Month ends are ISO dates of a month's last day; an index is {month end: value}, its values
exact decimals as Zillow gives them. Every cent is rounded half to even, as in Calc 1.
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

_CENT = Decimal(1)
_TENTH = Decimal("0.1")
STRETCH_MONTHS = 120


def _cents(value: Decimal) -> int:
    return int(value.quantize(_CENT, rounding=ROUND_HALF_EVEN))


def today_value(
    value_source: str, own_value_minor: int | None, estimates: list[dict]
) -> int | None:
    """The latest RentCast estimate when the value source is RentCast, otherwise the owner's
    own figure; None when it is not known (13.3). Each estimate has "on_date" and
    "value_minor"."""
    if value_source == "own":
        return own_value_minor
    if not estimates:
        return None
    return max(estimates, key=lambda estimate: estimate["on_date"])["value_minor"]


def _numbers(series: dict[str, str]) -> dict[str, Decimal]:
    numbers = {}
    for month, text in series.items():
        try:
            number = Decimal(text)
        except (InvalidOperation, TypeError):
            continue
        if number.is_finite() and number > 0:
            numbers[month] = number
    return numbers


def joined_index(zip_series: dict[str, str], metro_series: dict[str, str]) -> dict[str, Decimal]:
    """The ZIP code's series, with each month it lacks taken from its metro area's series,
    scaled to meet the ZIP code's at its first month F: metro(m) × zip(F) ÷ metro(F). With no
    ZIP series, the metro series alone (13.12)."""
    own, metro = _numbers(zip_series), _numbers(metro_series)
    if not own:
        return dict(sorted(metro.items()))
    first = min(own)
    if first not in metro:
        return dict(sorted(own.items()))
    scale = own[first] / metro[first]
    joined = {month: value * scale for month, value in metro.items() if month not in own}
    joined.update(own)
    return dict(sorted(joined.items()))


def index_on(index: dict[str, Decimal], month_end: str) -> Decimal | None:
    """The index for a month end: its own value, the newest one for a month after the newest
    held, and the earliest one for a month before the earliest held."""
    if not index:
        return None
    if month_end in index:
        return index[month_end]
    months = list(index)
    if month_end > months[-1]:
        return index[months[-1]]
    if month_end < months[0]:
        return index[months[0]]
    earlier = [month for month in months if month <= month_end]
    return index[earlier[-1]]


def past_value(
    today_minor: int | None, index: dict[str, Decimal], month_end: str, bought_in: str | None
) -> int | None:
    """The value at a past month end: today × index(m) ÷ index(newest), to the cent (13.14).
    None before the month bought; today's value when there is no index."""
    if today_minor is None:
        return None
    if bought_in and month_end[:7] < bought_in:
        return None
    if not index:
        return today_minor
    newest = index[list(index)[-1]]
    then = index_on(index, month_end)
    return _cents(Decimal(today_minor) * then / newest)


def growth(index: dict[str, Decimal]) -> dict | None:
    """The slowest, typical and fastest compound yearly growth over every 120-month stretch
    of the index, as percent to 0.1, given 121 months or more (13.15):
    g = (index(s + 120) ÷ index(s))^(1/10) − 1; typical is the median, the mean of the two
    middle ones for an even count."""
    values = list(index.values())
    if len(values) <= STRETCH_MONTHS:
        return None
    rates = sorted(
        (values[start + STRETCH_MONTHS] / values[start]) ** Decimal("0.1") - 1
        for start in range(len(values) - STRETCH_MONTHS)
    )
    middle = len(rates) // 2
    typical = rates[middle] if len(rates) % 2 else (rates[middle - 1] + rates[middle]) / 2

    def percent(rate: Decimal) -> Decimal:
        return (rate * 100).quantize(_TENTH, rounding=ROUND_HALF_EVEN)

    return {
        "slowest": percent(rates[0]),
        "typical": percent(typical),
        "fastest": percent(rates[-1]),
        "months": len(values),
    }
