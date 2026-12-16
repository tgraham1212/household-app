"""Requirements 13.10 to 13.15: Zillow's index, and a property's past values and growth."""

from datetime import date
from decimal import Decimal
from urllib.parse import urlsplit

import pytest
from household.calculations import home_values
from household.connections.refresh import refresh
from household.sources import zillow as zillow_source
from household.sources.base import CouldNotReach, Refused
from plaid_double import bank, connected
from protection_tools import PASSWORD
from zillow_double import METRO_PATH, ZIP_PATH, ZillowDouble, month_end

SPRINGFIELD = ("Springfield", "IL")
FULL_METRO = "Springfield-Example Valley, IL-MO"


def _source():
    return zillow_source.ZillowSource()


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _property(profile, name, zip_code, city="Springfield") -> None:
    with profile.change() as connection:
        connection.execute(
            "INSERT INTO properties (name, use, street, city, state, zip, value_source,"
            " own_value_minor) VALUES (?, 'primary', '12 Example Lane', ?, 'IL', ?, 'own',"
            " 40000000)",
            (name, city, zip_code),
        )


def _held(profile, area="zip", region="00000") -> dict[str, str]:
    with profile.read() as connection:
        rows = connection.execute(
            "SELECT month_end, value FROM home_index WHERE area = ? AND region = ?",
            (area, region),
        )
        return {row["month_end"]: row["value"] for row in rows}


def _refresh(profile, store, day: date) -> dict:
    return refresh(profile, store, day, f"{day.isoformat()}T15:00:00Z")


def _scene(zillow):
    """Three ZIP codes, two metro areas, all invented."""
    every = zillow.months("2000-03", "2026-11", start=100000, step=500)
    zillow.zip_row("00000", *SPRINGFIELD, FULL_METRO, every)
    zillow.zip_row(
        "00001", *SPRINGFIELD, FULL_METRO, zillow.months("2010-01", "2026-11", 150000, 400)
    )
    zillow.zip_row("00002", "Example Falls", "IL", "Example Falls, IL", every)
    zillow.metro_row("Springfield, IL", zillow.months("2000-01", "2026-11", 90000, 450))
    zillow.metro_row("Example Falls, IL", zillow.months("2000-01", "2026-11", 80000, 300))


# -- requirement 13.10 ----------------------------------------------------------


def test_zillow_learns_nothing(zillow):
    _scene(zillow)
    _source().fetch_zip_index({"00000"}, {SPRINGFIELD})
    _source().fetch_metro_index({FULL_METRO})

    assert zillow.paths_asked() == [ZIP_PATH, METRO_PATH]
    for url, headers in zillow.requests:
        parts = urlsplit(url)
        assert (parts.scheme, parts.hostname) == ("https", "files.zillowstatic.com")
        assert parts.query == "" and parts.fragment == ""
        assert set(headers) <= {"user-agent"}, "no key, and nothing naming the owner"


# -- requirement 13.12 ----------------------------------------------------------


def test_only_the_properties_zip_codes_are_kept(zillow):
    _scene(zillow)

    # A ZIP code with every month since March 2000: its values and no other ZIP code's.
    index = _source().fetch_zip_index({"00000"}, {SPRINGFIELD})
    assert set(index["zips"]) == {"00000"}
    values = index["zips"]["00000"]["values"]
    assert min(values) == "2000-03-31" and max(values) == "2026-11-30" and len(values) == 321
    assert index["zips"]["00000"]["metro"] == FULL_METRO

    # A ZIP code whose values start in January 2010: its metro area is named, and the metro
    # file's short name is matched to the full one.
    index = _source().fetch_zip_index({"00001"}, {SPRINGFIELD})
    assert min(index["zips"]["00001"]["values"]) == "2010-01-31"
    metros = _source().fetch_metro_index({index["zips"]["00001"]["metro"]})
    assert metros[FULL_METRO]["metro"] == "Springfield, IL"
    assert metros[FULL_METRO]["values"]["2000-01-31"] == "90000.0000"

    # A ZIP code not in the file: the metro of the file's other ZIP codes of the same city
    # and state stands in its place.
    index = _source().fetch_zip_index({"00009"}, {SPRINGFIELD})
    assert index["zips"] == {}
    assert index["place_metros"] == {SPRINGFIELD: FULL_METRO}


def test_metro_names_are_matched_by_city_and_first_state():
    matches = zillow_source.metro_matches
    assert matches("Houston-The Woodlands-Sugar Land, TX", "Houston, TX")
    assert matches("Winston-Salem, NC", "Winston-Salem, NC")
    assert matches("Springfield-Example Valley, IL-MO", "Springfield, IL")
    assert not matches("Springfield-Example Valley, IL-MO", "Springfield, MO")
    # A shorter name matches too; reading the file, the longest match wins.
    assert matches("Winston-Salem, NC", "Winston, NC")
    assert not matches("Houstonia, TX", "Houston, TX")


# -- requirement 13.13 ----------------------------------------------------------


def test_index_values_are_kept_exactly(store, home, double, zillow):
    zillow.zip_row(
        "00000", *SPRINGFIELD, FULL_METRO, {"2026-10-31": "411000.5", "2026-11-30": "412345.6789"}
    )
    zillow.zip_row("00002", "Example Falls", "IL", "Example Falls, IL", {"2026-11-30": "1"})
    index = _source().fetch_zip_index({"00000"}, set())
    assert index["zips"]["00000"]["values"] == {
        "2026-10-31": "411000.5",
        "2026-11-30": "412345.6789",
    }

    # Kept by a refresh as given, and a month read twice keeps one record, the later figure.
    connected(home, double, bank())
    _property(home, "Our House", "00000")
    _refresh(home, store, date(2026, 12, 17))
    assert _held(home) == {"2026-10-31": "411000.5", "2026-11-30": "412345.6789"}
    zillow.zip_rows[0]["values"] = {"2026-11-30": "412000", "2026-12-31": "413000.25"}
    _refresh(home, store, date(2027, 1, 17))
    assert _held(home) == {
        "2026-10-31": "411000.5",
        "2026-11-30": "412000",
        "2026-12-31": "413000.25",
    }
    assert _held(home, "zip", "00002") == {}, "only the property's ZIP code"


# -- requirement 13.11 ----------------------------------------------------------


def test_zillow_is_read_monthly(store, home, double, zillow):
    connected(home, double, bank())
    _property(home, "Our House", "00000")
    through_october = zillow.months("2000-01", "2026-10", start=100000, step=500)
    zillow.zip_row("00000", *SPRINGFIELD, FULL_METRO, through_october)
    with home.change() as connection:
        connection.executemany(
            "INSERT INTO home_index (area, region, month_end, value) VALUES ('zip', '00000', ?, ?)",
            list(through_october.items()),
        )

    # Before Zillow's update: the newest month held is October, on 2026-12-14.
    _refresh(home, store, date(2026, 12, 14))
    assert zillow.requests == []

    # After Zillow's update: read once.
    _refresh(home, store, date(2026, 12, 17))
    assert zillow.paths_asked() == [ZIP_PATH]

    # Zillow has not updated yet: the file still ends in October. Not again that day; again
    # the next day.
    _refresh(home, store, date(2026, 12, 17))
    assert zillow.paths_asked() == [ZIP_PATH]
    _refresh(home, store, date(2026, 12, 18))
    assert zillow.paths_asked() == [ZIP_PATH, ZIP_PATH]

    # A property in a new ZIP code, on 2026-12-05: read once. The ZIP code is not in the
    # file, so the metro area of its city stands in, from the metro file.
    zillow.metro_row("Springfield, IL", zillow.months("2000-01", "2026-10", 90000, 450))
    _property(home, "Cabin", "00009")
    _refresh(home, store, date(2026, 12, 5))
    assert zillow.paths_asked()[2:] == [ZIP_PATH, METRO_PATH]
    assert len(_held(home, "metro", FULL_METRO)) == 322
    with home.read() as connection:
        chosen = connection.execute("SELECT zip, metro FROM zip_metros").fetchall()
    assert [tuple(row) for row in chosen] == [("00009", FULL_METRO)]


def test_zillow_failures_are_told_apart(zillow):
    zillow.missing = True
    with pytest.raises(Refused) as refused:
        _source().fetch_zip_index({"00000"}, set())
    assert refused.value.code == zillow_source.NOT_FOUND

    zillow.missing, zillow.offline = False, True
    with pytest.raises(CouldNotReach):
        _source().fetch_metro_index({FULL_METRO})


# -- requirement 13.14 ----------------------------------------------------------


def _index(series: dict[str, str]) -> dict[str, Decimal]:
    return home_values.joined_index(series, {})


def test_past_values_follow_the_index():
    index = _index({"2025-11-30": "388000", "2026-03-31": "395000", "2026-11-30": "400000"})

    # A year back: 431,500.00 × 388,000 ÷ 400,000.
    assert home_values.past_value(43150000, index, "2025-11-30", None) == 41855500
    # A month after the newest index month uses the newest.
    assert home_values.past_value(43150000, index, "2026-12-31", None) == 43150000

    # Bought in March 2026: it counts at the month ends from 31 March 2026 on, and at none
    # before.
    assert home_values.past_value(43150000, index, "2026-02-28", "2026-03") is None
    assert home_values.past_value(43150000, index, "2026-03-31", "2026-03") == 42610625

    # No index: its value today at every past month end.
    assert home_values.past_value(43150000, {}, "2024-12-31", None) == 43150000

    # A ZIP series from January 2010 joined to its metro area's, scaled to meet at 2010.
    metro = ZillowDouble.months("2009-11", "2010-02", start=200000, step=1000)
    own = {month_end("2010-01"): "302000", month_end("2010-02"): "303000"}
    joined = home_values.joined_index(own, metro)
    scale = Decimal(302000) / Decimal(202000)
    assert joined[month_end("2009-12")] == Decimal(201000) * scale
    assert joined[month_end("2010-01")] == Decimal(302000), "the ZIP code's own values are kept"
    assert list(joined) == sorted(joined)
    assert home_values.joined_index({}, metro) == home_values.joined_index(metro, {})


# -- requirement 13.15 ----------------------------------------------------------


def _months(values: list[int]) -> dict[str, Decimal]:
    series = ZillowDouble.months("2010-01", "2099-12", start=0, step=0)
    return _index(dict(zip(list(series)[: len(values)], (str(v) for v in values), strict=True)))


def test_growth_stretches():
    # Three 120-month stretches, growing by 25%, 50% and 100%.
    values = [100] * 123
    values[120], values[121], values[122] = 125, 150, 200
    growth = home_values.growth(_months(values))
    assert (growth["slowest"], growth["typical"], growth["fastest"]) == (
        Decimal("2.3"),
        Decimal("4.1"),
        Decimal("7.2"),
    )

    # An even count: the typical growth is the mean of the two middle stretches.
    values = [100] * 124
    values[120], values[121], values[122], values[123] = 125, 150, 200, 110
    assert home_values.growth(_months(values))["typical"] == Decimal("3.2")

    # 100 months, or 120: too little history.
    assert home_values.growth(_months([100] * 100)) is None
    assert home_values.growth(_months([100] * 120)) is None
    assert home_values.growth(_months([100] * 121))["typical"] == Decimal("0.0")
