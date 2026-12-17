"""The price chart of an opened holding is in today's shares (Calc 10, requirement 12.31).

A price before a split is divided by the split's factor; values, gains and lots stay raw."""

from datetime import date
from decimal import Decimal

import pytest
from household.calculations.prices import split_adjusted
from household.investments import views
from protection_tools import PASSWORD

TODAY = date(2026, 12, 13)


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def D(text: str) -> Decimal:
    return Decimal(text)


# -- the function ----------------------------------------------------------------


def test_a_price_before_a_split_is_divided_by_its_factor():
    days = [("2026-08-31", D("400.00")), ("2026-09-01", D("100.00")), ("2026-09-02", D("101.00"))]
    assert split_adjusted(days, {"2026-09-01": D(4)}) == [
        ("2026-08-31", D("100.00")),
        ("2026-09-01", D("100.00")),
        ("2026-09-02", D("101.00")),
    ]


def test_several_splits_multiply_and_a_split_day_itself_is_not_divided():
    days = [("2026-01-05", D("600")), ("2026-03-02", D("300")), ("2026-06-01", D("100"))]
    splits = {"2026-03-02": D(2), "2026-06-01": D(3)}
    assert [price for _, price in split_adjusted(days, splits)] == [D(100), D(100), D(100)]


def test_no_splits_leaves_the_prices_alone():
    days = [("2026-01-05", D("12.34"))]
    assert split_adjusted(days, {}) == days


def test_a_reverse_split_multiplies():
    days = [("2026-01-05", D("2.50")), ("2026-02-01", D("10.00"))]
    assert split_adjusted(days, {"2026-02-01": D("0.25")}) == [
        ("2026-01-05", D("10.00")),
        ("2026-02-01", D("10.00")),
    ]


def test_a_price_is_a_decimal_to_at_most_six_places():
    (_, price) = split_adjusted([("2026-01-05", D("100"))], {"2026-02-01": D(3)})[0]
    assert price == D("33.333333")


# -- the opened holding ------------------------------------------------------------


def _holding_of(profile, ticker, positions, activity, closes=()):
    """An account holding one invented security; returns the opened holding."""
    with profile.change() as db:
        account = db.execute(
            "INSERT INTO accounts (name, kind, currency) VALUES ('Invented', 'investment', 'USD')"
        ).lastrowid
        security = db.execute(
            "INSERT INTO securities (source_id, ticker, name, kind, cash_like)"
            " VALUES ('src-1', ?, 'Invented Splitter', 'equity', 0)",
            (ticker,),
        ).lastrowid
        for on, quantity, price, value in positions:
            db.execute(
                "INSERT INTO positions (account_id, security_id, on_date, quantity, price,"
                " price_on, value_minor, currency) VALUES (?, ?, ?, ?, ?, ?, ?, 'USD')",
                (account, security, on, quantity, price, on, value),
            )
        for number, (on, kind, subkind, quantity, price, amount) in enumerate(activity):
            db.execute(
                "INSERT INTO investment_activity (account_id, security_id, source_id, on_date,"
                " kind, subkind, quantity, price, amount_minor, currency)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'USD')",
                (account, security, f"item-{number}", on, kind, subkind, quantity, price, amount),
            )
        for on, close, factor in closes:
            db.execute(
                "INSERT INTO prices (symbol, on_date, close, adj_close, split_factor)"
                " VALUES (?, ?, ?, ?, ?)",
                (ticker, on, close, close, factor),
            )
    return views.holding(profile, TODAY, security)


def _chart(opened):
    return [(point["on"], D(point["close"])) for point in opened["prices"]]


def test_a_market_priced_holding_is_charted_in_todays_shares(home):
    # 10 shares bought at 400.00; a 4-for-1 split on 1 September; 40 shares worth 100.00 now.
    opened = _holding_of(
        home,
        "SPLT",
        positions=[("2026-12-10", "40", "100.00", 400000)],
        activity=[("2026-06-01", "buy", "buy", "10", "400.00", -400000)],
        closes=[
            ("2026-06-01", "400.00", "1"),
            ("2026-08-31", "404.00", "1"),
            ("2026-09-01", "101.00", "4"),
            ("2026-12-10", "100.00", "1"),
        ],
    )
    assert _chart(opened) == [
        ("2026-06-01", D("100.00")),
        ("2026-08-31", D("101.00")),
        ("2026-09-01", D("101.00")),
        ("2026-12-10", D("100.00")),
    ]
    assert [(buy["on"], D(buy["price"])) for buy in opened["buys"]] == [
        ("2026-06-01", D("100.00"))
    ]
    # Values, gains and lots are as they were: raw quantities and prices.
    assert opened["value"]["minor"] == 400000
    assert opened["shares"] == "40"
    lot = opened["groups"][0]["lots"][0]
    assert lot["shares"] == "40" and lot["cost"]["minor"] == 400000


def test_a_broker_priced_holding_takes_the_ratio_from_plaids_split(home):
    # No ticker, so no market price. 10 shares before the split, 30 more added by it.
    opened = _holding_of(
        home,
        None,
        positions=[("2026-12-10", "40", "100.00", 400000)],
        activity=[
            ("2026-06-01", "buy", "buy", "6", "400.00", -240000),
            ("2026-08-15", "buy", "buy", "4", "404.00", -161600),
            ("2026-09-01", "transfer", "split", "30", None, 0),
        ],
    )
    assert _chart(opened) == [
        ("2026-06-01", D("100.00")),
        ("2026-08-15", D("101.00")),
        ("2026-12-10", D("100.00")),
    ]
    assert [D(buy["price"]) for buy in opened["buys"]] == [D("100.00"), D("101.00")]
    assert opened["value"]["minor"] == 400000
    assert opened["shares"] == "40"


def test_a_broker_split_that_cannot_be_worked_out_leaves_the_prices_raw(home):
    # The split item arrives with no shares held before it: no ratio, so nothing is guessed.
    opened = _holding_of(
        home,
        None,
        positions=[("2026-12-10", "40", "100.00", 400000)],
        activity=[
            ("2026-06-01", "buy", "buy", "5", "400.00", -200000),
            ("2026-09-01", "transfer", "split", "40", None, 0),
        ],
    )
    assert _chart(opened)[0] == ("2026-06-01", D("400.00"))
    assert [D(buy["price"]) for buy in opened["buys"]] == [D("400.00")]
