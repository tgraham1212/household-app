"""Turning an institution's answers into the app's own records (Calc 3).

Everything above a data source works with the plain records made here, so
nothing else knows the outside service's field names. The rules, in short:

- amounts arrive as decimal numbers and become whole minor units (requirement 4.6);
- the outside service gives money leaving an account as positive, the app as
  negative, so transaction and activity amounts are negated;
- a balance keeps the institution's meaning: for a card or a loan it is what is owed;
- quantities and unit prices are not money and are kept as exact decimal text;
- a value that was not given stays empty (None), never 0 (requirement 10.9).
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from household.money import Money, MoneyError

KINDS = ("checking", "savings", "credit_card", "investment", "loan", "other")

_SAVINGS_SUBTYPES = {"savings", "money market", "cd"}


class ConvertError(Exception):
    """A record had a shape that cannot be read. The record is skipped and counted."""


def _text(record: dict, key: str) -> str | None:
    value = record.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ConvertError(f"'{key}' is not text.")
    return value or None


def _needed(record: dict, key: str) -> str:
    value = _text(record, key)
    if value is None:
        raise ConvertError(f"'{key}' is missing.")
    return value


def currency_of(record: dict) -> str | None:
    """The record's ISO currency code. An unofficial currency (crypto) gives none."""
    code = record.get("iso_currency_code")
    if isinstance(code, str) and len(code) == 3 and code.isalpha() and code.isupper():
        return code
    return None


def minor(value: object, currency: str | None, negate: bool = False) -> int | None:
    """Whole minor units of an amount, or None when it or its currency was not given."""
    if value is None or currency is None:
        return None
    try:
        amount = Money.from_decimal_number(value, currency)  # type: ignore[arg-type]
    except MoneyError as error:
        raise ConvertError(str(error)) from error
    return -amount.minor if negate else amount.minor


def decimal_text(value: object) -> str | None:
    """A quantity, unit price or rate as exact decimal text, from its shortest written form."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConvertError(f"{value!r} is not a number.")
    number = Decimal(repr(value))
    if not number.is_finite():
        raise ConvertError(f"{value!r} is not a finite number.")
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def day(value: object) -> str | None:
    """An ISO date (YYYY-MM-DD), or None when not given. A date and time keeps its date."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ConvertError(f"{value!r} is not a date.")
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError as error:
        raise ConvertError(f"{value!r} is not a date.") from error


def kind_of(reported_type: str | None, reported_subtype: str | None) -> str:
    """The app's kind of account for an institution's type and subtype."""
    if reported_type == "depository":
        if reported_subtype == "checking":
            return "checking"
        if reported_subtype in _SAVINGS_SUBTYPES:
            return "savings"
        return "other"
    if reported_type == "credit":
        return "credit_card"
    if reported_type == "loan":
        return "loan"
    if reported_type in ("investment", "brokerage"):
        return "investment"
    return "other"


def account(record: dict) -> dict:
    balances = record.get("balances") or {}
    if not isinstance(balances, dict):
        raise ConvertError("'balances' is not a group of values.")
    currency = currency_of(balances)
    reported_type = _text(record, "type")
    reported_subtype = _text(record, "subtype")
    return {
        "source_id": _needed(record, "account_id"),
        "name": _text(record, "name") or _text(record, "official_name") or "Account",
        "official_name": _text(record, "official_name"),
        "mask": _text(record, "mask"),
        "reported_type": reported_type,
        "reported_subtype": reported_subtype,
        "kind": kind_of(reported_type, reported_subtype),
        "currency": currency,
        "current_minor": minor(balances.get("current"), currency),
        "available_minor": minor(balances.get("available"), currency),
        "limit_minor": minor(balances.get("limit"), currency),
    }


def transaction(record: dict) -> dict:
    currency = currency_of(record)
    category = record.get("personal_finance_category") or {}
    if not isinstance(category, dict):
        raise ConvertError("'personal_finance_category' is not a group of values.")
    posted_on = day(record.get("date"))
    if posted_on is None:
        raise ConvertError("'date' is missing.")
    pending = record.get("pending", False)
    if not isinstance(pending, bool):
        raise ConvertError("'pending' is not yes or no.")
    return {
        "source_id": _needed(record, "transaction_id"),
        "account_source_id": _needed(record, "account_id"),
        "posted_on": posted_on,
        "purchased_on": day(record.get("authorized_date")),
        "description": _text(record, "name") or _text(record, "merchant_name") or "",
        "merchant": _text(record, "merchant_name"),
        "category": _text(category, "primary"),
        "subcategory": _text(category, "detailed"),
        "channel": _text(record, "payment_channel"),
        "pending": pending,
        "replaces": _text(record, "pending_transaction_id"),
        "amount_minor": minor(record.get("amount"), currency, negate=True),
        "currency": currency,
    }


def withdrawn(record: dict) -> str:
    """The id of a transaction the institution says no longer exists."""
    return _needed(record, "transaction_id")


def security(record: dict) -> dict:
    cash_like = record.get("is_cash_equivalent")
    return {
        "source_id": _needed(record, "security_id"),
        "ticker": _text(record, "ticker_symbol"),
        "name": _text(record, "name"),
        "kind": _text(record, "type"),
        "currency": currency_of(record),
        "cash_like": bool(cash_like) if cash_like is not None else None,
    }


def position(record: dict) -> dict:
    currency = currency_of(record)
    quantity = decimal_text(record.get("quantity"))
    if quantity is None:
        raise ConvertError("'quantity' is missing.")
    return {
        "account_source_id": _needed(record, "account_id"),
        "security_source_id": _needed(record, "security_id"),
        "quantity": quantity,
        "price": decimal_text(record.get("institution_price")),
        "price_on": day(record.get("institution_price_as_of")),
        "value_minor": minor(record.get("institution_value"), currency),
        "cost_basis_minor": minor(record.get("cost_basis"), currency),
        "currency": currency,
    }


def activity(record: dict) -> dict:
    currency = currency_of(record)
    on = day(record.get("date"))
    if on is None:
        raise ConvertError("'date' is missing.")
    return {
        "source_id": _needed(record, "investment_transaction_id"),
        "account_source_id": _needed(record, "account_id"),
        "security_source_id": _text(record, "security_id"),
        "on": on,
        "kind": _text(record, "type"),
        "subkind": _text(record, "subtype"),
        "quantity": decimal_text(record.get("quantity")),
        "price": decimal_text(record.get("price")),
        "amount_minor": minor(record.get("amount"), currency, negate=True),
        "fees_minor": minor(record.get("fees"), currency),
        "currency": currency,
        "description": _text(record, "name") or "",
    }


def _purchase_rate(record: dict) -> str | None:
    rates = record.get("aprs") or []
    if not isinstance(rates, list):
        raise ConvertError("'aprs' is not a list.")
    chosen = None
    for rate in rates:
        if not isinstance(rate, dict):
            raise ConvertError("'aprs' holds something that is not a rate.")
        if rate.get("apr_type") == "purchase_apr":
            return decimal_text(rate.get("apr_percentage"))
        chosen = chosen or rate
    return decimal_text(chosen.get("apr_percentage")) if chosen else None


def card_details(record: dict, currency: str | None) -> dict:
    """A credit card's statement details. The amounts are in the account's currency."""
    return {
        "account_source_id": _needed(record, "account_id"),
        "statement_balance_minor": minor(record.get("last_statement_balance"), currency),
        "statement_on": day(record.get("last_statement_issue_date")),
        "minimum_payment_minor": minor(record.get("minimum_payment_amount"), currency),
        "next_due_on": day(record.get("next_payment_due_date")),
        "last_payment_minor": minor(record.get("last_payment_amount"), currency),
        "last_payment_on": day(record.get("last_payment_date")),
        "purchase_rate": _purchase_rate(record),
        "currency": currency,
    }


_TERM = re.compile(r"\s*(\d+)\s*(year|month)s?\s*", re.IGNORECASE)


def term_months(value) -> int | None:
    """A loan's term in months, from Plaid's "30 year" or "180 month"; None for any other
    form, which is kept as not known rather than guessed at."""
    found = _TERM.fullmatch(value) if isinstance(value, str) else None
    if found is None or int(found.group(1)) == 0:
        return None
    return int(found.group(1)) * (12 if found.group(2).lower() == "year" else 1)


def loan_details(record: dict, currency: str | None) -> dict:
    """A mortgage's or a student loan's details. The amounts are in the account's currency."""
    rate = record.get("interest_rate")
    if isinstance(rate, dict):  # a mortgage
        interest_rate = decimal_text(rate.get("percentage"))
        next_payment = record.get("next_monthly_payment")
        maturity = record.get("maturity_date")
    else:  # a student loan
        interest_rate = decimal_text(record.get("interest_rate_percentage"))
        next_payment = record.get("minimum_payment_amount")
        maturity = record.get("expected_payoff_date")
    return {
        "account_source_id": _needed(record, "account_id"),
        "interest_rate": interest_rate,
        "next_payment_on": day(record.get("next_payment_due_date")),
        "next_payment_minor": minor(next_payment, currency),
        "maturity_on": day(maturity),
        "last_payment_minor": minor(record.get("last_payment_amount"), currency),
        "last_payment_on": day(record.get("last_payment_date")),
        "original_minor": minor(record.get("origination_principal_amount"), currency),
        "term_months": term_months(record.get("loan_term")),
        "currency": currency,
    }
