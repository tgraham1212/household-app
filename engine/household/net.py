"""The one module allowed to contact an outside service.

It can read with HTTP GET from hosts on the allow list, and it can send an
HTTP POST to the exact addresses on the written list in allowed_hosts.py and
nowhere else (requirements 1.2 and 2.6). No other engine module may import a
networking library; tests/test_read_only.py enforces these rules.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Iterator
from urllib.parse import urlsplit

from household.allowed_hosts import ALLOWED_HOSTS, ALLOWED_POSTS


class NetError(Exception):
    """A request was refused before it left the PC."""


class Unreachable(Exception):
    """The outside service could not be reached (no internet, or no answer in time)."""


class HttpError(Exception):
    """The outside service answered with an error. `body` is its answer."""

    def __init__(self, status: int, body: bytes) -> None:
        super().__init__(f"The service answered with HTTP status {status}.")
        self.status = status
        self.body = body


def check_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise NetError(f"Only https addresses are allowed, got {url!r}.")
    if parts.hostname not in ALLOWED_HOSTS:
        raise NetError(
            f"{parts.hostname!r} is not on the allow list in "
            "engine/household/allowed_hosts.py."
        )


def check_post(url: str) -> None:
    """Refuse a POST unless the exact address is on the written list."""
    check_url(url)
    if url not in ALLOWED_POSTS:
        raise NetError(
            f"{url!r} is not on the written list of addresses in "
            "engine/household/allowed_hosts.py."
        )


def _send_for_real(request: urllib.request.Request, timeout: float) -> bytes:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            return response.read()
    except urllib.error.HTTPError as error:
        raise HttpError(error.code, error.read()) from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise Unreachable(str(getattr(error, "reason", error))) from None


# Every request leaves through this one function. Tests put a stand-in here,
# so no test can reach an outside service (tests/conftest.py).
send = _send_for_real


def get(url: str, headers: dict[str, str] | None = None, timeout: float = 30.0) -> bytes:
    """Read from an allowed host."""
    check_url(url)
    request = urllib.request.Request(url, headers=headers or {}, method="GET")  # noqa: S310
    return send(request, timeout)


def _open_stream_for_real(request: urllib.request.Request, timeout: float) -> Iterator[bytes]:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            yield from response
    except urllib.error.HTTPError as error:
        raise HttpError(error.code, error.read()) from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise Unreachable(str(getattr(error, "reason", error))) from None


# A long answer, such as a file of many megabytes, is read a line at a time through this
# second hook, so it is never held whole. Tests refuse it as they refuse `send`.
open_stream = _open_stream_for_real


def get_lines(
    url: str, headers: dict[str, str] | None = None, timeout: float = 60.0
) -> Iterator[str]:
    """Read from an allowed host a line at a time, each line decoded and without its end."""
    check_url(url)
    request = urllib.request.Request(url, headers=headers or {}, method="GET")  # noqa: S310

    def lines() -> Iterator[str]:
        for raw in open_stream(request, timeout):
            yield raw.decode("utf-8-sig").rstrip("\r\n")

    return lines()


def post_listed(
    url: str, body: dict, headers: dict[str, str] | None = None, timeout: float = 30.0
) -> bytes:
    """Send a POST to an address on the written list. Any other address is refused."""
    check_post(url)
    request = urllib.request.Request(  # noqa: S310
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={**(headers or {}), "Content-Type": "application/json"},
        method="POST",
    )
    return send(request, timeout)
