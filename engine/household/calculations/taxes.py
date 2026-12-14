"""Estimated tax on trades (Calc 14, requirements 12.26 to 12.28, design Decision 8).

Only Brokerage trades are taxed when sold. For each year, oldest first, short- and
long-term gains are netted against losses of the other term; a gain left is taxed at the
owner's rates, and a loss left is taken off income up to 3,000.00, the rest carried to
the next year keeping its term. Wash sales and dividends are left out. This is an
estimate to plan with, not a tax return.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

from household.calculations.holdings_history import worth
from household.calculations.lots import LONG, Lot, Trade, long_term_from
from household.calculations.prices import PriceBook

INCOME_LIMIT = 300000  # 3,000.00: the most of a net loss taken off income in a year
SOON_DAYS = 90  # lots becoming long term within this many days are listed (12.28)
DEFAULT_RATES = {"income": Decimal(22), "long_term": Decimal(15), "state": Decimal(5)}


@dataclass(frozen=True)
class Rates:
    """Percentages: income (and short term), long term, and state."""

    income: Decimal
    long_term: Decimal
    state: Decimal

    @property
    def short(self) -> Decimal:
        return (self.income + self.state) / 100

    @property
    def long(self) -> Decimal:
        return (self.long_term + self.state) / 100


def _cents(amount: Decimal) -> int:
    return int(amount.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


@dataclass(frozen=True)
class YearTax:
    year: int
    short_gain: int  # the year's own short-term gain (a loss when negative)
    long_gain: int
    carried_in_short: int  # losses carried in, as negative amounts
    carried_in_long: int
    taxed_short: int  # what is taxed after netting
    taxed_long: int
    tax: int  # the estimated tax, in minor units
    off_income: int  # the loss taken off income
    saved: int  # the tax saved by it
    carried_out_short: int
    carried_out_long: int
    counted: int  # trades counted
    left_out: int  # trades left out for having no cost (12.22)


def estimate(trades: list[Trade], rates: Rates, through_year: int) -> list[YearTax]:
    """The tax on Brokerage trades for each year from the first sale through `through_year`
    (12.26, 12.27)."""
    taxed = [trade for trade in trades if trade.taxed]
    if not taxed:
        return []
    first = min(int(trade.sold[:4]) for trade in taxed)
    years = []
    carry_short = carry_long = 0
    for year in range(first, max(through_year, first) + 1):
        sold = [trade for trade in taxed if int(trade.sold[:4]) == year]
        known = [trade for trade in sold if trade.gain is not None]
        short_gain = sum(trade.gain for trade in known if trade.counted_term != LONG)
        long_gain = sum(trade.gain for trade in known if trade.counted_term == LONG)
        short_net, long_net = short_gain + carry_short, long_gain + carry_long
        # A loss of one term is taken off a gain of the other.
        if short_net < 0 < long_net or long_net < 0 < short_net:
            total = short_net + long_net
            if total >= 0:
                short_net, long_net = (total, 0) if short_net > 0 else (0, total)
            else:
                short_net, long_net = (total, 0) if short_net < 0 else (0, total)
        tax = off_income = saved = 0
        out_short = out_long = 0
        if short_net >= 0 and long_net >= 0:
            tax = _cents(short_net * rates.short + long_net * rates.long)
        else:
            loss = -(short_net + long_net)
            off_income = min(loss, INCOME_LIMIT)
            from_short = min(-short_net, off_income) if short_net < 0 else 0
            from_long = off_income - from_short
            saved = _cents(off_income * rates.short)
            out_short, out_long = short_net + from_short, long_net + from_long
        years.append(
            YearTax(
                year=year,
                short_gain=short_gain,
                long_gain=long_gain,
                carried_in_short=carry_short,
                carried_in_long=carry_long,
                taxed_short=max(short_net, 0),
                taxed_long=max(long_net, 0),
                tax=tax,
                off_income=off_income,
                saved=saved,
                carried_out_short=out_short,
                carried_out_long=out_long,
                counted=len(known),
                left_out=len(sold) - len(known),
            )
        )
        carry_short, carry_long = out_short, out_long
    return years


@dataclass(frozen=True)
class Soon:
    lot: Lot
    long_term_from: date
    days: int
    value: int
    gain: int
    tax_now: int
    tax_then: int


def long_term_soon(
    lots: list[Lot], symbols: dict[int, str | None], book: PriceBook, rates: Rates, today: date
) -> list[Soon]:
    """Open Brokerage lots with a gain that become long term within 90 days, soonest first,
    with the tax on the gain if sold today and if sold on that day (12.28)."""
    found = []
    for lot in lots:
        if lot.before or lot.cost is None or lot.shares <= 0:
            continue
        starts = long_term_from(lot.opened)
        days = (starts - today).days
        if not 0 < days <= SOON_DAYS:
            continue
        price = book.close(lot.security_id, symbols.get(lot.security_id), today.isoformat())
        if price is None:
            continue
        value = worth(lot.shares, price)
        gain = value - lot.cost
        if gain <= 0:
            continue
        found.append(
            Soon(
                lot,
                starts,
                days,
                value,
                gain,
                _cents(gain * rates.short),
                _cents(gain * rates.long),
            )
        )
    return sorted(found, key=lambda soon: (soon.long_term_from, soon.lot.security_id))
