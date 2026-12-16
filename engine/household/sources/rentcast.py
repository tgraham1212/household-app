"""RentCast as a home value source: today's estimate for one address (Calc 16).

Every request is an HTTP GET through net.get to api.rentcast.io, which is on the allow
list (engine/household/allowed_hosts.py). A request carries the property's address, its
beds, baths and square feet when the owner gave them, `suppressLogging=true` and the app's
key, in a header so the key never appears in an address; nothing about the owner's accounts
or loans is sent (requirement 13.5). See docs/assets.md.
"""

from __future__ import annotations

import json
from urllib.parse import urlencode

from household import net, secrets
from household.connections import convert
from household.connections.convert import ConvertError
from household.sources.base import CouldNotReach, HomeValueSource, Refused

URL = "https://api.rentcast.io/v1/avm/value"
KEY_NAME = "rentcast-key"
CURRENCY = "USD"

# The codes a refusal carries, for the refresh to tell apart (design Decision 1).
KEY_REFUSED = "KEY_REFUSED"
PLAN_INACTIVE = "PLAN_INACTIVE"
OVER_LIMIT = "OVER_LIMIT"
# RentCast's own code for a key whose API plan is not turned on.
_INACTIVE_PLAN = "billing/subscription-inactive"

# The owner's details, by the names RentCast gives them.
_DETAILS = {"beds": "bedrooms", "baths": "bathrooms", "square_feet": "squareFootage"}


def stored_key() -> str | None:
    """The key from Windows Credential Manager, or None when it is not there."""
    return secrets.get_secret(KEY_NAME) or None


def address_text(street: str, city: str, state: str, zip_code: str) -> str:
    """The address as RentCast reads it: "street, city, state ZIP"."""
    return f"{street.strip()}, {city.strip()}, {state.strip().upper()} {zip_code.strip()}"


def _error_code(body: bytes) -> str | None:
    """RentCast's code for a refusal, such as "auth/api-key-invalid", when it gives one."""
    try:
        answer = json.loads(body)
    except (ValueError, TypeError):
        return None
    code = answer.get("error") if isinstance(answer, dict) else None
    return code if isinstance(code, str) else None


def _refusal(status: int, body: bytes = b"") -> Refused:
    """What an answer that is not an estimate means. Only RentCast's code is read; its own
    text is never kept."""
    if status == 403 and _error_code(body) == _INACTIVE_PLAN:
        return Refused(
            "RentCast's API plan is not active. Turn it on in RentCast's API dashboard.",
            PLAN_INACTIVE,
        )
    if status in (401, 403):
        return Refused("RentCast refused the key.", KEY_REFUSED)
    if status == 429:
        return Refused("RentCast asked the app to slow down.", OVER_LIMIT)
    return Refused(f"Refused by RentCast ({status}).", f"HTTP_{status}")


class RentCastSource(HomeValueSource):
    """RentCast, read with the app's key. It can only fetch."""

    def __init__(self, key: str) -> None:
        self._key = key

    def fetch_value_estimate(self, address: str, details: dict) -> dict | None:
        query = {"address": address}
        for ours, theirs in _DETAILS.items():
            if details.get(ours) not in (None, ""):
                query[theirs] = str(details[ours])
        query["suppressLogging"] = "true"
        headers = {"X-Api-Key": self._key, "Accept": "application/json"}
        try:
            raw = net.get(f"{URL}?{urlencode(query)}", headers)
        except net.Unreachable as error:
            raise CouldNotReach("RentCast could not be reached.") from error
        except net.HttpError as error:
            if error.status == 404:
                return None
            raise _refusal(error.status, error.body) from None
        try:
            answer = json.loads(raw)
        except ValueError:
            raise Refused("RentCast's answer could not be read.", "UNREADABLE_ANSWER") from None
        if not isinstance(answer, dict) or answer.get("price") is None:
            return None
        try:
            value = convert.minor(answer.get("price"), CURRENCY)
            low = convert.minor(answer.get("priceRangeLow"), CURRENCY)
            high = convert.minor(answer.get("priceRangeHigh"), CURRENCY)
        except ConvertError:
            raise Refused("RentCast's answer could not be read.", "UNREADABLE_ANSWER") from None
        return {"value_minor": value, "low_minor": low, "high_minor": high, "currency": CURRENCY}
