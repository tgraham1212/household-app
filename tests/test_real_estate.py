"""Requirements 13.1 to 13.9 and 13.17: the properties, their values and RentCast."""

from datetime import date
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import enter
from household import demo
from household.api import create_app
from household.calculations import home_values
from household.connections.refresh import Refresher, refresh
from household.profiles import ProfileStore
from household.real_estate import reading
from household.sources import rentcast as rentcast_source
from household.sources.base import CouldNotReach, Refused
from plaid_double import bank, card_and_mortgage, connected, hold
from protection_tools import PASSWORD, TEST_COST, make_profile, sign_in
from rentcast_double import KEY
from zillow_double import ZIP_PATH

ADDRESS = "12 Example Lane, Springfield, IL 00000"
DAY = date(2026, 12, 14)
NOW = "2026-12-14T15:00:00Z"


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _address(street: str) -> str:
    return f"{street}, Springfield, IL 00000"


def _property(profile, name, street, value_source="rentcast", **more) -> int:
    values = {"name": name, "use": "primary", "street": street, "city": "Springfield",
              "state": "IL", "zip": "00000", "value_source": value_source, **more}  # fmt: skip
    with profile.change() as connection:
        return connection.execute(
            f"INSERT INTO properties ({', '.join(values)})"  # noqa: S608 - fixed names
            f" VALUES ({', '.join('?' for _ in values)})",
            tuple(values.values()),
        ).lastrowid


def _estimate(profile, property_id, on, street, value=40000000) -> None:
    with profile.change() as connection:
        connection.execute(
            "INSERT INTO home_estimates (property_id, on_date, address, value_minor, currency)"
            " VALUES (?, ?, ?, ?, 'USD')",
            (property_id, on, _address(street), value),
        )


def _estimates(profile, on) -> list[dict]:
    with profile.read() as connection:
        return [
            dict(row)
            for row in connection.execute(
                "SELECT * FROM home_estimates WHERE on_date = ? ORDER BY property_id", (on,)
            )
        ]


def _source():
    return rentcast_source.RentCastSource(KEY)


# -- requirement 13.5 -----------------------------------------------------------


def test_only_the_address_is_sent(store, home, double, rentcast, zillow):
    rentcast.estimate(ADDRESS, 431500, 395000, 468000)
    address = rentcast_source.address_text(" 12 Example Lane", "Springfield", "il", "00000")
    assert address == ADDRESS

    _source().fetch_value_estimate(address, {"beds": 3, "baths": "2.5", "square_feet": 1850})
    _source().fetch_value_estimate(address, {"beds": None, "baths": "", "square_feet": None})

    assert len(rentcast.requests) == 2
    for url, headers in rentcast.requests:
        parts = urlsplit(url)
        assert (parts.scheme, parts.hostname, parts.path) == (
            "https",
            "api.rentcast.io",
            "/v1/avm/value",
        )
        assert headers["x-api-key"] == KEY
        assert set(headers) <= {"x-api-key", "accept", "user-agent"}
    first, second = (parse_qs(urlsplit(url).query) for url, _ in rentcast.requests)
    assert first == {
        "address": [ADDRESS],
        "bedrooms": ["3"],
        "bathrooms": ["2.5"],
        "squareFootage": ["1850"],
        "suppressLogging": ["true"],
    }
    assert second == {"address": [ADDRESS], "suppressLogging": ["true"]}

    # The requests of a refresh.
    rentcast.requests.clear()
    connected(home, double, bank())
    with home.change() as connection:
        connection.execute(
            "INSERT INTO accounts (id, name, kind, currency)"
            " VALUES (90, 'Home Loan', 'loan', 'USD')"
        )
    _property(home, "Our House", "12 Example Lane", beds=3, baths="2.5", square_feet=1850,
              bought_in="2019-06", loan_account_id=90)  # fmt: skip
    rentcast.estimate(ADDRESS, 431500, 395000, 468000)

    refresh(home, store, DAY, NOW)

    ((url, headers),) = rentcast.requests
    assert url.startswith("https://api.rentcast.io/v1/avm/value?")
    assert headers["x-api-key"] == KEY and set(headers) <= {"x-api-key", "accept", "user-agent"}
    assert set(parse_qs(urlsplit(url).query)) == {
        "address", "bedrooms", "bathrooms", "squareFootage", "suppressLogging"
    }  # fmt: skip
    for private in ("Our House", "Home Loan", "2019", "Everyday"):
        assert private not in url


# -- requirement 13.17 ----------------------------------------------------------


def test_estimates_are_kept(store, home, double, rentcast, zillow):
    rentcast.estimate(ADDRESS, 431500, 395000, 468000)
    estimate = _source().fetch_value_estimate(ADDRESS, {})
    assert estimate == {
        "value_minor": 43150000,
        "low_minor": 39500000,
        "high_minor": 46800000,
        "currency": "USD",
    }

    # No estimate, whether RentCast answers 404 or 200 with no price.
    assert _source().fetch_value_estimate("1 Unknown Road, Springfield, IL 00000", {}) is None
    rentcast.empty_answer.add(ADDRESS)
    assert _source().fetch_value_estimate(ADDRESS, {}) is None

    # Kept by a refresh, with the address it was for.
    rentcast.empty_answer.clear()
    connected(home, double, bank())
    house = _property(home, "Our House", "12 Example Lane")

    result = refresh(home, store, DAY, NOW)

    assert result["stored"] is True and result["home_values"] == "1 home value was read."
    assert _estimates(home, "2026-12-14") == [
        {"property_id": house, "on_date": "2026-12-14", "address": ADDRESS,
         "value_minor": 43150000, "low_minor": 39500000, "high_minor": 46800000,
         "currency": "USD"}
    ]  # fmt: skip


# -- requirement 13.4 -----------------------------------------------------------


def test_rentcast_is_asked_monthly(store, home, double, rentcast, zillow):
    connected(home, double, bank())
    # An estimate 31 days old.
    house = _property(home, "Our House", "12 Example Lane")
    _estimate(home, house, "2026-11-13", "12 Example Lane")
    # An estimate 12 days old.
    cabin = _property(home, "Cabin", "40 Sample Road")
    _estimate(home, cabin, "2026-12-02", "40 Sample Road")
    # A changed address: the estimate from 2026-12-02 is for the old street.
    lake = _property(home, "Lake House", "7 Shore Drive")
    _estimate(home, lake, "2026-12-02", "7 Shore Road")
    # The owner's own value.
    _property(home, "Studio", "3 Example Court", "own", own_value_minor=20000000)
    for street in ("12 Example Lane", "40 Sample Road", "7 Shore Drive", "3 Example Court"):
        rentcast.estimate(_address(street), 300000, 280000, 320000)

    refresh(home, store, DAY, NOW)

    # The oldest estimate first; once each.
    assert rentcast.addresses_asked() == [_address("12 Example Lane"), _address("7 Shore Drive")]
    assert [row["property_id"] for row in _estimates(home, "2026-12-14")] == [house, lake]
    assert reading.month_count(store, DAY) == 2

    # A second refresh that day asks nothing.
    refresh(home, store, DAY, "2026-12-14T16:00:00Z")
    assert len(rentcast.requests) == 2


# -- requirement 13.6 -----------------------------------------------------------


def test_rentcast_requests_are_capped(store, home, double, rentcast, zillow, clock):
    connected(home, double, bank())
    streets = [f"{number} Example Lane" for number in range(1, 6)]
    for number, street in enumerate(streets, start=1):
        _property(home, f"Place {number}", street)
        rentcast.estimate(_address(street), 300000, 280000, 320000)
    # Another profile on this PC sent 6 this month; November's count is dropped.
    store.set_setting(reading.COUNT_SETTING, {"2026-11": 9, "2026-12": 6})
    day = date(2026, 12, 20)

    # After a restart, the count is read from this PC's settings.
    restarted = ProfileStore(cost=TEST_COST, clock=clock)
    result = refresh(home, restarted, day, "2026-12-20T15:00:00Z")

    assert rentcast.addresses_asked() == [_address(street) for street in streets[:4]]
    assert restarted.setting(reading.COUNT_SETTING) == {"2026-12": 10}
    assert result["home_values"] == (
        "4 home values were read. The app's limit of 10 RentCast requests this month is"
        " reached; Place 5 will be read in January."
    )

    # The tenth request of the month was sent: nothing more this month, from any profile.
    again = refresh(home, ProfileStore(cost=TEST_COST, clock=clock), day, "2026-12-20T16:00:00Z")
    assert len(rentcast.requests) == 4
    assert "Place 5 will be read in January" in again["home_values"]


def test_rentcast_refusals_are_told_apart(rentcast):
    rentcast.refuse_key = True
    with pytest.raises(Refused) as refused:
        _source().fetch_value_estimate(ADDRESS, {})
    assert refused.value.code == rentcast_source.KEY_REFUSED

    # A key whose API plan is not turned on is told apart from a refused key.
    rentcast.refuse_key, rentcast.plan_inactive = False, True
    with pytest.raises(Refused) as refused:
        _source().fetch_value_estimate(ADDRESS, {})
    assert refused.value.code == rentcast_source.PLAN_INACTIVE
    assert str(refused.value) == (
        "RentCast's API plan is not active. Turn it on in RentCast's API dashboard."
    )

    rentcast.plan_inactive, rentcast.slow_down = False, True
    with pytest.raises(Refused) as refused:
        _source().fetch_value_estimate(ADDRESS, {})
    assert refused.value.code == rentcast_source.OVER_LIMIT

    rentcast.slow_down, rentcast.offline = False, True
    with pytest.raises(CouldNotReach):
        _source().fetch_value_estimate(ADDRESS, {})


# -- requirement 13.9 -----------------------------------------------------------


def _held_index(profile) -> list[tuple]:
    with profile.read() as connection:
        return [
            tuple(row) for row in connection.execute("SELECT * FROM home_index ORDER BY 1, 2, 3")
        ]


def test_a_failure_leaves_the_rest_whole(store, home, double, credentials, rentcast, zillow):
    connected(home, double, bank(), card_and_mortgage())
    house = _property(home, "Our House", "12 Example Lane")
    cabin = _property(home, "Cabin", "40 Sample Road")
    _estimate(home, house, "2026-10-01", "12 Example Lane", 42000000)
    _estimate(home, cabin, "2026-10-02", "40 Sample Road", 23000000)
    with home.change() as connection:
        connection.execute("INSERT INTO home_index VALUES ('zip', '00000', '2026-10-31', '400000')")
    rentcast.estimate(_address("40 Sample Road"), 238000, 220000, 250000)

    def refreshed(day: date) -> dict:
        result = refresh(home, store, day, f"{day.isoformat()}T15:00:00Z")
        assert [one["ok"] for one in result["connections"]] == [True, True]
        return result

    # No key on this PC: both connections are read as usual.
    del credentials["rentcast-key"]
    result = refreshed(date(2026, 12, 14))
    assert result["home_values"] == (
        "Home values were not read: no RentCast key is held on this PC."
    )
    assert rentcast.requests == []

    # RentCast refuses the key, or asks the app to slow down: no more requests that refresh.
    credentials["rentcast-key"] = "a-key-rentcast-refuses"
    assert refreshed(date(2026, 12, 14))["home_values"] == "RentCast refused the key."
    credentials["rentcast-key"] = KEY
    rentcast.slow_down = True
    result = refreshed(date(2026, 12, 14))
    assert result["home_values"] == "RentCast asked the app to slow down."
    assert len(rentcast.requests) == 2, "one request each time, then it stops"
    rentcast.slow_down = False

    # The key's API plan is not turned on: the result says where to turn it on.
    rentcast.plan_inactive = True
    result = refreshed(date(2026, 12, 14))
    assert result["home_values"] == (
        "RentCast's API plan is not active. Turn it on in RentCast's API dashboard."
    )
    assert len(rentcast.requests) == 3, "one request, then it stops"
    rentcast.plan_inactive = False

    # An address RentCast does not know: its earlier estimates are kept, and it is named.
    result = refreshed(date(2026, 12, 14))
    assert result["home_values"] == "1 home value was read. RentCast has no estimate for Our House."
    assert [(row["property_id"], row["value_minor"]) for row in _estimates(home, "2026-10-01")] == [
        (house, 42000000)
    ]

    # Zillow cannot be reached, or its file is not where it was: the index held is unchanged.
    with home.change() as connection:
        connection.execute(
            "UPDATE properties SET value_source = 'own', own_value_minor = 42000000 WHERE id = ?",
            (house,),
        )
    held = _held_index(home)
    zillow.offline = True
    result = refreshed(date(2026, 12, 17))
    assert result["home_values"] == "Zillow could not be reached."
    zillow.offline, zillow.missing = False, True
    result = refreshed(date(2026, 12, 18))
    assert result["home_values"] == "Zillow's file was not found."
    assert _held_index(home) == held
    assert zillow.paths_asked() == [ZIP_PATH, ZIP_PATH]


# -- requirement 13.8 -----------------------------------------------------------


@pytest.fixture
def engine(store, double, tiingo):
    """The engine with the stand-ins, and the refresh run on the spot."""
    engine = create_app(
        store=store,
        refresher=Refresher(store, today=lambda: DAY, now=lambda: NOW, run=lambda work: work()),
        today=lambda: DAY,
    )
    yield engine
    engine.state.sign_in.lock()


def test_rentcast_and_zillow_are_contacted_only_on_request(engine, store, double, rentcast, zillow):
    rentcast.estimate(ADDRESS, 431500, 395000, 468000)
    make_profile(store, "home")
    hold(double, bank())
    client = enter(engine)
    assert sign_in(client, "home").status_code == 200
    assert client.post("/api/connections/take-over").status_code == 200

    # Starting, signing in, opening every view and saving a property send nothing.
    house = {"name": "Our House", "use": "primary", "street": "12 Example Lane",
             "city": "Springfield", "state": "IL", "zip": "00000",
             "value_source": "rentcast"}  # fmt: skip
    assert client.post("/api/properties", json=house).status_code == 201
    for path, methods in engine.openapi()["paths"].items():
        if "get" in methods and "{" not in path:
            client.get(path)
    assert (rentcast.requests, zillow.requests) == ([], [])

    # The owner asks for a refresh: now, and only now, they are asked.
    result = client.post("/api/connections/refresh").json()["refresh"]["result"]
    assert result["home_values"] == "1 home value was read."
    assert (len(rentcast.requests), len(zillow.requests)) == (1, 1)

    # Signing in again starts a refresh (requirement 10.30): the estimate is not due again
    # this month and the index was read today, so nothing more is asked; nor by views after.
    assert client.delete("/api/profiles/open").status_code == 200
    assert sign_in(client, "home").status_code == 200
    assert client.get("/api/connections").json()["refresh"]["state"] == "finished"
    assert client.get("/api/properties").status_code == 200
    assert (len(rentcast.requests), len(zillow.requests)) == (1, 1)

    # The demo profile holds no connection: its refresh sends nothing, and its estimates and
    # index stay as they are.
    rentcast.requests.clear()
    zillow.requests.clear()
    engine.state.sign_in.lock()
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        with profile.read() as connection:
            before = [
                connection.execute("SELECT * FROM home_estimates ORDER BY 1, 2").fetchall(),
                connection.execute("SELECT * FROM home_index ORDER BY 1, 2, 3").fetchall(),
            ]
        result = refresh(profile, store, DAY, NOW)
        assert result["message"] == "There are no connections to refresh."
        assert (rentcast.requests, zillow.requests) == ([], [])
        with profile.read() as connection:
            after = [
                connection.execute("SELECT * FROM home_estimates ORDER BY 1, 2").fetchall(),
                connection.execute("SELECT * FROM home_index ORDER BY 1, 2, 3").fetchall(),
            ]
        assert [[tuple(row) for row in rows] for rows in after] == [
            [tuple(row) for row in rows] for rows in before
        ]
    finally:
        profile.close()


# -- requirement 13.3 -----------------------------------------------------------


def test_property_value():
    estimates = [
        {"on_date": "2026-12-14", "value_minor": 43150000},
        {"on_date": "2026-11-13", "value_minor": 42500000},
    ]
    # Value from RentCast: the latest estimate.
    assert home_values.today_value("rentcast", None, estimates) == 43150000
    # No estimate yet: not known.
    assert home_values.today_value("rentcast", None, []) is None
    # The owner's own value, whatever RentCast said.
    assert home_values.today_value("own", 24500000, estimates) == 24500000
