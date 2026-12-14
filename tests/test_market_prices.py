"""Requirements 12.1 to 12.7: daily prices are read from Tiingo, and nothing else is sent."""

from datetime import date

import pytest
from conftest import enter
from household import demo, net
from household.api import create_app
from household.connections.refresh import Refresher, refresh
from household.investments import market
from household.sources.base import CouldNotReach, Refused
from household.sources.tiingo import KEY_REFUSED, NOT_FOUND, OVER_LIMIT, TiingoSource
from plaid_double import Login, account, bank, broker, connected, hold
from protection_tools import PASSWORD, make_profile, sign_in
from tiingo_double import KEY, TiingoDouble

DAY = date(2027, 1, 10)  # a Sunday
NEXT_DAY = date(2027, 1, 11)
NOW = "2027-01-10T15:00:00Z"
TWO_YEARS_BEFORE = "2025-01-10"


@pytest.fixture
def stand_in(monkeypatch):
    """Tiingo's stand-in alone, for tests of the source itself."""
    double = TiingoDouble()
    monkeypatch.setattr(net, "send", double.send)
    return double


def _source() -> TiingoSource:
    return TiingoSource(KEY)


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _security(security_id, ticker, name, kind, cash_like=False):
    return {
        "security_id": security_id,
        "ticker_symbol": ticker,
        "name": name,
        "type": kind,
        "is_cash_equivalent": cash_like,
        "iso_currency_code": "USD",
    }


def _holding(account_id, security_id, quantity, price):
    return {
        "account_id": account_id,
        "security_id": security_id,
        "quantity": quantity,
        "institution_price": price,
        "institution_price_as_of": "2027-01-08",
        "institution_value": round(quantity * price, 2),
        "cost_basis": None,
        "iso_currency_code": "USD",
    }


def _sale(item_id, account_id, security_id, on, quantity, price):
    return {
        "investment_transaction_id": item_id,
        "account_id": account_id,
        "security_id": security_id,
        "date": on,
        "name": "SELL",
        "type": "sell",
        "subtype": "sell",
        "quantity": -quantity,
        "price": price,
        "amount": -round(quantity * price, 2),
        "fees": 0,
        "iso_currency_code": "USD",
    }


def _known(tiingo, *symbols):
    for number, symbol in enumerate(symbols):
        tiingo.known(symbol, 100 + number)


def _prices(profile) -> dict[tuple[str, str], tuple[str, str, str]]:
    with profile.read() as connection:
        return {
            (row[0], row[1]): (row[2], row[3], row[4])
            for row in connection.execute(
                "SELECT symbol, on_date, close, adj_close, split_factor FROM prices"
            )
        }


def _outcomes(profile) -> dict[str, str]:
    with profile.read() as connection:
        return dict(connection.execute("SELECT symbol, outcome FROM price_reads").fetchall())


def _many(count: int) -> Login:
    """A brokerage account holding `count` invented funds."""
    funds = [f"ZZ{number:02d}" for number in range(count)]
    login = Login(
        "Example Many Funds",
        accounts=[account("m1-brk-0009", "Many Funds", "investment", "brokerage", 1000.0)],
        securities=[_security(f"m1-{fund}", fund, f"Fund {fund}", "etf") for fund in funds],
        holdings=[_holding("m1-brk-0009", f"m1-{fund}", 1, 10.0) for fund in funds],
        products=["investments"],
    )
    return login


# -- requirement 12.1 -----------------------------------------------------------


def test_prices_are_read_for_held_symbols(store, home, double, tiingo):
    login = broker()
    ira = login.accounts[0]["account_id"]
    # A fund sold in full in 2025, a cash fund and a holding without a symbol.
    login.securities += [
        _security("k1-sec-old", "EXOLD", "Example Fund Sold In Full", "mutual fund"),
        _security("k1-sec-mmf", "EXMMF", "Example Money Market", "mutual fund", cash_like=True),
        _security("k1-sec-cd", None, "Example Certificate of Deposit", "fixed income"),
    ]
    login.holdings += [_holding(ira, "k1-sec-mmf", 100, 1), _holding(ira, "k1-sec-cd", 1, 1000)]
    login.activity.append(_sale("k1-i9", ira, "k1-sec-old", "2025-06-02", 10, 50.0))
    connected(home, double, login)
    _known(tiingo, "EXBND", "EXIDX", "EXOLD", "SPY")

    result = refresh(home, store, DAY, NOW)

    # Every symbol held at any time, and the S&P 500 fund, two years back; no cash, no blank.
    assert tiingo.ranges_asked() == {
        symbol: (TWO_YEARS_BEFORE, DAY.isoformat()) for symbol in ("EXBND", "EXIDX", "EXOLD", "SPY")
    }
    assert tiingo.symbols_asked() == ["EXBND", "EXIDX", "EXOLD", "SPY"]
    assert result["prices"] == "Market prices: 4 symbols read."
    assert result["stored"] is True
    held = _prices(home)
    # 2025-01-10 to 2027-01-08 holds 521 weekdays.
    assert sum(1 for symbol, _ in held if symbol == "SPY") == 521
    assert {symbol for symbol, _ in held} == {"EXBND", "EXIDX", "EXOLD", "SPY"}
    assert _outcomes(home) == dict.fromkeys(("EXBND", "EXIDX", "EXOLD", "SPY"), "read")


# -- requirement 12.2 -----------------------------------------------------------


# -- requirement 12.2 -----------------------------------------------------------


def test_only_symbols_and_dates_are_sent(store, home, double, tiingo):
    # The source alone: the exact address, with a dot in a symbol written as a dash.
    tiingo.known("AAPL", 180)
    tiingo.known("BRK-B", 410)
    _source().fetch_daily_prices("AAPL", date(2026, 12, 7), date(2026, 12, 11))
    _source().fetch_daily_prices("BRK.B", date(2026, 12, 7), date(2026, 12, 11))
    assert [url for url, _ in tiingo.requests] == [
        "https://api.tiingo.com/tiingo/daily/AAPL/prices?startDate=2026-12-07&endDate=2026-12-11",
        "https://api.tiingo.com/tiingo/daily/BRK-B/prices?startDate=2026-12-07&endDate=2026-12-11",
    ]

    # Every request of a refresh: no account name, quantity or amount; the key in a header.
    connected(home, double, bank(), broker())
    _known(tiingo, "EXBND", "EXIDX", "SPY")
    refresh(home, store, DAY, NOW)
    assert len(tiingo.requests) == 5
    told = " ".join(url + " " + " ".join(headers.values()) for url, headers in tiingo.requests)
    for private in (
        "Retirement",
        "Brokerage",
        "Example",
        "123.4567",
        "24692.57",
        "200.01",
        "0003",
        "k1-",
        "Everyday Checking",
        "1520.33",
    ):
        assert private not in told
    for url, headers in tiingo.requests:
        assert url.startswith("https://api.tiingo.com/tiingo/daily/")
        assert KEY not in url, "the key travels in a header, never in the address"
        assert headers["authorization"] == f"Token {KEY}"
        assert set(headers) <= {"authorization", "content-type", "user-agent", "host"}


# -- requirement 12.3 -----------------------------------------------------------


@pytest.fixture
def engine(store, double, tiingo):
    """The engine with the stand-ins for Plaid and Tiingo, and the refresh run on the spot."""
    engine = create_app(
        store=store,
        refresher=Refresher(store, today=lambda: DAY, now=lambda: NOW, run=lambda work: work()),
        today=lambda: DAY,
    )
    yield engine
    engine.state.sign_in.lock()


def test_tiingo_is_contacted_only_on_request(engine, store, double, tiingo):
    _known(tiingo, "EXBND", "EXIDX", "SPY")
    make_profile(store, "home")
    hold(double, bank(), broker())
    client = enter(engine)
    assert sign_in(client, "home").status_code == 200
    assert client.post("/api/connections/take-over").status_code == 200
    for path in (
        "/api/accounts",
        "/api/holdings",
        "/api/transactions",
        "/api/connections",
        "/api/overview",
        "/api/categories",
        "/api/cash-flow/year-grid",
    ):
        assert client.get(path).status_code == 200, path
    assert tiingo.requests == [], "starting, signing in and opening views sends nothing"

    # The owner asks for a refresh: now, and only now, prices are read.
    refreshed = client.post("/api/connections/refresh").json()["refresh"]["result"]
    assert refreshed["prices"] == "Market prices: 3 symbols read."
    assert len(tiingo.requests) == 3

    # The demo profile holds no connection: its refresh sends nothing, its prices stay.
    tiingo.requests.clear()
    engine.state.sign_in.lock()
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        before = _prices(profile)
        result = refresh(profile, store, DAY, NOW)
        assert result["message"] == "There are no connections to refresh."
        assert tiingo.requests == []
        assert _prices(profile) == before
    finally:
        profile.close()


# -- requirement 12.4 -----------------------------------------------------------


def test_each_symbol_is_read_once_a_day(store, home, double, tiingo):
    connected(home, double, broker())
    _known(tiingo, "EXBND", "EXIDX", "SPY")
    refresh(home, store, DAY, NOW)
    assert len(tiingo.requests) == 3

    # A second refresh the same day asks Tiingo for nothing.
    again = refresh(home, store, DAY, "2027-01-10T19:30:00Z")
    assert len(tiingo.requests) == 3
    assert again["prices"] == "Market prices: 0 symbols read."

    # The next day: only the days after the last price held (Friday 2027-01-08).
    tiingo.requests.clear()
    refresh(home, store, NEXT_DAY, "2027-01-11T15:00:00Z")
    assert tiingo.ranges_asked() == {
        symbol: ("2027-01-09", "2027-01-11") for symbol in ("EXBND", "EXIDX", "SPY")
    }
    assert ("SPY", "2027-01-11") in _prices(home)


# -- requirement 12.5 -----------------------------------------------------------


def test_requests_are_capped(store, home, double, tiingo):
    login = _many(59)  # 59 funds and SPY: 60 symbols
    connected(home, double, login)
    _known(tiingo, *(security["ticker_symbol"] for security in login.securities), "SPY")

    first = refresh(home, store, DAY, NOW)
    assert len(tiingo.requests) == market.MOST_REQUESTS == 45
    assert first["prices"] == "Market prices: 45 symbols read, 15 left for the next refresh."

    asked = set(tiingo.symbols_asked())
    tiingo.requests.clear()
    second = refresh(home, store, DAY, "2027-01-10T16:00:00Z")
    assert len(tiingo.requests) == 15
    assert asked.isdisjoint(tiingo.symbols_asked())
    assert second["prices"] == "Market prices: 15 symbols read."
    assert len(_outcomes(home)) == 60


# -- requirement 12.6 -----------------------------------------------------------


def test_a_failure_at_tiingo_leaves_the_rest(store, home, double, tiingo, credentials):
    login = broker()
    ira = login.accounts[0]["account_id"]
    login.securities.append(_security("k1-sec-scv", "NFSCV", "Example Small Value", "etf"))
    login.holdings.append(_holding(ira, "k1-sec-scv", 10, 30.0))
    connected(home, double, bank(), login)
    _known(tiingo, "EXBND", "EXIDX", "SPY")

    # No key on this PC: both connections are read as usual, and no price is asked for.
    key = credentials.pop("tiingo-key")
    result = refresh(home, store, date(2027, 1, 8), "2027-01-08T15:00:00Z")
    assert [one["ok"] for one in result["connections"]] == [True, True]
    assert result["prices"] == (
        "Market prices were not read: no Tiingo key is held on this PC. "
        "Values use the broker's prices."
    )
    assert tiingo.requests == [] and _prices(home) == {}
    credentials["tiingo-key"] = key

    # A symbol Tiingo does not know: the others are stored and that one is named.
    result = refresh(home, store, DAY, NOW)
    assert result["prices"] == ("Market prices: 3 symbols read, 1 not known to Tiingo (NFSCV).")
    assert {symbol for symbol, _ in _prices(home)} == {"EXBND", "EXIDX", "SPY"}
    assert _outcomes(home)["NFSCV"] == "not_found"
    held = _prices(home)

    # Tiingo cannot be reached: the prices held stay, the connections are still read.
    tiingo.offline = True
    result = refresh(home, store, NEXT_DAY, "2027-01-11T15:00:00Z")
    assert all(one["ok"] for one in result["connections"])
    assert result["prices"].endswith(
        "Tiingo could not be reached, so the prices held are unchanged."
    )
    assert _prices(home) == held

    # The key is refused: nothing is read.
    tiingo.offline, tiingo.refuse_key = False, True
    tiingo.requests.clear()
    result = refresh(home, store, NEXT_DAY, "2027-01-11T16:00:00Z")
    assert result["prices"] == (
        "Market prices: 0 symbols read. Tiingo refused the key, so no prices were read."
    )
    assert len(tiingo.requests) == 1 and _prices(home) == held

    # Tiingo's limit is reached after one answer: that one is kept, the rest wait.
    tiingo.refuse_key, tiingo.limit_after = False, 1
    tiingo.requests.clear()
    result = refresh(home, store, NEXT_DAY, "2027-01-11T17:00:00Z")
    assert result["prices"] == (
        "Market prices: 1 symbol read, 3 left for the next refresh."
        " Tiingo's free limit was reached."
    )
    assert len(_prices(home)) == len(held) + 1


# -- requirement 12.7 -----------------------------------------------------------


def test_prices_are_kept_exactly(stand_in, store, home):
    stand_in.set("AAPL", "2026-12-11", 189.98, adj_close=187.4012, split=1.0)
    prices = _source().fetch_daily_prices("AAPL", date(2026, 12, 11), date(2026, 12, 13))

    # Saturday and Sunday have no price; Friday's is kept as the exact text given.
    assert prices == [
        {"on": "2026-12-11", "close": "189.98", "adj_close": "187.4012", "split_factor": "1"}
    ]

    # A day read twice, with different figures: one record, holding the later figures.
    later = [{"on": "2026-12-11", "close": "190.02", "adj_close": "187.5", "split_factor": "1"}]
    for records in (prices, later):
        with home.change() as connection:
            market.store(connection, {"prices": {"AAPL": records}, "outcomes": {}}, DAY)
    assert _prices(home) == {("AAPL", "2026-12-11"): ("190.02", "187.5", "1")}


def test_tiingo_refusals_are_told_apart(stand_in):
    stand_in.known("AAPL", 180)
    with pytest.raises(Refused) as unknown:
        _source().fetch_daily_prices("NFSCV", date(2026, 12, 7), date(2026, 12, 11))
    assert unknown.value.code == NOT_FOUND
    assert "NFSCV" not in str(unknown.value), "Tiingo's own words are not kept"

    stand_in.refuse_key = True
    with pytest.raises(Refused) as refused:
        _source().fetch_daily_prices("AAPL", date(2026, 12, 7), date(2026, 12, 11))
    assert refused.value.code == KEY_REFUSED

    stand_in.refuse_key, stand_in.limit_after = False, 0
    with pytest.raises(Refused) as limited:
        _source().fetch_daily_prices("AAPL", date(2026, 12, 7), date(2026, 12, 11))
    assert limited.value.code == OVER_LIMIT

    stand_in.offline = True
    with pytest.raises(CouldNotReach):
        _source().fetch_daily_prices("AAPL", date(2026, 12, 7), date(2026, 12, 11))
