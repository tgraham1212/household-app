"""Requirements 13.1 to 13.9 and 13.17: the properties, their values and RentCast."""

from urllib.parse import parse_qs, urlsplit

import pytest
from household.calculations import home_values
from household.sources import rentcast as rentcast_source
from household.sources.base import CouldNotReach, Refused
from rentcast_double import KEY

ADDRESS = "12 Example Lane, Springfield, IL 00000"


def _source():
    return rentcast_source.RentCastSource(KEY)


# -- requirement 13.5 -----------------------------------------------------------


def test_only_the_address_is_sent(rentcast):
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


# -- requirement 13.17 ----------------------------------------------------------


def test_estimates_are_kept(rentcast):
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


def test_rentcast_refusals_are_told_apart(rentcast):
    rentcast.refuse_key = True
    with pytest.raises(Refused) as refused:
        _source().fetch_value_estimate(ADDRESS, {})
    assert refused.value.code == rentcast_source.KEY_REFUSED

    rentcast.refuse_key, rentcast.slow_down = False, True
    with pytest.raises(Refused) as refused:
        _source().fetch_value_estimate(ADDRESS, {})
    assert refused.value.code == rentcast_source.OVER_LIMIT

    rentcast.slow_down, rentcast.offline = False, True
    with pytest.raises(CouldNotReach):
        _source().fetch_value_estimate(ADDRESS, {})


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
