"""The session key: an engine answers only the window or browser tab it was started for.

Each start of the engine has a start-up key. Whoever starts the engine hands
that key to its window, which presents it once at /enter and receives a
session key in return, kept as a cookie that page scripts cannot read. Every
other request must carry the session key (requirements 5.8 and 5.9).

Every answer also carries a content security policy (requirement 5.10), and
answers that hold data are marked as not to be stored (requirement 2.8).
See docs/local-api.md.
"""

from __future__ import annotations

import hmac
import re
import secrets
import threading

from starlette.responses import PlainTextResponse, Response

ENTER_PATH = "/enter"
COOKIE = "household_session"
KEY_BYTES = 32
# 32 random bytes written as URL-safe text come to 43 characters.
MIN_KEY_LENGTH = 43
_KEY_FORM = re.compile(r"[A-Za-z0-9_-]+")

REFUSAL = (
    "This address answers only the window it was started for. "
    "Start the app from the Start menu, or with the command: uv run household"
)

# What a page served by the engine may load and contact: the engine itself.
# Inline style attributes are allowed because React and the chart library set
# sizes that way; data: is allowed for images and fonts because the screen's
# build tool turns very small files into them. Scripts get neither.
CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "style-src-attr 'unsafe-inline'",
        "img-src 'self' data:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)


class SessionKeyError(ValueError):
    """A start-up key was supplied that is too short or oddly formed to trust."""


def new_key() -> str:
    return secrets.token_urlsafe(KEY_BYTES)


def _same(offered: str, expected: str) -> bool:
    """Compare two keys in a way that takes the same time whether or not they match."""
    return hmac.compare_digest(offered.encode(), expected.encode())


class Session:
    """One start of the engine: its start-up key and, once exchanged, its session key."""

    def __init__(self, start_key: str | None = None) -> None:
        if start_key is None:
            start_key = new_key()
        elif len(start_key) < MIN_KEY_LENGTH or not _KEY_FORM.fullmatch(start_key):
            raise SessionKeyError(
                f"The start-up key must be at least {MIN_KEY_LENGTH} letters, digits, "
                "hyphens or underscores (32 random bytes). The one supplied is not."
            )
        self.start_key = start_key
        self._session_key: str | None = None
        self._lock = threading.Lock()

    def enter(self, offered: str) -> str | None:
        """Exchange the start-up key for the session key. This works once per start."""
        with self._lock:
            if self._session_key is not None or not _same(offered, self.start_key):
                return None
            self._session_key = new_key()
            return self._session_key

    def allows(self, offered: str | None) -> bool:
        key = self._session_key
        return key is not None and offered is not None and _same(offered, key)


def refusal() -> Response:
    return PlainTextResponse(REFUSAL, status_code=401)


def protect(response: Response, path: str) -> Response:
    """Add the page rules to an answer, and "do not store" where it could hold data."""
    response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
    if path.startswith("/api/") or path == ENTER_PATH or response.status_code == 401:
        response.headers["Cache-Control"] = "no-store"
    return response
