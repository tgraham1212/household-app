"""Requirements 12.26 to 12.28: the estimated tax on Brokerage trades."""

from datetime import date
from decimal import Decimal

from household.calculations import lots, taxes
from household.calculations.prices import PriceBook, Series

RATES = taxes.Rates(income=Decimal(22), long_term=Decimal(15), state=Decimal(5))
MSFT = 3


def _trade(bought, sold, cost, proceeds, taxed=True):
    return lots.Trade(7, 1, bought, sold, Decimal(1), cost, proceeds, False, taxed)


def _short(year, gain):
    return _trade(f"{year}-01-05", f"{year}-06-01", 1000000, 1000000 + gain)


def _long(year, gain):
    return _trade(f"{year - 2}-01-05", f"{year}-06-01", 1000000, 1000000 + gain)


# -- requirement 12.26 ------------------------------------------------------------


def test_tax_on_trades():
    # Two gains: 1,000.00 short term and 2,000.00 long term.
    (year,) = taxes.estimate([_short(2026, 100000), _long(2026, 200000)], RATES, 2026)
    assert (year.year, year.taxed_short, year.taxed_long, year.tax) == (2026, 100000, 200000, 67000)

    # A short-term loss of 500.00 is taken off a long-term gain of 2,000.00.
    (year,) = taxes.estimate([_short(2026, -50000), _long(2026, 200000)], RATES, 2026)
    assert (year.taxed_short, year.taxed_long, year.tax) == (0, 150000, 30000)

    # A Retirement account's trades are not taxed.
    retirement = _trade("2026-01-05", "2026-06-01", 1000000, 1500000, taxed=False)
    assert taxes.estimate([retirement], RATES, 2026) == []
    (year,) = taxes.estimate([retirement, _short(2026, 100000)], RATES, 2026)
    assert (year.tax, year.counted) == (27000, 1)

    # A trade without a cost is left out and counted as left out.
    unknown = _trade("2026-01-05", "2026-06-01", None, 900000)
    (year,) = taxes.estimate([unknown, _short(2026, 100000)], RATES, 2026)
    assert (year.tax, year.counted, year.left_out) == (27000, 1, 1)


# -- requirement 12.27 ------------------------------------------------------------


def test_net_loss():
    # 2025 lost 3,500.00 short term; 2026 gained 1,000.00 short term.
    loss, gain = taxes.estimate([_short(2025, -350000), _short(2026, 100000)], RATES, 2026)
    assert (loss.off_income, loss.saved, loss.carried_out_short) == (300000, 81000, -50000)
    assert (gain.carried_in_short, gain.taxed_short, gain.tax) == (-50000, 50000, 13500)

    # A long-term loss carried forward stays long term.
    loss, gain = taxes.estimate([_long(2025, -400000), _long(2026, 200000)], RATES, 2026)
    assert (loss.carried_out_short, loss.carried_out_long) == (0, -100000)
    assert (gain.taxed_long, gain.tax) == (100000, 20000)

    # A loss still carried keeps lowering income in the years after, with no trades.
    years = taxes.estimate([_short(2024, -800000)], RATES, 2026)
    assert [(one.year, one.off_income, one.carried_out_short) for one in years] == [
        (2024, 300000, -500000),
        (2025, 300000, -200000),
        (2026, 200000, 0),
    ]


# -- requirement 12.28 ------------------------------------------------------------


def test_long_term_soon():
    book = PriceBook(closes={"MSFT": Series.of({"2026-12-11": Decimal("452.10")})})
    soon = lots.Lot(7, MSFT, "2026-02-03", Decimal(10), 410000)
    at_a_loss = lots.Lot(7, MSFT, "2026-02-10", Decimal(10), 500000)
    too_far = lots.Lot(7, MSFT, "2026-06-01", Decimal(10), 400000)
    already = lots.Lot(7, MSFT, "2025-06-01", Decimal(10), 400000)
    before = lots.Lot(7, MSFT, "2026-01-20", Decimal(10), 400000, before=True)

    found = taxes.long_term_soon(
        [soon, at_a_loss, too_far, already, before], {MSFT: "MSFT"}, book, RATES, date(2026, 12, 13)
    )
    (listed,) = found
    assert listed.lot is soon
    assert (listed.long_term_from, listed.days) == (date(2027, 2, 4), 53)
    assert (listed.value, listed.gain, listed.tax_now, listed.tax_then) == (
        452100,
        42100,
        11367,
        8420,
    )
