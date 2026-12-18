"""Each account's month-end balances over 12 months, and one account's money in and out by
month (requirements 10.13, 10.28 and the count of 11.37, Calc 17). Written by the Accounts
piece."""

from datetime import date

import pytest
from household.connections import views
from household.connections.store import ConnectionProblem
from protection_tools import PASSWORD

TODAY = date(2026, 12, 13)


def _account(connection, name, kind, balances):
    account_id = connection.execute(
        "INSERT INTO accounts (name, kind, currency) VALUES (?, ?, 'USD')", (name, kind)
    ).lastrowid
    for on, minor in balances.items():
        connection.execute(
            "INSERT INTO balances (account_id, on_date, current_minor, currency)"
            " VALUES (?, ?, ?, 'USD')",
            (account_id, on, minor),
        )
    return account_id


def _spend(connection, account_id, on, amount, pending=0):
    connection.execute(
        "INSERT INTO transactions (account_id, posted_on, description, amount_minor, currency,"
        " pending) VALUES (?, ?, 'SOME SHOP', ?, 'USD', ?)",
        (account_id, on, amount, pending),
    )


@pytest.fixture
def profile(store):
    opened, _ = store.create("home", PASSWORD)
    yield opened
    opened.close()


def _by_name(profile):
    return {account["name"]: account for account in views.accounts(profile, TODAY)}


def _balances(account):
    return {entry["month"]: entry["balance"]["minor"] for entry in account["months"]}


def test_a_checking_accounts_december_so_far(profile):
    with profile.change() as connection:
        checking = _account(connection, "Everyday", "checking", {"2026-12-13": 5125453})
        _spend(connection, checking, "2025-12-20", 100000)  # the history starts here
        _spend(connection, checking, "2026-11-20", 570000)
        _spend(connection, checking, "2026-11-25", -377043)
        _spend(connection, checking, "2026-12-01", 285000)
        _spend(connection, checking, "2026-12-05", -214448)
        _spend(connection, checking, "2026-12-06", -90000, pending=1)  # left out
    found = views.account_months(profile, checking, TODAY)
    assert found["account_id"] == checking
    first, second, *_, oldest = found["months"]
    assert len(found["months"]) == 12
    assert first == {
        "month": "2026-12",
        "in": {"minor": 285000, "currency": "USD"},
        "out": {"minor": -214448, "currency": "USD"},
        "balance": {"minor": 5125453, "currency": "USD"},
        "so_far": True,
    }
    # November's end: December's change taken back off today's balance.
    assert second["month"] == "2026-11"
    assert second["so_far"] is False
    assert second["in"]["minor"] == 570000
    assert second["out"]["minor"] == -377043
    assert second["balance"]["minor"] == 5125453 - 285000 + 214448
    assert oldest["month"] == "2026-01"
    # Oldest first in the account's own list, ending with today's balance.
    mine = _by_name(profile)["Everyday"]
    assert [entry["month"] for entry in mine["months"]][-2:] == ["2026-11", "2026-12"]
    assert mine["months"][-1]["balance"] == {"minor": 5125453, "currency": "USD"}
    assert len(mine["months"]) == 12


def test_a_cards_payments_are_money_in_and_what_is_owed_is_the_balance(profile):
    with profile.change() as connection:
        card = _account(connection, "Rewards", "credit_card", {"2026-12-13": 59478})
        _spend(connection, card, "2026-01-03", -5000)
        _spend(connection, card, "2026-11-10", -116602)
        _spend(connection, card, "2026-11-20", 107616)  # a payment
        _spend(connection, card, "2026-12-02", -20000)
    november = views.account_months(profile, card, TODAY)["months"][1]
    assert november["month"] == "2026-11"
    assert november["in"]["minor"] == 107616
    assert november["out"]["minor"] == -116602
    # Owed at November's end: today's balance less December's charge.
    assert november["balance"]["minor"] == 59478 - 20000
    assert _by_name(profile)["Rewards"]["months"][-1]["balance"]["minor"] == 59478


def test_an_account_whose_history_begins_three_months_ago(profile):
    with profile.change() as connection:
        savings = _account(connection, "Rainy", "savings", {"2026-12-13": 150000})
        _spend(connection, savings, "2026-09-15", 100000)
        _spend(connection, savings, "2026-11-15", 20000)
        _spend(connection, savings, "2026-12-05", 10000)
    mine = _by_name(profile)["Rainy"]
    months = [entry["month"] for entry in mine["months"]]
    assert months == ["2026-09", "2026-10", "2026-11", "2026-12"]
    # September's end is worked back to 20000 + 10000 less than today's.
    assert _balances(mine)["2026-09"] == 150000 - 20000 - 10000
    first = 150000 - 30000
    assert mine["change"] == round((150000 - first) / first * 100, 1)
    assert [m["month"] for m in views.account_months(profile, savings, TODAY)["months"]] == [
        "2026-12",
        "2026-11",
        "2026-10",
        "2026-09",
    ]


def test_a_growing_savings_account(profile):
    with profile.change() as connection:
        savings = _account(connection, "Growing", "savings", {"2026-12-13": 1904541})
        _spend(connection, savings, "2026-01-10", 100)
        _spend(connection, savings, "2026-02-10", 368741)
    mine = _by_name(profile)["Growing"]
    assert mine["months"][0]["month"] == "2026-01"
    assert _balances(mine)["2026-01"] == 1535800
    assert mine["change"] == 24.0


def test_an_investment_account_with_no_transactions(profile):
    with profile.change() as connection:
        brokerage = _account(
            connection,
            "Brokerage",
            "investment",
            {"2026-06-30": 6000000, "2026-10-31": 6500000, "2026-12-13": 6566064},
        )
    mine = _by_name(profile)["Brokerage"]
    assert mine["transactions"] == 0
    # From the first recorded balance: June to December, none held flat before it.
    assert [entry["month"] for entry in mine["months"]][0] == "2026-06"
    assert _balances(mine)["2026-06"] == 6000000
    assert mine["months"][-1]["balance"]["minor"] == 6566064
    assert mine["change"] == 9.4
    found = views.account_months(profile, brokerage, TODAY)["months"]
    assert all(month["in"] is None and month["out"] is None for month in found)
    assert found[0]["balance"]["minor"] == 6566064
    assert found[0]["so_far"] is True


def test_a_balance_that_is_nothing_has_no_change_and_one_month_has_none(profile):
    with profile.change() as connection:
        _account(connection, "Empty", "checking", {"2026-11-30": 0, "2026-12-13": 5000})
        _account(connection, "New", "checking", {"2026-12-13": 5000})
        _account(connection, "Unread", "checking", {})
    found = _by_name(profile)
    assert found["Empty"]["change"] is None
    assert found["New"]["change"] is None
    assert len(found["New"]["months"]) == 1
    assert found["Unread"]["months"] == []
    assert found["Unread"]["change"] is None


def test_each_account_counts_its_transactions(profile):
    with profile.change() as connection:
        busy = _account(connection, "Busy", "checking", {"2026-12-13": 1000})
        _account(connection, "Quiet", "savings", {"2026-12-13": 1000})
        for day in ("2026-12-01", "2026-12-02", "2026-12-03"):
            _spend(connection, busy, day, -100)
        _spend(connection, busy, "2026-12-04", -100, pending=1)  # a pending one still counts
    found = _by_name(profile)
    assert found["Busy"]["transactions"] == 4
    assert found["Quiet"]["transactions"] == 0


def test_there_is_no_such_account(profile):
    with pytest.raises(ConnectionProblem):
        views.account_months(profile, 99, TODAY)
