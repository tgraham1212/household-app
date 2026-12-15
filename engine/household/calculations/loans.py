"""A loan's payment split, its schedule by year, and its past balances (Calc 15).

Exact decimals throughout; each cent is rounded half to even, as in Calc 1. A loan is taken
as fixed-rate and fully amortizing; each recorded balance puts it right again
(requirements 13.20 to 13.23).
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

_CENT = Decimal(1)


@dataclass(frozen=True)
class Loan:
    """What a loan's details give: the rate as percent a year in exact text, the next
    payment's amount and day, and the maturity day. Any of them may be missing."""

    rate: str | None
    next_payment_minor: int | None
    next_payment_on: str | None
    maturity_on: str | None


def _cents(value: Decimal) -> int:
    """Whole minor units, rounded half to even."""
    return int(value.quantize(_CENT, rounding=ROUND_HALF_EVEN))


def monthly_rate(rate: str | None) -> Decimal | None:
    """r = the yearly rate in percent ÷ 100 ÷ 12."""
    if rate is None:
        return None
    try:
        yearly = Decimal(rate)
    except InvalidOperation:
        return None
    if not yearly.is_finite() or yearly < 0:
        return None
    return yearly / 100 / 12


def payment_day(first: date, months_on: int) -> date:
    """The payment day `months_on` months after `first`, on its day of the month, clipped
    to the month's length."""
    month = first.month - 1 + months_on
    year, month = first.year + month // 12, month % 12 + 1
    return date(year, month, min(first.day, calendar.monthrange(year, month)[1]))


def payment_days(loan: Loan) -> list[date]:
    """Each monthly payment day from the next payment to maturity, both included."""
    if loan.next_payment_on is None or loan.maturity_on is None:
        return []
    first, last = date.fromisoformat(loan.next_payment_on), date.fromisoformat(loan.maturity_on)
    days, number = [], 0
    while (day := payment_day(first, number)) <= last or (
        (day.year, day.month) == (last.year, last.month)
    ):
        days.append(day)
        number += 1
    return days


def principal_and_interest(loan: Loan, balance_minor: int | None) -> int | None:
    """P = B·r ÷ (1 − (1 + r)^−n), to the cent; B ÷ n at a rate of 0. None when the rate,
    the maturity or the balance is not known (13.20)."""
    r = monthly_rate(loan.rate)
    n = len(payment_days(loan))
    if r is None or n == 0 or balance_minor is None:
        return None
    balance = Decimal(balance_minor)
    if r == 0:
        return _cents(balance / n)
    return _cents(balance * r / (1 - (1 + r) ** -n))


def escrow(loan: Loan, payment_minor: int | None) -> int | None:
    """The part of the next payment above principal and interest, when there is one (13.21)."""
    if loan.next_payment_minor is None or payment_minor is None:
        return None
    rest = loan.next_payment_minor - payment_minor
    return rest if rest > 0 else None


def schedule(loan: Loan, balance_minor: int | None) -> list[dict]:
    """Principal and interest for each calendar year to maturity (13.22): each month's
    interest is the balance times r, to the cent; the last payment clears the balance."""
    payment = principal_and_interest(loan, balance_minor)
    r = monthly_rate(loan.rate)
    if payment is None or r is None or balance_minor is None:
        return []
    days = payment_days(loan)
    years: dict[int, dict] = {}
    balance = balance_minor
    for number, day in enumerate(days):
        interest = _cents(Decimal(balance) * r)
        principal = balance if number == len(days) - 1 else min(balance, payment - interest)
        balance -= principal
        year = years.setdefault(
            day.year, {"year": day.year, "principal_minor": 0, "interest_minor": 0}
        )
        year["principal_minor"] += principal
        year["interest_minor"] += interest
        if balance <= 0:
            break
    return list(years.values())


def paid_off(loan: Loan) -> str | None:
    """The month of the last payment, as YYYY-MM, when the payments are known."""
    days = payment_days(loan)
    return f"{days[-1].year:04d}-{days[-1].month:02d}" if days else None


def past_balance(
    loan: Loan, anchor_minor: int, anchor_on: str, day: str, payment_minor: int | None
) -> int:
    """The balance at the end of `day`, worked back from the first balance recorded after
    it: one payment for each payment day after `day` and on or before the anchor's day,
    before = (after + P) ÷ (1 + r), to the cent (13.23). With P or r not known, the
    anchor's balance."""
    r = monthly_rate(loan.rate)
    if payment_minor is None or r is None or loan.next_payment_on is None:
        return anchor_minor
    first = date.fromisoformat(loan.next_payment_on)
    start, end = date.fromisoformat(day), date.fromisoformat(anchor_on)
    # The payment days between the two, found by months counted from the next payment,
    # then undone newest first.
    low = (start.year - first.year) * 12 + start.month - first.month
    high = (end.year - first.year) * 12 + end.month - first.month
    paid = [payment_day(first, number) for number in range(low, high + 1)]
    balance = anchor_minor
    for _ in sorted((d for d in paid if start < d <= end), reverse=True):
        balance = _cents((Decimal(balance) + payment_minor) / (1 + r))
    return balance
