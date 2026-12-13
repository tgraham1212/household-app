"""Money as whole minor units plus a currency (requirements 4.1 to 4.3).

An amount is a whole number of the currency's smallest unit (cents for US
dollars). Whole numbers add up exactly; fractional numbers do not. See
docs/calculations.md, Calc 1.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

# Digits after the decimal point, for currencies that do not use 2.
_MINOR_DIGITS = {"JPY": 0, "KRW": 0, "BHD": 3, "KWD": 3}
_SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "CAD": "CA$"}


class MoneyError(Exception):
    """An amount was created or combined in a way that could lose accuracy."""


def minor_digits(currency: str) -> int:
    return _MINOR_DIGITS.get(currency, 2)


@dataclass(frozen=True, order=False)
class Money:
    minor: int
    currency: str

    def __post_init__(self) -> None:
        if isinstance(self.minor, bool) or not isinstance(self.minor, int):
            raise MoneyError(
                f"An amount must be a whole number of minor units, got {self.minor!r}. "
                "Use Money.parse for text such as '12.34'."
            )
        code = self.currency
        if not (isinstance(code, str) and len(code) == 3 and code.isalpha() and code.isupper()):
            raise MoneyError(f"A currency must be a 3-letter code such as USD, got {code!r}.")

    @classmethod
    def parse(cls, text: str, currency: str) -> Money:
        """Read an amount written in major units, such as '1,234.56'."""
        if not isinstance(text, str):
            raise MoneyError(f"Money.parse reads text, got {text!r}.")
        try:
            value = Decimal(text.replace(",", "").strip())
        except InvalidOperation as error:
            raise MoneyError(f"{text!r} is not an amount.") from error
        scaled = value.scaleb(minor_digits(currency))
        if scaled != scaled.to_integral_value():
            raise MoneyError(
                f"{text!r} has more decimal places than {currency} allows "
                f"({minor_digits(currency)})."
            )
        return cls(int(scaled), currency)

    @classmethod
    def from_decimal_number(cls, value: float | int, currency: str) -> Money:
        """Read an amount an outside service sent as a number, such as 19.99.

        The number's shortest written form is what the sender meant, so that is
        what is read; digits beyond the currency's own are rounded half to even
        (requirement 4.6, Calc 3).
        """
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise MoneyError(f"Money.from_decimal_number reads a number, got {value!r}.")
        if isinstance(value, float) and not math.isfinite(value):
            raise MoneyError(f"{value!r} is not an amount.")
        scaled = Decimal(repr(value)).scaleb(minor_digits(currency))
        return cls(int(scaled.quantize(Decimal(1), rounding=ROUND_HALF_EVEN)), currency)

    def _same_currency(self, other: Money) -> None:
        if not isinstance(other, Money):
            raise MoneyError(f"Money can only be combined with Money, got {other!r}.")
        if other.currency != self.currency:
            raise MoneyError(
                f"Amounts in {self.currency} and {other.currency} cannot be combined."
            )

    def __add__(self, other: Money) -> Money:
        self._same_currency(other)
        return Money(self.minor + other.minor, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._same_currency(other)
        return Money(self.minor - other.minor, self.currency)

    def __neg__(self) -> Money:
        return Money(-self.minor, self.currency)

    def format(self) -> str:
        """Text for display, built from the stored minor units alone."""
        digits = minor_digits(self.currency)
        whole, fraction = divmod(abs(self.minor), 10**digits)
        number = f"{whole:,}"
        if digits:
            number += f".{fraction:0{digits}d}"
        sign = "-" if self.minor < 0 else ""
        symbol = _SYMBOLS.get(self.currency)
        if symbol:
            return f"{sign}{symbol}{number}"
        return f"{sign}{number} {self.currency}"


def total(amounts: list[Money], currency: str) -> Money:
    """Exact sum of amounts that all share one currency."""
    result = Money(0, currency)
    for amount in amounts:
        result = result + amount
    return result
