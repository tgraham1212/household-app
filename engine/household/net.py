"""The one module allowed to contact an outside service.

It can only read (HTTP GET), and only from hosts on the allow list
(requirements 1.2 and 2.6). No other engine module may import a networking
library; tests/test_read_only.py enforces both rules.
"""

from __future__ import annotations

import urllib.request
from urllib.parse import urlsplit

from household.allowed_hosts import ALLOWED_HOSTS


class NetError(Exception):
    """A request was refused before it left the PC."""


def check_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise NetError(f"Only https addresses are allowed, got {url!r}.")
    if parts.hostname not in ALLOWED_HOSTS:
        raise NetError(
            f"{parts.hostname!r} is not on the allow list in "
            "engine/household/allowed_hosts.py."
        )


def get(url: str, headers: dict[str, str] | None = None, timeout: float = 30.0) -> bytes:
    """Read from an allowed host. This is the only kind of request the app can send."""
    check_url(url)
    request = urllib.request.Request(url, headers=headers or {}, method="GET")  # noqa: S310
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return response.read()
