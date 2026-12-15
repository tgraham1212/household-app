"""Requirements 12.8 to 12.18: what the investment accounts held, and how they did."""

import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from household.calculations import holdings_history as hh
from household.calculations import returns
from household.calculations.prices import PriceBook, Series
from household.connections import views
from household.connections.refresh import refresh
from household.investments import accounts as investment_accounts
from plaid_double import Login, account, connected
from protection_tools import PASSWORD

DAY = date(2027, 1, 10)
NOW = "2027-01-10T15:00:00Z"
DOC = Path(__file__).resolve().parents[1] / "docs" / "investments.md"


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _documented_subtypes() -> set[str]:
    text = DOC.read_text(encoding="utf-8")
    listed = text.split("<!-- retirement-subtypes")[1].split("<!-- end of retirement-subtypes")[0]
    return {name.lower() for name in re.findall(r"`([^`]+)`", listed)}


def _types(profile) -> dict[str, tuple[str | None, bool]]:
    return {
        one["name"]: (one["investment_type"], one["investment_type_set_by_owner"])
        for one in views.accounts(profile)
    }


# -- requirement 12.8 -----------------------------------------------------------


def test_retirement_or_brokerage(store, home, double):
    login = Login(
        "Example Brokerage",
        accounts=[
            account("k1-ira-0001", "Rollover IRA", "investment", "ira", 1000.0),
            account("k1-401-0002", "Work 401k", "investment", "401k", 2000.0),
            account("k1-brk-0003", "Taxable", "investment", "brokerage", 3000.0),
            account("k1-chk-0004", "Sweep Checking", "depository", "checking", 40.0),
        ],
        products=["investments"],
    )
    connected(home, double, login)
    refresh(home, store, DAY, NOW)

    # Reported subtypes: ira and 401k are Retirement, brokerage is Brokerage.
    assert _types(home) == {
        "Rollover IRA": ("retirement", False),
        "Work 401k": ("retirement", False),
        "Taxable": ("brokerage", False),
        "Sweep Checking": (None, False),
    }

    # The owner's choice is kept by a later refresh.
    taxable = next(one["id"] for one in views.accounts(home) if one["name"] == "Taxable")
    investment_accounts.set_type(home, taxable, "retirement")
    refresh(home, store, DAY, "2027-01-10T18:00:00Z")
    assert _types(home)["Taxable"] == ("retirement", True)
    # And given back, it follows its subtype again.
    investment_accounts.set_type(home, taxable, None)
    assert _types(home)["Taxable"] == ("brokerage", False)

    # Every subtype in docs/investments.md is Retirement, and the code holds no other.
    documented = _documented_subtypes()
    assert len(documented) == 33
    assert documented == investment_accounts.RETIREMENT_SUBTYPES
    for subtype in documented:
        assert investment_accounts.type_of(subtype) == "retirement", subtype
        assert investment_accounts.type_of(subtype.upper()) == "retirement", subtype
    for other in ("brokerage", "cash management", "mutual fund", "trust", "", None):
        assert investment_accounts.type_of(other) == "brokerage", other


# -- Calc 11 and 12 on invented rows ----------------------------------------------

AAPL, NFBND, FUND, CASH = 1, 2, 3, 4
SECURITIES = {
    AAPL: hh.Security(AAPL, "AAPL"),
    NFBND: hh.Security(NFBND, "NFBND"),
    FUND: hh.Security(FUND, None),  # a trust fund with no market price
    CASH: hh.Security(CASH, "NFMMX", cash_like=True),
}


def _book(closes=None, adjusted=None, splits=None, broker=None, bonds=()) -> PriceBook:
    def series(by_symbol):
        return {
            key: Series.of({on: Decimal(price) for on, price in days.items()})
            for key, days in (by_symbol or {}).items()
        }

    return PriceBook(
        closes=series(closes),
        adjusted=series(adjusted),
        splits={
            symbol: {on: Decimal(f) for on, f in days.items()}
            for symbol, days in (splits or {}).items()
        },
        broker=series(broker),
        bonds=set(bonds),
    )


def _item(number, on, kind, subkind, security=None, quantity=None, price=None, amount=None):
    return hh.Item(
        id=number,
        on=on,
        kind=kind,
        subkind=subkind,
        security_id=security,
        quantity=Decimal(quantity) if quantity is not None else None,
        price=Decimal(price) if price is not None else None,
        amount_minor=amount,
    )


def _rows(positions, items=(), cash=None, balances=None) -> hh.AccountRows:
    return hh.AccountRows(
        account_id=7,
        securities=SECURITIES,
        positions={
            on: {sid: Decimal(q) for sid, q in held.items()} for on, held in positions.items()
        },
        cash=cash or {},
        items=list(items),
        balances=balances or {},
    )


# -- requirement 12.9 -------------------------------------------------------------


def test_past_holdings():
    # A buy and a sale: 150 AAPL now, 20 bought on 2026-09-09, 10 sold on 2026-06-01.
    items = [
        _item(1, "2026-09-09", "buy", "buy", AAPL, "20", "180", -360000),
        _item(2, "2026-06-01", "sell", "sell", AAPL, "-10", "170", 170000),
        # A security sold in full: the last 40 NFBND on 2025-10-02.
        _item(3, "2025-10-02", "sell", "sell", NFBND, "40", "50", 200000),
    ]
    history = hh.rebuild(
        _rows({"2026-12-13": {AAPL: 150}}, items), _book(), "2025-01-01", "2026-12-13"
    )
    assert history.quantity_on(AAPL, "2026-12-13") == 150
    assert history.quantity_on(AAPL, "2026-08-01") == 130
    assert history.quantity_on(AAPL, "2026-05-01") == 140
    assert history.quantity_on(NFBND, "2025-10-01") == 40
    assert history.quantity_on(NFBND, "2025-10-02") == 0
    assert history.quantity_on(NFBND, "2026-12-13") == 0

    # A 4-for-1 split Plaid did not report, from Tiingo: the days before hold a quarter.
    book = _book(splits={"AAPL": {"2026-08-31": "4"}})
    history = hh.rebuild(
        _rows({"2026-12-13": {AAPL: 150}}, items[:1]), book, "2026-08-01", "2026-12-13"
    )
    assert history.quantity_on(AAPL, "2026-08-31") == 130
    assert history.quantity_on(AAPL, "2026-08-30") == Decimal("32.5")

    # When Plaid reports the split itself, Tiingo's factor is not applied a second time.
    reported = [*items[:1], _item(4, "2026-08-31", "transfer", "split", AAPL, "97.5")]
    history = hh.rebuild(
        _rows({"2026-12-13": {AAPL: 150}}, reported), book, "2026-08-01", "2026-12-13"
    )
    assert history.quantity_on(AAPL, "2026-08-30") == Decimal("32.5")


# -- requirement 12.10 ------------------------------------------------------------


def test_value_on_a_day():
    # A Saturday takes Friday's close: 10 AAPL at 189.98 are worth 1,899.80.
    book = _book(closes={"AAPL": {"2026-12-11": "189.98"}})
    history = hh.rebuild(_rows({"2026-12-13": {AAPL: 10}}), book, "2026-12-10", "2026-12-13")
    assert history.value_on("2026-12-12") == 189980
    assert history.value_on("2026-12-10") is None, "no price yet: no value, never a guess"

    # A fund with no market price takes the broker's price from the last refresh before.
    book = _book(broker={FUND: {"2026-11-20": "41.2537"}})
    history = hh.rebuild(_rows({"2026-12-13": {FUND: 100}}), book, "2026-11-20", "2026-12-13")
    assert history.value_on("2026-12-01") == 412537

    # The broker's price is newer than the last close held: it is used.
    book = _book(closes={"AAPL": {"2026-12-10": "189.98"}}, broker={AAPL: {"2026-12-11": "191.20"}})
    history = hh.rebuild(_rows({"2026-12-13": {AAPL: 10}}), book, "2026-12-10", "2026-12-13")
    assert history.value_on("2026-12-10") == 189980
    assert history.value_on("2026-12-11") == 191200

    # Both price the same day: the market close is used.
    book = _book(closes={"AAPL": {"2026-12-11": "190.05"}}, broker={AAPL: {"2026-12-11": "190.10"}})
    history = hh.rebuild(_rows({"2026-12-13": {AAPL: 10}}), book, "2026-12-10", "2026-12-13")
    assert history.value_on("2026-12-11") == 190050

    # A bond priced only later takes the broker's first price on the days before it.
    book = _book(broker={NFBND: {"2026-03-16": "98.40"}}, bonds={NFBND})
    history = hh.rebuild(_rows({"2026-12-13": {NFBND: 20}}), book, "2025-06-01", "2026-12-13")
    assert history.value_on("2025-06-02") == 196800
    # A fund that is not a bond, with no price before a day, has no value on that day.
    book = _book(broker={FUND: {"2026-03-16": "98.40"}})
    history = hh.rebuild(_rows({"2026-12-13": {FUND: 20}}), book, "2025-06-01", "2026-12-13")
    assert history.value_on("2025-06-02") is None


# -- requirement 12.11 ------------------------------------------------------------


def test_past_cash():
    items = [
        _item(1, "2026-12-01", "cash", "dividend", AAPL, amount=5000),
        _item(2, "2026-11-20", "buy", "buy", AAPL, "3", "100", -30000),
        # Money moved into the cash fund changes no cash held.
        _item(3, "2026-11-25", "buy", "buy", CASH, "200", "1", -20000),
    ]
    rows = _rows({"2026-12-13": {AAPL: 3}}, items, cash={"2026-12-13": 100000})
    history = hh.rebuild(rows, _book(), "2026-11-01", "2026-12-13")
    cash = dict(zip(history.days, history.cash, strict=True))
    assert cash["2026-12-13"] == 100000
    assert cash["2026-11-30"] == 95000
    assert cash["2026-11-15"] == 125000


# -- requirement 12.18 ------------------------------------------------------------


def test_rebuilt_value_is_checked():
    book = _book(closes={"AAPL": {"2026-11-01": "100"}})
    rows = _rows(
        # Two refreshes, with no activity between: 20 shares went missing.
        {"2026-11-20": {AAPL: 500}, "2026-12-20": {AAPL: 480}},
        balances={"2026-11-10": 5000000, "2026-11-20": 5000000, "2026-12-20": 4810000},
    )
    history = hh.rebuild(rows, book, "2026-11-01", "2026-12-20")
    assert history.account_id == 7
    assert history.mismatches == [{"day": "2026-11-20", "rebuilt": 4800000, "balance": 5000000}]
    # Each refresh is trusted as it is: the day itself shows what was recorded.
    assert history.value_on("2026-11-20") == 5000000

    # An item of a kind the table does not list is named too.
    odd = _item(9, "2026-12-01", "cancel", "cancel", AAPL, "-1", amount=0)
    assert hh.rebuild(
        _rows({"2026-12-20": {AAPL: 480}}, [odd]), book, "2026-11-01", "2026-12-20"
    ).unlisted == [odd]


# -- requirement 12.12 ------------------------------------------------------------


def test_money_put_in():
    book = _book(closes={"AAPL": {"2026-01-01": "180"}})
    items = [
        _item(1, "2026-03-02", "cash", "contribution", amount=50000),
        _item(2, "2026-03-16", "cash", "dividend", AAPL, amount=4000),
        # Shares moved in from another broker, valued at the day's close of 180.00.
        _item(3, "2026-04-01", "transfer", "transfer", AAPL, "10"),
        # A 401(k) payroll contribution, bought straight into a fund.
        _item(4, "2026-04-15", "buy", "contribution", AAPL, "1", "180", -18000),
    ]
    rows = _rows({"2026-05-01": {AAPL: 21}}, items, cash={"2026-05-01": 54000})
    history = hh.rebuild(rows, book, "2026-03-01", "2026-05-01")
    assert history.put_in == {"2026-03-02": 50000, "2026-04-01": 180000, "2026-04-15": 18000}
    assert history.dividends == {"2026-03-16": 4000}

    found = returns.series(history)
    assert returns.money_put_in(found, "2026-03-01", "2026-05-01") == 248000
    # Prices did not move: the dividend is the whole gain.
    split = returns.breakdown(found, "2026-03-01", "2026-05-01")
    assert (split.put_in, split.dividends, split.price_changes, split.gain) == (
        248000,
        4000,
        0,
        4000,
    )


# -- requirement 12.13 ------------------------------------------------------------


def test_periods():
    today = date(2026, 12, 13)
    assert {period: returns.period_start(period, today) for period in returns.PERIODS} == {
        "3M": date(2026, 9, 13),
        "6M": date(2026, 6, 13),
        "YTD": date(2025, 12, 31),
        "1Y": date(2025, 12, 13),
        "2Y": date(2024, 12, 13),
    }
    assert returns.period_start("3M", date(2027, 5, 31)) == date(2027, 2, 28)
    with pytest.raises(ValueError):
        returns.period_start("MTD", today)


# -- requirement 12.14 ------------------------------------------------------------


def test_time_weighted_return():
    # 10,000 at the start, 11,000 after day 1, 16,500 after day 2 with 5,000 put in.
    found = returns.Series(
        ["2026-12-10", "2026-12-11", "2026-12-12"],
        [1000000, 1100000, 1650000],
        {"2026-12-12": 500000},
        {},
    )
    result = returns.time_weighted(found, "2026-12-10", "2026-12-12")
    assert abs(result.ratio - Decimal("0.15")) < Decimal("1e-20")
    assert returns.percent(result.ratio) == Decimal("15.0") and result.since is None

    # An account younger than the period runs from its first value.
    young = returns.Series(
        ["2024-12-13", "2025-08-03", "2025-08-04", "2025-08-05"],
        [0, 0, 100000, 101000],
        {"2025-08-04": 100000},
        {},
    )
    result = returns.time_weighted(young, "2024-12-13", "2025-08-05")
    assert result.since == "2025-08-04" and result.ratio == Decimal("0.01")

    # A group is its accounts' values and money put in added together.
    one = hh.History(1, ["2026-12-10", "2026-12-11"], [{}, {}], [0, 0], [100, 110], {}, {}, [], [])
    two = hh.History(
        2,
        ["2026-12-10", "2026-12-11"],
        [{}, {}],
        [0, 0],
        [300, 390],
        {"2026-12-11": 60},
        {},
        [],
        [],
    )
    group = returns.combined([one, two])
    assert group.values == [400, 500] and group.put_in == {"2026-12-11": 60}
    assert returns.time_weighted(group, "2026-12-10", "2026-12-11").ratio == Decimal("0.1")


# -- requirement 12.15 ------------------------------------------------------------


def test_market_return():
    book = _book(adjusted={"SPY": {"2024-12-13": "400.00", "2026-12-11": "493.60"}})
    ratio = returns.market_return(book, "2024-12-13", "2026-12-13")
    assert ratio == Decimal("0.234") and returns.percent(ratio) == Decimal("23.4")
    assert returns.market_return(_book(), "2024-12-13", "2026-12-13") is None


# -- requirement 12.16 ------------------------------------------------------------


def test_against_the_market():
    assert returns.points(Decimal("0.198"), Decimal("0.234")) == Decimal("-3.6")
    assert returns.points(Decimal("0.25"), Decimal("0.234")) == Decimal("1.6")
    assert returns.points(None, Decimal("0.234")) is None


# -- requirement 12.17 ------------------------------------------------------------


def test_change_in_value():
    found = returns.Series(
        ["2024-12-13", "2025-12-13", "2026-12-13"],
        [20000000, 23000000, 26200000],
        {"2025-06-01": 2400000},
        {"2025-09-01": 600000},
    )
    split = returns.breakdown(found, "2024-12-13", "2026-12-13")
    assert (split.start, split.put_in, split.dividends, split.price_changes, split.end) == (
        20000000,
        2400000,
        600000,
        3200000,
        26200000,
    )
    assert split.gain == 3800000
    assert split.start + split.put_in + split.dividends + split.price_changes == split.end
