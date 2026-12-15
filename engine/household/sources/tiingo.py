"""Tiingo as a price source: end-of-day prices for one symbol at a time (Calc 10).

Every request is an HTTP GET through net.get to api.tiingo.com, which is on the
allow list (engine/household/allowed_hosts.py). A request carries a symbol, a
start date, an end date and the app's key, in a header so that the key never
appears in an address; nothing about the owner's accounts is sent
(requirement 12.2). See docs/investments.md.
"""

from __future__ import annotations

import json
from datetime import date
from urllib.parse import quote, urlencode

from household import net, secrets
from household.connections import convert
from household.connections.convert import ConvertError
from household.sources.base import CouldNotReach, PriceSource, Refused

BASE = "https://api.tiingo.com/tiingo/daily"
KEY_NAME = "tiingo-key"
# The S&P 500 index fund the owner's returns are set against (requirement 12.15).
BENCHMARK = "SPY"

# The codes a refusal carries, for the refresh to tell apart (design Decision 1).
NOT_FOUND = "NOT_FOUND"
KEY_REFUSED = "KEY_REFUSED"
OVER_LIMIT = "OVER_LIMIT"


def stored_key() -> str | None:
    """The key from Windows Credential Manager, or None when it is not there."""
    return secrets.get_secret(KEY_NAME) or None


def tiingo_symbol(symbol: str) -> str:
    """Tiingo's way of writing a symbol: a class of share takes a dash (XMPL.B becomes XMPL-B)."""
    return symbol.strip().upper().replace(".", "-").replace("/", "-")


def _refusal(status: int, body: bytes) -> Refused:
    """What an answer that is not prices means. Tiingo's own text is never kept."""
    try:
        detail = json.loads(body).get("detail", "")
    except (ValueError, AttributeError):
        detail = ""
    detail = detail.lower() if isinstance(detail, str) else ""
    if status == 404 or "not found" in detail:
        return Refused("Tiingo does not know this symbol.", NOT_FOUND)
    if status in (401, 403) or "token" in detail:
        return Refused("Tiingo refused the key.", KEY_REFUSED)
    if status == 429 or "allocation" in detail or "limit" in detail:
        return Refused("Tiingo's free limit is used up for now.", OVER_LIMIT)
    return Refused(f"Tiingo refused the request (HTTP {status}).", f"HTTP_{status}")


def _record(item: object) -> dict:
    if not isinstance(item, dict):
        raise ConvertError("not a record")
    on = convert.day(item.get("date"))
    close = convert.decimal_text(item.get("close"))
    if on is None or close is None:
        raise ConvertError("a price has no date or no close")
    adjusted = convert.decimal_text(item.get("adjClose"))
    split = convert.decimal_text(item.get("splitFactor"))
    return {
        "on": on,
        "close": close,
        "adj_close": adjusted if adjusted is not None else close,
        "split_factor": split if split is not None else "1",
    }


class TiingoSource(PriceSource):
    """Tiingo, read with the app's key. It can only fetch."""

    def __init__(self, key: str) -> None:
        self._key = key
        # Records whose shape could not be read. They are skipped, never guessed at.
        self.skipped = 0

    def fetch_daily_prices(self, symbol: str, start: date, end: date) -> list[dict]:
        query = urlencode({"startDate": start.isoformat(), "endDate": end.isoformat()})
        url = f"{BASE}/{quote(tiingo_symbol(symbol), safe='-')}/prices?{query}"
        headers = {"Authorization": f"Token {self._key}", "Content-Type": "application/json"}
        try:
            raw = net.get(url, headers)
        except net.Unreachable as error:
            raise CouldNotReach("Tiingo could not be reached.") from error
        except net.HttpError as error:
            raise _refusal(error.status, error.body) from None
        try:
            answer = json.loads(raw)
        except ValueError:
            raise Refused("Tiingo's answer could not be read.", "UNREADABLE_ANSWER") from None
        if isinstance(answer, dict):
            raise _refusal(200, raw)
        if not isinstance(answer, list):
            raise Refused("Tiingo's answer could not be read.", "UNREADABLE_ANSWER")
        prices: dict[str, dict] = {}
        for item in answer:
            try:
                record = _record(item)
            except ConvertError:
                self.skipped += 1
                continue
            prices[record["on"]] = record
        return [prices[on] for on in sorted(prices)]
