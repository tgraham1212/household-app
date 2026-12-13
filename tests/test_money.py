"""Requirements 4.1 to 4.4: money is exact."""

import re

import pytest
from household import money
from household.money import Money, MoneyError, total

from tools.checks import UI_SRC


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


def test_decimal_numbers_become_exact_minor_units():
    # An ordinary amount: 19.99 is held by a computer as 19.989999..., and still reads 1999.
    assert Money.from_decimal_number(19.99, "USD") == Money(1999, "USD")
    assert Money.from_decimal_number(-0.07, "USD") == Money(-7, "USD")
    assert Money.from_decimal_number(12, "USD") == Money(1200, "USD")
    assert Money.from_decimal_number(1200.0, "JPY") == Money(1200, "JPY")

    # Many received amounts are totalled.
    dimes = [Money.from_decimal_number(0.10, "USD") for _ in range(1000)]
    assert total(dimes, "USD") == Money(10000, "USD")

    # More digits than the currency has: half goes to the even neighbour.
    assert Money.from_decimal_number(2.345, "USD") == Money(234, "USD")
    assert Money.from_decimal_number(2.355, "USD") == Money(236, "USD")
    assert Money.from_decimal_number(2.3449, "USD") == Money(234, "USD")

    # Something that is not a finite number.
    for bad in (float("nan"), float("inf"), "19.99", None, True):
        with pytest.raises(MoneyError):
            Money.from_decimal_number(bad, "USD")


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


def _screen_currency_tables(text: str) -> tuple[dict[str, int], dict[str, str]]:
    """The screen's lists of currency decimal places and symbols, read from its code."""

    def block(name: str) -> str:
        return re.search(rf"const {name}\b[^=]*=\s*\{{([^}}]*)\}}", text).group(1)

    digits = {c: int(d) for c, d in re.findall(r"([A-Z]{3}):\s*(\d+)", block("MINOR_DIGITS"))}
    symbols = dict(re.findall(r'([A-Z]{3}):\s*"([^"]+)"', block("SYMBOLS")))
    return digits, symbols


def test_screen_currency_digits_match_engine():
    text = (UI_SRC / "format" / "money.ts").read_text(encoding="utf-8")
    digits, symbols = _screen_currency_tables(text)
    assert digits == money._MINOR_DIGITS
    assert symbols == money._SYMBOLS


def test_currency_comparison_sees_a_difference():
    text = (UI_SRC / "format" / "money.ts").read_text(encoding="utf-8")
    digits, symbols = _screen_currency_tables(text.replace("KWD: 3", "KWD: 2"))
    assert digits != money._MINOR_DIGITS
    assert digits["KWD"] == 2
    assert symbols == money._SYMBOLS
