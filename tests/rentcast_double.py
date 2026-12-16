"""A stand-in for RentCast. No test reaches the real service.

It answers GET requests for a home's value estimate, in the shape RentCast's documents give,
with invented figures, and can play the awkward cases: an address it has no estimate for, a
refused key, a key whose API plan is not turned on, too many requests, and no internet at
all.

    rentcast = RentCastDouble()
    rentcast.estimate("12 Example Lane, Springfield, IL 00000", 431500, 395000, 468000)

Every request is recorded in `rentcast.requests` as (url, headers).
"""

from __future__ import annotations

import json
from urllib.parse import parse_qs, urlsplit

from household import net

KEY = "test-rentcast-key-not-a-real-one"
HOST = "api.rentcast.io"
PATH = "/v1/avm/value"


class RentCastDouble:
    def __init__(self) -> None:
        self.estimates: dict[str, tuple[float, float, float]] = {}
        self.requests: list[tuple[str, dict]] = []
        self.offline = False
        self.refuse_key = False
        self.plan_inactive = False  # a key whose API plan is not turned on
        self.slow_down = False
        self.empty_answer: set[str] = set()  # addresses answered 200 with no price

    def estimate(self, address: str, price: float, low: float, high: float) -> None:
        self.estimates[address] = (price, low, high)

    def queries(self) -> list[dict[str, list[str]]]:
        return [parse_qs(urlsplit(url).query) for url, _ in self.requests]

    def addresses_asked(self) -> list[str]:
        return [query["address"][0] for query in self.queries()]

    def send(self, request, timeout: float) -> bytes:
        """Takes the place of household.net.send for requests to RentCast."""
        parts = urlsplit(request.full_url)
        assert parts.scheme == "https" and parts.hostname == HOST, request.full_url
        assert request.get_method() == "GET" and request.data is None
        headers = {name.lower(): value for name, value in request.header_items()}
        self.requests.append((request.full_url, headers))
        if self.offline:
            raise net.Unreachable("no connection to the internet")
        if self.refuse_key or headers.get("x-api-key") != KEY:
            raise net.HttpError(401, b'{"message": "Invalid API key"}')
        if self.plan_inactive:
            raise net.HttpError(
                403,
                b'{"status": 403, "error": "billing/subscription-inactive",'
                b' "message": "The provided API key is not associated with an active API'
                b' subscription."}',
            )
        if self.slow_down:
            raise net.HttpError(429, b'{"message": "Too many requests"}')
        if parts.path != PATH:
            raise net.HttpError(404, b'{"message": "Not found"}')
        address = parse_qs(parts.query)["address"][0]
        if address in self.empty_answer:
            return json.dumps({"price": None}).encode()
        if address not in self.estimates:
            raise net.HttpError(404, b'{"message": "No estimate for this address"}')
        price, low, high = self.estimates[address]
        answer = {
            "price": price,
            "priceRangeLow": low,
            "priceRangeHigh": high,
            "subjectProperty": {"formattedAddress": address},
            "comparables": [],
        }
        return json.dumps(answer).encode()
