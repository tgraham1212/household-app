"""Requirements 12.1 to 12.7 and 12.43: Tiingo fills the days no one priced, and nothing
else is sent."""

from datetime import date, datetime, timedelta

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
    login = Login(
        "Example Many Funds",
        accounts=[account("m1-brk-0009", "Many Funds", "investment", "brokerage", 1000.0)],
        products=["investments"],
    )
    _more(login, 0, count)
    return login


def _more(login: Login, first: int, count: int) -> list[str]:
    """Add `count` invented funds to the account of `_many`; returns their symbols."""
    funds = [f"ZZ{number:02d}" for number in range(first, first + count)]
    login.securities += [_security(f"m1-{fund}", fund, f"Fund {fund}", "etf") for fund in funds]
    login.holdings += [_holding("m1-brk-0009", f"m1-{fund}", 1, 10.0) for fund in funds]
    return funds


def _priced_on(login: Login, day: str) -> None:
    """The broker prices every holding as of `day`."""
    for holding in login.holdings:
        holding["institution_price_as_of"] = day


def _asked_on(home, store, tiingo, day: date) -> list[str]:
    """The symbols a refresh on `day` asks Tiingo for, in order."""
    tiingo.requests.clear()
    refresh(home, store, day, f"{day.isoformat()}T15:00:00Z")
    return tiingo.symbols_asked()


def _local(utc: str) -> str:
    """A UTC time as the refresh's result shows it: hours and minutes on this PC."""
    return market.clock(datetime.fromisoformat(utc))


# -- requirement 12.1 -----------------------------------------------------------


def test_prices_are_read_for_held_symbols(store, home, double, tiingo):
    login = broker()
    ira = login.accounts[0]["account_id"]
    # A fund sold in full in 2025, a cash fund, a bond and a holding without a symbol.
    login.securities += [
        _security("k1-sec-old", "EXOLD", "Example Fund Sold In Full", "mutual fund"),
        _security("k1-sec-mmf", "EXMMF", "Example Money Market", "mutual fund", cash_like=True),
        _security("k1-sec-tb", "EXTBD", "Example Treasury Bond", "fixed income"),
        _security("k1-sec-cd", None, "Example Certificate of Deposit", "fixed income"),
    ]
    login.holdings += [
        _holding(ira, "k1-sec-mmf", 100, 1),
        _holding(ira, "k1-sec-tb", 2, 990),
        _holding(ira, "k1-sec-cd", 1, 1000),
    ]
    login.activity.append(_sale("k1-i9", ira, "k1-sec-old", "2025-06-02", 10, 50.0))
    connected(home, double, login)
    _known(tiingo, "EXBND", "EXIDX", "EXOLD", "EXTBD", "SPY")

    result = refresh(home, store, DAY, NOW)

    # Every symbol held at any time, and the S&P 500 fund, two years back; no cash, no bond,
    # no blank.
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


def test_only_symbols_and_dates_are_sent(store, home, double, tiingo):
    # The source alone: the exact address, with a dot in a symbol written as a dash.
    tiingo.known("AAPL", 180)
    tiingo.known("XMPL-B", 410)
    _source().fetch_daily_prices("AAPL", date(2026, 12, 7), date(2026, 12, 11))
    _source().fetch_daily_prices("XMPL.B", date(2026, 12, 7), date(2026, 12, 11))
    assert [url for url, _ in tiingo.requests] == [
        "https://api.tiingo.com/tiingo/daily/AAPL/prices?startDate=2026-12-07&endDate=2026-12-11",
        "https://api.tiingo.com/tiingo/daily/XMPL-B/prices?startDate=2026-12-07&endDate=2026-12-11",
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

    # Signing in again starts a refresh (requirement 10.30): Tiingo is asked only during it,
    # and only for days not yet priced, so nothing more today; views opened after send nothing.
    assert client.delete("/api/profiles/open").status_code == 200
    assert sign_in(client, "home").status_code == 200
    assert client.get("/api/connections").json()["refresh"]["state"] == "finished"
    assert client.get("/api/holdings").status_code == 200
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


def test_only_missing_days_are_asked(store, home, double, tiingo):
    login = broker()
    ira = login.accounts[0]["account_id"]
    login.securities.append(
        _security("k1-sec-old", "EXOLD", "Example Fund Sold In Full", "mutual fund")
    )
    login.activity.append(_sale("k1-i9", ira, "k1-sec-old", "2025-06-02", 10, 50.0))
    connected(home, double, login)
    _known(tiingo, "EXBND", "EXIDX", "EXOLD", "SPY")
    refresh(home, store, DAY, NOW)  # 2 years of each, to Friday 2027-01-08

    # Covered by the broker: a refresh on each trading day, each pricing the holdings that
    # day, asks for SPY alone, and so does Saturday's. The fund sold in 2025, priced to its
    # last day, is not asked for.
    for number in range(6):  # Monday 2027-01-11 to Saturday 2027-01-16
        day = NEXT_DAY + timedelta(days=number)
        _priced_on(login, min(day, date(2027, 1, 15)).isoformat())
        assert _asked_on(home, store, tiingo, day) == ["SPY"], day

    # A gap: no refresh from 2027-01-17 to 2027-01-26, and the broker's prices still date
    # from Friday 2027-01-15. Each fund held is asked for once, for the days missing.
    tiingo.requests.clear()
    refresh(home, store, date(2027, 1, 27), "2027-01-27T15:00:00Z")
    assert tiingo.symbols_asked() == ["SPY", "EXBND", "EXIDX"]
    assert tiingo.ranges_asked() == {
        "SPY": ("2027-01-16", "2027-01-27"),
        "EXBND": ("2027-01-18", "2027-01-27"),
        "EXIDX": ("2027-01-18", "2027-01-27"),
    }
    assert ("EXIDX", "2027-01-27") in _prices(home)


# -- requirement 12.43 ----------------------------------------------------------


def test_symbols_are_not_asked_again_soon(store, home, double, tiingo):
    login = broker()
    ira = login.accounts[0]["account_id"]
    login.securities.append(_security("k1-sec-scv", "NFSCV", "Example Small Value", "etf"))
    login.holdings.append(_holding(ira, "k1-sec-scv", 10, 30.0))
    login.securities.append(_security("k1-sec-stp", "EXSTP", "Example Renamed Fund", "etf"))
    login.holdings.append(_holding(ira, "k1-sec-stp", 5, 20.0))
    connected(home, double, login)
    _known(tiingo, "EXBND", "EXIDX", "EXSTP", "SPY")
    tiingo.ends["EXSTP"] = "2026-06-30"  # Tiingo stopped pricing it

    # A second refresh on the same day asks Tiingo for nothing.
    first = refresh(home, store, DAY, NOW)
    assert first["prices"] == "Market prices: 4 symbols read, 1 not known to Tiingo (NFSCV)."
    tiingo.requests.clear()
    again = refresh(home, store, DAY, "2027-01-10T19:30:00Z")
    assert tiingo.requests == []
    assert again["prices"] == "Market prices: 0 symbols read."

    # A symbol Tiingo did not know on 2027-01-10, and one whose missing days Tiingo had no
    # prices for, wait until 2027-01-17. A close not yet published when asked for on
    # 2027-01-11, and still not when asked for on 2027-01-12 (as just after midnight), is
    # asked for again on 2027-01-13.
    tiingo.ends["EXIDX"] = "2027-01-08"
    for number in range(1, 7):
        day = DAY + timedelta(days=number)
        asked = _asked_on(home, store, tiingo, day)
        assert "NFSCV" not in asked and "EXSTP" not in asked, day
        if number == 1:
            assert tiingo.ranges_asked()["EXIDX"] == ("2027-01-11", "2027-01-11")
        if number == 2:
            assert tiingo.ranges_asked()["EXIDX"] == ("2027-01-11", "2027-01-12")
            del tiingo.ends["EXIDX"]
        if number == 3:
            assert tiingo.ranges_asked()["EXIDX"] == ("2027-01-11", "2027-01-13")
    assert {"NFSCV", "EXSTP"} <= set(_asked_on(home, store, tiingo, date(2027, 1, 17)))


# -- requirement 12.5 -----------------------------------------------------------


def test_requests_are_capped(store, home, double, tiingo):
    login = _many(59)  # 59 funds and SPY: 60 symbols
    connected(home, double, login)
    _known(tiingo, *(security["ticker_symbol"] for security in login.securities), "SPY")
    budget = market.Budget()  # the running app's count, across refreshes

    # 60 symbols at 14:00: 45 are read, and the rest wait for a refresh after 15:00.
    first = refresh(home, store, DAY, "2027-01-10T14:00:00Z", budget=budget)
    assert len(tiingo.requests) == market.MOST_REQUESTS == 45
    after = _local("2027-01-10T15:00:00Z")
    assert first["prices"] == (
        f"Market prices: 45 symbols read, 15 left for a refresh after {after}."
    )

    asked = set(tiingo.symbols_asked())
    tiingo.requests.clear()
    early = refresh(home, store, DAY, "2027-01-10T14:30:00Z", budget=budget)
    assert tiingo.requests == []
    assert early["prices"] == f"Market prices: 0 symbols read, 15 left for a refresh after {after}."
    later = refresh(home, store, DAY, "2027-01-10T15:05:00Z", budget=budget)
    assert len(tiingo.requests) == 15
    assert asked.isdisjoint(tiingo.symbols_asked())
    assert later["prices"] == "Market prices: 15 symbols read."
    assert len(_outcomes(home)) == 60

    # Two refreshes 10 minutes apart: a refresh at 14:00 sent 40 requests, and one at 14:10
    # has 12 new funds to ask for. It sends 5.
    budget = market.Budget()
    for _ in range(40):
        budget.spend(datetime.fromisoformat("2027-01-10T14:00:00Z"))
    _known(tiingo, *_more(login, 59, 12))
    tiingo.requests.clear()
    second = refresh(home, store, DAY, "2027-01-10T14:10:00Z", budget=budget)
    assert len(tiingo.requests) == 5
    assert second["prices"] == f"Market prices: 5 symbols read, 7 left for a refresh after {after}."

    # Tiingo's limit is reached anyway, after a restart emptied the count: the refresh stops,
    # and the next one within the hour sends nothing.
    budget = market.Budget()
    tiingo.requests.clear()
    tiingo.limit_after = 1
    stopped = refresh(home, store, NEXT_DAY, "2027-01-11T14:20:00Z", budget=budget)
    assert len(tiingo.requests) == 2
    reopens = _local("2027-01-11T15:20:00Z")
    # One of the 7 funds never read is read and the next is refused: 6 of them and SPY are
    # left. No fund read before misses a day yet, as Monday's close is not out.
    assert stopped["prices"] == (
        f"Market prices: 1 symbol read, 7 left for a refresh after {reopens}."
        " Tiingo's free limit was reached."
    )
    tiingo.requests.clear()
    refresh(home, store, NEXT_DAY, "2027-01-11T14:50:00Z", budget=budget)
    assert tiingo.requests == []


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
    reopens = _local("2027-01-11T18:00:00Z")
    assert result["prices"] == (
        f"Market prices: 1 symbol read, 2 left for a refresh after {reopens}."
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
