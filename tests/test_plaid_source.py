"""The Plaid data source, driven against the stand-in. Nothing here reaches Plaid."""

from datetime import date

import pytest
from household import net
from household.sources import plaid
from household.sources.base import CouldNotReach, NeedsSignIn, NotReady, Refused
from household.sources.plaid import Keys, PlaidSource
from plaid_double import (
    CLIENT_ID,
    SECRET,
    bank,
    broker,
    card_and_mortgage,
    spend,
)

KEYS = Keys(CLIENT_ID, SECRET)


def _source(double, login) -> PlaidSource:
    return PlaidSource(KEYS, double.add(login).token)


# -- the stand-in itself ---------------------------------------------------------


def test_each_switch_of_the_stand_in_changes_the_answer(double):
    login = double.add(broker())
    ask = lambda path, **body: plaid.call(KEYS, path, {"access_token": login.token, **body})  # noqa: E731
    window = {"start_date": "2026-01-01", "end_date": "2027-12-31",
              "options": {"count": 500, "offset": 0}}

    # A missing balance, a missing cost basis, a security without a ticker.
    assert ask("/accounts/get")["accounts"][0]["balances"]["current"] is not None
    login.accounts[0]["balances"]["current"] = None
    assert ask("/accounts/get")["accounts"][0]["balances"]["current"] is None
    login.holdings[0]["cost_basis"] = None
    login.securities[0]["ticker_symbol"] = None
    held = ask("/investments/holdings/get")
    assert held["holdings"][0]["cost_basis"] is None
    assert held["securities"][0]["ticker_symbol"] is None

    # History "not ready".
    assert len(ask("/investments/transactions/get", **window)["investment_transactions"]) == 3
    login.activity_not_ready = True
    with pytest.raises(NotReady):
        ask("/investments/transactions/get", **window)

    # A pending payment that posts, and a withdrawn transaction.
    card = card_and_mortgage()
    double.add(card)
    sync = lambda cursor=None: plaid.call(  # noqa: E731
        KEYS, "/transactions/sync", {"access_token": card.token, "cursor": cursor}
    )
    first = sync()
    assert len(first["added"]) == 1 and first["removed"] == []
    assert sync(first["next_cursor"])["added"] == []
    card.batch(
        added=[spend("c1-t2", "c1-crd-0005", 9.5, "2027-01-09", "POSTED", replaces="c1-t1")],
        removed=["c1-t1"],
    )
    second = sync(first["next_cursor"])
    assert second["added"][0]["pending_transaction_id"] == "c1-t1"
    assert second["removed"] == [{"transaction_id": "c1-t1", "account_id": None}]

    # A login that needs renewal, and an error from one institution.
    assert ask("/item/get")["item"]["error"] is None
    login.item_error = "ITEM_LOGIN_REQUIRED"
    assert ask("/item/get")["item"]["error"]["error_code"] == "ITEM_LOGIN_REQUIRED"
    login.error = "ITEM_LOGIN_REQUIRED"
    with pytest.raises(NeedsSignIn):
        ask("/accounts/get")
    login.error = "INSTITUTION_DOWN"
    with pytest.raises(Refused) as refused:
        ask("/accounts/get")
    assert refused.value.code == "INSTITUTION_DOWN"
    assert "free text" not in str(refused.value), "Plaid's own wording is never passed on"

    # A login carrying a forbidden product.
    assert ask("/item/get")["item"]["products"] == ["transactions"]
    login.products.append("transfer")
    assert "transfer" in ask("/item/get")["item"]["products"]

    # No internet, wrong keys, and an address that is not on the list.
    double.offline = True
    with pytest.raises(CouldNotReach):
        ask("/accounts/get")
    double.offline = False
    with pytest.raises(Refused) as refused:
        plaid.call(Keys("someone", "else"), "/accounts/get", {"access_token": login.token})
    assert refused.value.code == "INVALID_API_KEYS"
    sent = len(double.requests)
    with pytest.raises(net.NetError):
        ask("/item/remove")
    assert len(double.requests) == sent, "a refused address never reaches Plaid"


# -- the source ------------------------------------------------------------------


def test_login_accounts_and_balances(double):
    source = _source(double, bank())
    login = source.fetch_login()
    assert login == {
        "login_id": "item-1",
        "institution": "First Example Bank",
        "products": ["transactions"],
        "permission_ends_on": "2027-12-08",
        "error_code": None,
    }

    accounts = source.fetch_accounts()
    assert [(a["name"], a["kind"], a["current_minor"]) for a in accounts] == [
        ("Everyday Checking", "checking", 152033),
        ("Rainy Day Savings", "savings", 820000),
    ]
    assert source.fetch_balances() == [
        {"account_source_id": "b1-chk-0001", "current_minor": 152033, "available_minor": 149033,
         "limit_minor": None, "currency": "USD"},
        {"account_source_id": "b1-sav-0002", "current_minor": 820000, "available_minor": 820000,
         "limit_minor": None, "currency": "USD"},
    ]
    assert double.paths() == ["/item/get", "/accounts/get"], "accounts are asked for once"
    assert all(body["access_token"] for _, body in double.requests)


def test_transaction_changes_across_pages(double):
    login = bank()
    login.batch(added=[spend("b1-t4", "b1-chk-0001", 12.0, "2027-01-08", "SECOND PAGE")])
    login.history_complete = False
    source = _source(double, login)

    changes = source.fetch_transaction_changes(None)
    assert [t["source_id"] for t in changes["added"]] == ["b1-t1", "b1-t2", "b1-t3", "b1-t4"]
    assert [t["amount_minor"] for t in changes["added"]] == [-1999, 285000, 40000, -1200]
    assert changes["bookmark"] == "cursor-2"
    assert changes["complete"] is False, "older history is still arriving"
    assert double.paths().count("/transactions/sync") == 2

    # Nothing new since the bookmark.
    login.history_complete = True
    again = source.fetch_transaction_changes(changes["bookmark"])
    assert (again["added"], again["changed"], again["withdrawn"]) == ([], [], [])
    assert again["bookmark"] == "cursor-2" and again["complete"] is True

    # A change and a withdrawal arrive.
    changed = spend("b1-t1", "b1-chk-0001", 21.49, "2027-01-04", "MAPLE ST MARKET #12")
    login.batch(modified=[changed], removed=["b1-t3"])
    later = source.fetch_transaction_changes(again["bookmark"])
    assert [t["amount_minor"] for t in later["changed"]] == [-2149]
    assert later["withdrawn"] == ["b1-t3"]

    # The plain read by dates gives the latest state of each transaction.
    listed = source.fetch_transactions(date(2027, 1, 4), date(2027, 1, 5))
    assert [(t["source_id"], t["amount_minor"]) for t in listed] == [
        ("b1-t1", -2149), ("b1-t2", 285000)
    ]


def test_data_changing_between_pages_is_read_again(double):
    login = bank()
    login.batch(added=[spend("b1-t4", "b1-chk-0001", 12.0, "2027-01-08", "SECOND PAGE")])
    login.change_once_while_reading = True
    changes = _source(double, login).fetch_transaction_changes(None)
    assert len(changes["added"]) == 4, "each transaction once, though page 1 was read twice"


def test_holdings_and_investment_activity(double):
    login = broker()
    login.holdings[1]["cost_basis"] = None
    login.securities[1]["ticker_symbol"] = None
    source = _source(double, login)

    positions = source.fetch_holdings()
    assert len(positions) == 5
    first, second = positions[0], positions[1]
    assert first["quantity"] == "123.4567" and first["price"] == "200.01"
    assert first["value_minor"] == 2469257 and first["cost_basis_minor"] == 1800000
    assert first["security"]["ticker"] == "EXIDX" and first["price_on"] == "2027-01-08"
    assert second["cost_basis_minor"] is None and second["value_minor"] == 507500
    assert second["security"]["ticker"] is None
    assert second["security"]["name"] == "Example Bond Fund"
    assert positions[2]["security"]["cash_like"] is True

    double.page_size = 2  # so that the activity comes in two pages
    items = source.fetch_investment_activity(date(2025, 1, 10), date(2027, 1, 10))
    assert [i["source_id"] for i in items] == ["k1-i1", "k1-i2", "k1-i3"]
    assert [i["amount_minor"] for i in items] == [-50000, 1234, 30300]
    assert items[0]["security"]["ticker"] == "EXIDX" and items[1]["security"] is None
    asked = [body for path, body in double.requests if path == "/investments/transactions/get"]
    assert [body["options"]["offset"] for body in asked] == [0, 2]
    assert asked[0]["start_date"] == "2025-01-10" and asked[0]["end_date"] == "2027-01-10"

    # A window that holds only some of it.
    recent = source.fetch_investment_activity(date(2027, 1, 1), date(2027, 1, 10))
    assert [i["source_id"] for i in recent] == ["k1-i1", "k1-i2"]


def test_card_and_loan_details(double):
    source = _source(double, card_and_mortgage())
    card, loan = source.fetch_liabilities()
    assert card["details_of"] == "card" and card["account_source_id"] == "c1-crd-0005"
    assert card["statement_balance_minor"] == 38810 and card["minimum_payment_minor"] == 3500
    assert card["next_due_on"] == "2027-01-28" and card["purchase_rate"] == "21.24"
    assert loan["details_of"] == "loan" and loan["interest_rate"] == "3.375"
    assert loan["next_payment_on"] == "2027-02-01" and loan["next_payment_minor"] == 183055
    assert card["currency"] == loan["currency"] == "USD"


def test_each_kind_of_error(double):
    login = bank()
    source = _source(double, login)

    login.error = "ITEM_LOGIN_REQUIRED"
    with pytest.raises(NeedsSignIn) as needs:
        source.fetch_accounts()
    assert needs.value.code == "ITEM_LOGIN_REQUIRED"

    login.error = "INSTITUTION_NOT_RESPONDING"
    with pytest.raises(Refused) as refused:
        source.fetch_transaction_changes(None)
    assert refused.value.code == "INSTITUTION_NOT_RESPONDING"

    login.error = None
    login.activity_not_ready = True
    with pytest.raises(NotReady):
        source.fetch_investment_activity(date(2026, 1, 1), date(2027, 1, 1))

    double.offline = True
    with pytest.raises(CouldNotReach):
        source.fetch_login()


def test_a_record_of_an_unknown_shape_is_skipped_and_counted(double):
    login = bank()
    login.accounts.append({"name": "No id"})
    login.batches[0]["added"] += [
        {"transaction_id": "b1-odd", "account_id": "b1-chk-0001", "amount": "12.00",
         "date": "2027-01-07", "iso_currency_code": "USD"},
        "not a record at all",
    ]
    source = _source(double, login)

    assert len(source.fetch_accounts()) == 2
    assert source.skipped == 1
    changes = source.fetch_transaction_changes(None)
    assert len(changes["added"]) == 3
    assert source.skipped == 3

    # A position whose security is missing from the answer is skipped too.
    odd = broker()
    odd.securities = odd.securities[1:]
    holder = _source(double, odd)
    assert len(holder.fetch_holdings()) == 3
    assert holder.skipped == 2


def test_keys_come_from_credential_manager(credentials):
    assert plaid.stored_keys() is None
    credentials["plaid-client-id"] = CLIENT_ID
    assert plaid.stored_keys() is None, "both are needed"
    credentials["plaid-secret"] = SECRET
    assert plaid.stored_keys() == KEYS
