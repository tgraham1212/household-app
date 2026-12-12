"""Requirements 4.1 to 4.3: money is exact."""

import pytest
from household.money import Money, MoneyError, total


def test_amount_is_integer_minor_units_with_currency():
    amount = Money.parse("1,234.56", "USD")
    assert amount == Money(123456, "USD")
    assert isinstance(amount.minor, int)

    for fractional in (12.34, 12.0, "12.34", True):
        with pytest.raises(MoneyError):
            Money(fractional, "USD")
    for currency in ("usd", "US", "DOLLARS", 840):
        with pytest.raises(MoneyError):
            Money(100, currency)
    with pytest.raises(MoneyError, match="decimal places"):
        Money.parse("1.234", "USD")
    with pytest.raises(MoneyError):
        Money.parse(12.34, "USD")


def test_sum_is_exact():
    dimes = [Money.parse("0.10", "USD")] * 10
    assert total(dimes, "USD") == Money(100, "USD")
    assert Money(100, "USD") - Money(33, "USD") == Money(67, "USD")

    with pytest.raises(MoneyError, match="USD and EUR"):
        Money(100, "USD") + Money(100, "EUR")


def test_format_from_minor_units():
    assert Money(123456, "USD").format() == "$1,234.56"
    assert Money(-500, "USD").format() == "-$5.00"
    assert Money(5, "USD").format() == "$0.05"
    assert Money(0, "USD").format() == "$0.00"
    assert Money(1500, "JPY").format() == "¥1,500"
    assert Money(123456, "CHF").format() == "1,234.56 CHF"


def test_yen_has_no_minor_digits():
    assert Money.parse("1500", "JPY") == Money(1500, "JPY")
    with pytest.raises(MoneyError):
        Money.parse("1500.5", "JPY")
