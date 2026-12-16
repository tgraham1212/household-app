"""Calc 3: an institution's answers become the app's records. All values are invented."""

import pytest
from household.connections import convert
from household.connections.convert import ConvertError


def test_amounts_become_minor_units_with_the_sign_turned():
    spent = convert.transaction(
        {
            "transaction_id": "t-1",
            "account_id": "a-1",
            "amount": 19.99,  # money leaving the account, as the service writes it
            "iso_currency_code": "USD",
            "date": "2027-01-10",
            "authorized_date": "2027-01-09",
            "name": "MAPLE ST MARKET #12",
            "merchant_name": "Maple Street Market",
            "pending": False,
            "pending_transaction_id": "t-0",
            "personal_finance_category": {"primary": "FOOD_AND_DRINK", "detailed": "GROCERIES"},
            "payment_channel": "in store",
        }
    )
    assert spent == {
        "source_id": "t-1",
        "account_source_id": "a-1",
        "posted_on": "2027-01-10",
        "purchased_on": "2027-01-09",
        "description": "MAPLE ST MARKET #12",
        "merchant": "Maple Street Market",
        "category": "FOOD_AND_DRINK",
        "subcategory": "GROCERIES",
        "channel": "in store",
        "pending": False,
        "replaces": "t-0",
        "amount_minor": -1999,
        "currency": "USD",
    }
    paid_in = convert.transaction(
        {"transaction_id": "t-2", "account_id": "a-1", "amount": -2850, "date": "2027-01-15",
         "iso_currency_code": "USD", "name": "Paycheck"}
    )
    assert paid_in["amount_minor"] == 285000
    assert paid_in["merchant"] is None and paid_in["category"] is None
    assert paid_in["purchased_on"] is None and paid_in["pending"] is False


def test_a_balance_keeps_the_institutions_meaning():
    card = convert.account(
        {
            "account_id": "a-2",
            "name": "Rewards Card",
            "official_name": "Example Rewards Visa",
            "mask": "4321",
            "type": "credit",
            "subtype": "credit card",
            "balances": {"current": 412.5, "available": None, "limit": 5000,
                         "iso_currency_code": "USD"},
        }
    )
    # What is owed on a card is a positive figure; the kind says it is a debt.
    assert card["kind"] == "credit_card"
    assert card["current_minor"] == 41250
    assert card["available_minor"] is None
    assert card["limit_minor"] == 500000
    assert (card["reported_type"], card["reported_subtype"]) == ("credit", "credit card")


def test_values_not_given_stay_empty():
    bare = convert.account({"account_id": "a-3", "type": "investment", "balances": {}})
    assert bare["current_minor"] is None and bare["currency"] is None
    assert bare["name"] == "Account" and bare["mask"] is None

    held = convert.position(
        {"account_id": "a-3", "security_id": "s-1", "quantity": 12.3456,
         "institution_price": 101.2345, "institution_value": 1249.8, "cost_basis": None,
         "iso_currency_code": "USD"}
    )
    assert held["value_minor"] == 124980
    assert held["cost_basis_minor"] is None
    assert held["price_on"] is None

    unnamed = convert.security({"security_id": "s-2", "name": "Example Stable Value Fund"})
    assert unnamed["ticker"] is None and unnamed["cash_like"] is None

    # An unofficial currency (no ISO code): the record is kept, its amounts are not given.
    coin = convert.position(
        {"account_id": "a-3", "security_id": "s-3", "quantity": 0.5,
         "institution_value": 100.0, "unofficial_currency_code": "XYZCOIN"}
    )
    assert coin["quantity"] == "0.5"
    assert coin["value_minor"] is None and coin["currency"] is None


def test_quantities_and_prices_are_exact_decimal_text():
    assert convert.decimal_text(12.3456) == "12.3456"
    assert convert.decimal_text(101.2345) == "101.2345"
    assert convert.decimal_text(10) == "10"
    assert convert.decimal_text(10.0) == "10"
    assert convert.decimal_text(0.1 + 0.2) == "0.30000000000000004"  # nothing is rounded
    assert convert.decimal_text(1e-7) == "0.0000001"
    assert convert.decimal_text(-0.0) == "0"
    assert convert.decimal_text(None) is None
    for bad in ("12", True, float("nan")):
        with pytest.raises(ConvertError):
            convert.decimal_text(bad)


def test_dates():
    assert convert.day("2027-01-10") == "2027-01-10"
    assert convert.day("2027-12-08T00:00:00Z") == "2027-12-08"
    assert convert.day(None) is None
    for bad in ("10/01/2027", 20270110, ""):
        with pytest.raises(ConvertError):
            convert.day(bad)


@pytest.mark.parametrize(
    ("reported", "kind"),
    [
        (("depository", "checking"), "checking"),
        (("depository", "savings"), "savings"),
        (("depository", "money market"), "savings"),
        (("depository", "cd"), "savings"),
        (("depository", "prepaid"), "other"),
        (("credit", "credit card"), "credit_card"),
        (("loan", "mortgage"), "loan"),
        (("loan", "student"), "loan"),
        (("investment", "ira"), "investment"),
        (("investment", "401k"), "investment"),
        (("brokerage", "brokerage"), "investment"),
        (("other", None), "other"),
        ((None, None), "other"),
    ],
)
def test_kinds(reported, kind):
    assert convert.kind_of(*reported) == kind
    assert kind in convert.KINDS


def test_investment_activity():
    bought = convert.activity(
        {"investment_transaction_id": "i-1", "account_id": "a-3", "security_id": "s-1",
         "date": "2027-01-04", "name": "BUY EXAMPLE INDEX FUND", "quantity": 2.5,
         "price": 100.1, "amount": 250.25, "fees": 0, "type": "buy", "subtype": "buy",
         "iso_currency_code": "USD"}
    )
    assert bought["amount_minor"] == -25025, "a buy is money out of cash"
    assert bought["fees_minor"] == 0, "a fee given as 0 is 0, not 'not given'"
    assert (bought["quantity"], bought["price"]) == ("2.5", "100.1")
    assert (bought["kind"], bought["subkind"], bought["on"]) == ("buy", "buy", "2027-01-04")

    paid = convert.activity(
        {"investment_transaction_id": "i-2", "account_id": "a-3", "security_id": None,
         "date": "2027-01-05", "name": "DIVIDEND", "amount": -12.34, "type": "cash",
         "subtype": "dividend", "iso_currency_code": "USD"}
    )
    assert paid["amount_minor"] == 1234
    assert paid["security_source_id"] is None and paid["fees_minor"] is None


def test_card_and_loan_details():
    card = convert.card_details(
        {"account_id": "a-2", "last_statement_balance": 388.1,
         "last_statement_issue_date": "2027-01-02", "minimum_payment_amount": 35,
         "next_payment_due_date": "2027-01-28", "last_payment_amount": 402.77,
         "last_payment_date": "2026-12-27",
         "aprs": [{"apr_type": "cash_apr", "apr_percentage": 29.99},
                  {"apr_type": "purchase_apr", "apr_percentage": 21.24}]},
        "USD",
    )
    assert card["statement_balance_minor"] == 38810
    assert card["minimum_payment_minor"] == 3500
    assert card["next_due_on"] == "2027-01-28"
    assert card["purchase_rate"] == "21.24"

    mortgage = convert.loan_details(
        {"account_id": "a-4", "interest_rate": {"percentage": 3.375, "type": "fixed"},
         "next_monthly_payment": 1830.55, "next_payment_due_date": "2027-02-01",
         "maturity_date": "2051-06-01", "origination_principal_amount": 300000,
         "loan_term": "30 year"},
        "USD",
    )
    assert mortgage["interest_rate"] == "3.375"
    assert mortgage["next_payment_minor"] == 183055
    assert mortgage["maturity_on"] == "2051-06-01"
    assert mortgage["last_payment_minor"] is None
    # The original amount and the term, kept for a lender that gives no maturity date.
    assert (mortgage["original_minor"], mortgage["term_months"]) == (30000000, 360)
    for term, months in (
        ("15 year", 180), ("180 month", 180), ("30 Years", 360), ("thirty years", None),
        ("30", None), ("0 year", None), (None, None), (30, None),
    ):
        assert convert.term_months(term) == months, term

    student = convert.loan_details(
        {"account_id": "a-5", "interest_rate_percentage": 5.25, "minimum_payment_amount": 120,
         "expected_payoff_date": "2031-09-01"},
        None,
    )
    assert student["interest_rate"] == "5.25" and student["maturity_on"] == "2031-09-01"
    assert student["next_payment_minor"] is None, "no currency, so the amount is not given"
    assert (student["original_minor"], student["term_months"]) == (None, None)


def test_a_record_of_an_unknown_shape_is_refused():
    for broken in (
        {"account_id": "a-1", "amount": 1.0, "date": "2027-01-10"},  # no id
        {"transaction_id": "t", "account_id": "a-1", "amount": "1.00", "date": "2027-01-10",
         "iso_currency_code": "USD"},  # amount as text
        {"transaction_id": "t", "account_id": "a-1", "amount": 1.0},  # no date
        {"transaction_id": "t", "account_id": 7, "amount": 1.0, "date": "2027-01-10"},
    ):
        with pytest.raises(ConvertError):
            convert.transaction(broken)
    assert convert.withdrawn({"transaction_id": "t-9", "account_id": "a-1"}) == "t-9"
