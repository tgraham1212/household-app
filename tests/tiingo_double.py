"""A stand-in for Tiingo. No test reaches the real service.

It answers GET requests for daily prices, in the shape Tiingo's documents give,
with invented prices on weekdays, and can play the awkward cases: a symbol it
does not know, a refused key, the free tier's limit, and no internet at all.

    tiingo = TiingoDouble()
    tiingo.known("AAPL", 180)          # weekday prices near 180
    tiingo.set("AAPL", "2026-12-11", 189.98)

Every request is recorded in `tiingo.requests` as (url, headers).
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from urllib.parse import parse_qs, unquote, urlsplit

from household import net

KEY = "test-tiingo-key-not-a-real-one"
HOST = "api.tiingo.com"
PATH_START = "/tiingo/daily/"


class TiingoDouble:
    def __init__(self) -> None:
        self.bases: dict[str, float] = {}
        self.fixed: dict[tuple[str, str], tuple[float, float, float]] = {}
        self.requests: list[tuple[str, dict]] = []
        self.offline = False
        self.refuse_key = False
        self.limit_after: int | None = None  # answer 429 once this many have been answered
        self.ends: dict[str, str] = {}  # by symbol, the last day Tiingo has a price for

    # -- setting the scene ------------------------------------------------------

    def known(self, symbol: str, base: float) -> None:
        self.bases[symbol] = base

    def set(self, symbol: str, on: str, close: float, adj_close=None, split=1.0) -> None:
        self.bases.setdefault(symbol, close)
        self.fixed[(symbol, on)] = (close, close if adj_close is None else adj_close, split)

    def symbols_asked(self) -> list[str]:
        return [
            unquote(urlsplit(url).path[len(PATH_START) :].split("/")[0]) for url, _ in self.requests
        ]

    def ranges_asked(self) -> dict[str, tuple[str, str]]:
        ranges = {}
        for url, _ in self.requests:
            parts = urlsplit(url)
            query = parse_qs(parts.query)
            symbol = unquote(parts.path[len(PATH_START) :].split("/")[0])
            ranges[symbol] = (query["startDate"][0], query["endDate"][0])
        return ranges

    # -- answering --------------------------------------------------------------

    def price(self, symbol: str, on: date) -> tuple[float, float, float]:
        if (symbol, on.isoformat()) in self.fixed:
            return self.fixed[(symbol, on.isoformat())]
        close = round(self.bases[symbol] * (1 + (on.toordinal() % 11) / 200), 2)
        return close, close, 1.0

    def send(self, request, timeout: float) -> bytes:
        """Takes the place of household.net.send for requests to Tiingo."""
        parts = urlsplit(request.full_url)
        assert parts.scheme == "https" and parts.hostname == HOST, request.full_url
        assert request.get_method() == "GET" and request.data is None
        headers = {name.lower(): value for name, value in request.header_items()}
        self.requests.append((request.full_url, headers))
        if self.offline:
            raise net.Unreachable("no connection to the internet")
        if self.refuse_key or headers.get("authorization") != f"Token {KEY}":
            raise net.HttpError(401, json.dumps({"detail": "Invalid token."}).encode())
        if self.limit_after is not None and len(self.requests) > self.limit_after:
            raise net.HttpError(429, b"You have run over your hourly request allocation.")
        assert parts.path.startswith(PATH_START) and parts.path.endswith("/prices"), parts.path
        symbol = unquote(parts.path[len(PATH_START) : -len("/prices")])
        query = parse_qs(parts.query)
        assert set(query) == {"startDate", "endDate"}, "only a range of dates is sent"
        if symbol not in self.bases:
            body = {"detail": f"Error: Ticker '{symbol}' not found"}
            raise net.HttpError(404, json.dumps(body).encode())
        on = date.fromisoformat(query["startDate"][0])
        last = date.fromisoformat(query["endDate"][0])
        answer = []
        while on <= last:
            if on.weekday() < 5 and on.isoformat() <= self.ends.get(symbol, "9999"):
                close, adjusted, split = self.price(symbol, on)
                answer.append(
                    {
                        "date": f"{on.isoformat()}T00:00:00.000Z",
                        "close": close,
                        "high": close,
                        "low": close,
                        "open": close,
                        "volume": 1000,
                        "adjClose": adjusted,
                        "adjHigh": adjusted,
                        "adjLow": adjusted,
                        "adjOpen": adjusted,
                        "adjVolume": 1000,
                        "divCash": 0.0,
                        "splitFactor": split,
                    }
                )
            on += timedelta(days=1)
        return json.dumps(answer).encode()
