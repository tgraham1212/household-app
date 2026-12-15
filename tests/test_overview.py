"""The Overview's figures (requirements 11.23 to 11.26; Calcs 7 to 9)."""

from datetime import date

import pytest
from household.calculations import cash_flow, periods
from household.calculations.cash_flow import Coming, Entry
from household.calculations.net_worth import month_ends, net_worth
from household.calculations.recurring import Item

TODAY = date(2026, 12, 13)


def test_period_dates():
    # Where each period starts.
    starts = {period: periods.period_start(period, TODAY) for period in periods.PERIODS}
    assert starts == {
        "MTD": date(2026, 12, 1),
        "3M": date(2026, 10, 1),
        "6M": date(2026, 7, 1),
        "YTD": date(2026, 1, 1),
        "1Y": date(2026, 1, 1),
    }
    # Six months on 13 December 2026: 1 July to today, 6 months.
    assert periods.months_in(starts["6M"], TODAY) == [date(2026, m, 1) for m in range(7, 13)]
    # Opening the Overview.
    assert periods.DEFAULT_PERIOD == "MTD"

    # On 31 January 2027, across the turn of the year.
    day = date(2027, 1, 31)
    assert {period: periods.period_start(period, day) for period in periods.PERIODS} == {
        "MTD": date(2027, 1, 1),
        "3M": date(2026, 11, 1),
        "6M": date(2026, 8, 1),
        "YTD": date(2027, 1, 1),
        "1Y": date(2026, 2, 1),
    }
    with pytest.raises(ValueError):
        periods.period_start("2Y", day)


def test_usual_for_a_period():
    # Six months on 13 December: 421.00 x (5 + 13/31) = 2,281.548... -> 2,281.55.
    assert periods.period_share("6M", TODAY) == 5 + periods.Fraction(13, 31)
    assert periods.usual_for_period(42100, "6M", TODAY) == 228155
    # This month so far, and a whole year.
    assert periods.usual_for_period(42100, "MTD", TODAY) == 17655  # 421 x 13/31 = 176.548...
    assert periods.usual_for_period(42100, "1Y", TODAY) == 480755  # 421 x (11 + 13/31)
    # On the last day of a month, the month is whole.
    assert periods.usual_for_period(42100, "3M", date(2027, 1, 31)) == 126300


def _item(vendor, amount, next_on, direction="out", rhythm="monthly") -> Item:
    return Item(
        vendor=vendor, key=vendor.casefold(), direction=direction, rhythm=rhythm,
        amount_minor=amount, approximate=False, last_on=date(2026, 11, next_on.day),
        next_on=next_on, visits=6, low_minor=amount, high_minor=amount,
    )  # fmt: skip


def _entry(on, amount, counts_as) -> Entry:
    return Entry(0, on, amount, counts_as, None, "Someone", 1)


def test_still_to_come():
    coming = [
        Coming(_item("Streamline TV", 1799, date(2026, 12, 15)), "spending", None),
        Coming(_item("Daily Ledger News", 1500, date(2026, 12, 21)), "spending", None),
        Coming(_item("Cloudbox", 7603, date(2026, 12, 28)), "spending", None),
        Coming(_item("Brightwater Design", 285000, date(2026, 12, 15), "in"), "income", None),
        # A transfer to come.
        Coming(_item("Card payment", 120000, date(2026, 12, 22)), "not_counted", None),
        # Not this month, and already past.
        Coming(_item("Tempo Music", 1099, date(2027, 1, 4)), "spending", None),
        Coming(_item("Fit Club", 4500, date(2026, 12, 13)), "spending", None),
    ]
    so_far = [
        _entry(date(2026, 12, 1), 285000, "income"),
        _entry(date(2026, 12, 3), -64012, "spending"),
        _entry(date(2026, 12, 13), -4500, "spending"),
        _entry(date(2026, 12, 10), -50000, "not_counted"),
        _entry(date(2026, 11, 30), -9999, "spending"),  # last month
    ]

    ahead = cash_flow.month_ahead(so_far, coming, TODAY)

    # Bills and a paycheck to come, with the card payment listed but in neither figure.
    assert [(c.item.vendor, c.item.next_on.day) for c in ahead.coming] == [
        ("Brightwater Design", 15),
        ("Streamline TV", 15),
        ("Daily Ledger News", 21),
        ("Card payment", 22),
        ("Cloudbox", 28),
    ]
    assert ahead.spend_to_come_minor == 10902
    assert ahead.income_to_come_minor == 285000
    assert (ahead.spent_so_far_minor, ahead.earned_so_far_minor) == (68512, 285000)
    # Left at month end: 2,850.00 + 2,850.00 - 685.12 - 109.02.
    assert ahead.left_at_month_end_minor == 285000 + 285000 - 68512 - 10902


ACCOUNTS = [
    {"id": 1, "name": "Everyday Checking", "kind": "checking", "currency": "USD"},
    {"id": 2, "name": "Rainy Day Savings", "kind": "savings", "currency": "USD"},
    {"id": 3, "name": "Brokerage", "kind": "investment", "currency": "USD"},
    {"id": 4, "name": "Travel Card", "kind": "credit_card", "currency": "USD"},
    {"id": 5, "name": "Home Loan", "kind": "loan", "currency": "USD"},
]


def _balance(account_id, on, current):
    return {"account_id": account_id, "on_date": on, "current_minor": current}


def _property(name, value, currency="USD"):
    return {"name": name, "value_minor": value, "currency": currency}


def test_net_worth():
    # Five accounts.
    balances = [
        _balance(1, "2026-12-10", 200000),
        _balance(2, "2026-12-10", 1100000),
        _balance(3, "2026-12-10", 15000000),
        _balance(4, "2026-12-10", 120000),
        _balance(5, "2026-12-10", 27000000),
        # Older records, and one after the day asked for.
        _balance(1, "2026-11-30", 90000),
        _balance(1, "2026-12-20", 1),
    ]
    found = net_worth(ACCOUNTS, balances, TODAY)
    assert (found.total_minor, found.left_out) == (-10820000, [])

    # A balance not given.
    balances.append(_balance(2, "2026-12-12", None))
    found = net_worth(ACCOUNTS, balances, TODAY)
    assert (found.total_minor, found.left_out) == (-10820000 - 1100000, ["Rainy Day Savings"])

    # At each month end: November knows only the checking account's balance.
    ends = month_ends(ACCOUNTS, balances, [date(2026, 11, 1), date(2026, 12, 1)], TODAY)
    assert [(end.on, end.total_minor) for end in ends] == [
        (date(2026, 11, 30), 90000),
        (TODAY, -10820000 - 1100000),
    ]

    # A home and its mortgage.
    accounts = [ACCOUNTS[0], ACCOUNTS[4]]
    balances = [_balance(1, "2026-12-10", 200000), _balance(5, "2026-12-10", 18641100)]
    home = _property("Home", 43150000)
    found = net_worth(accounts, balances, TODAY, properties=[home])
    assert (found.total_minor, found.left_out) == (24708900, [])

    # A property with no value yet.
    cabin = _property("Cabin", None)
    found = net_worth(accounts, balances, TODAY, properties=[home, cabin])
    assert (found.total_minor, found.left_out) == (24708900, ["Cabin"])
