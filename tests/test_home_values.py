"""Requirements 13.10 to 13.15: Zillow's index, and a property's past values and growth."""

from urllib.parse import urlsplit

import pytest
from household.sources import zillow as zillow_source
from household.sources.base import CouldNotReach, Refused
from zillow_double import METRO_PATH, ZIP_PATH

SPRINGFIELD = ("Springfield", "IL")
FULL_METRO = "Springfield-Example Valley, IL-MO"


def _source():
    return zillow_source.ZillowSource()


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


def test_index_values_are_kept_exactly(zillow):
    zillow.zip_row(
        "00000", *SPRINGFIELD, FULL_METRO, {"2026-10-31": "411000.5", "2026-11-30": "412345.6789"}
    )
    zillow.zip_row("00002", "Example Falls", "IL", "Example Falls, IL", {"2026-11-30": "1"})
    index = _source().fetch_zip_index({"00000"}, set())
    assert index["zips"]["00000"]["values"] == {
        "2026-10-31": "411000.5",
        "2026-11-30": "412345.6789",
    }


def test_zillow_failures_are_told_apart(zillow):
    zillow.missing = True
    with pytest.raises(Refused) as refused:
        _source().fetch_zip_index({"00000"}, set())
    assert refused.value.code == zillow_source.NOT_FOUND

    zillow.missing, zillow.offline = False, True
    with pytest.raises(CouldNotReach):
        _source().fetch_metro_index({FULL_METRO})
