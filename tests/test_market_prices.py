"""Requirements 12.1 to 12.7: daily prices are read from Tiingo, and nothing else is sent."""

from datetime import date

import pytest
from household import net
from household.sources.base import CouldNotReach, Refused
from household.sources.tiingo import KEY_REFUSED, NOT_FOUND, OVER_LIMIT, TiingoSource
from tiingo_double import KEY, TiingoDouble


@pytest.fixture
def stand_in(monkeypatch):
    """Tiingo's stand-in alone, for tests of the source itself."""
    double = TiingoDouble()
    monkeypatch.setattr(net, "send", double.send)
    return double


def _source() -> TiingoSource:
    return TiingoSource(KEY)


# -- requirement 12.2 -----------------------------------------------------------


def test_only_symbols_and_dates_are_sent(stand_in):
    stand_in.known("AAPL", 180)
    stand_in.known("BRK-B", 410)
    _source().fetch_daily_prices("AAPL", date(2026, 12, 7), date(2026, 12, 11))
    _source().fetch_daily_prices("BRK.B", date(2026, 12, 7), date(2026, 12, 11))

    assert [url for url, _ in stand_in.requests] == [
        "https://api.tiingo.com/tiingo/daily/AAPL/prices?startDate=2026-12-07&endDate=2026-12-11",
        "https://api.tiingo.com/tiingo/daily/BRK-B/prices?startDate=2026-12-07&endDate=2026-12-11",
    ]
    for url, headers in stand_in.requests:
        assert KEY not in url, "the key travels in a header, never in the address"
        assert headers["authorization"] == f"Token {KEY}"
        assert set(headers) <= {"authorization", "content-type", "user-agent", "host"}


# -- requirement 12.7 -----------------------------------------------------------


def test_prices_are_kept_exactly(stand_in):
    stand_in.set("AAPL", "2026-12-11", 189.98, adj_close=187.4012, split=1.0)
    prices = _source().fetch_daily_prices("AAPL", date(2026, 12, 11), date(2026, 12, 13))

    # Saturday and Sunday have no price; Friday's is kept as the exact text given.
    assert prices == [
        {"on": "2026-12-11", "close": "189.98", "adj_close": "187.4012", "split_factor": "1"}
    ]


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
