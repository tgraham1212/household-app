"""The wait after wrong passwords (requirement 8.6).

After the n-th wrong password in a row for a profile, further passwords for
it are refused for 2 to the power n seconds, up to 60: 2, 4, 8, 16, 32, 60,
60, ... A password offered during a wait is refused without being checked.
The right password, once the wait is over, clears the count. There is no
lockout.

The count and the time of the last wrong password are kept per profile in
`attempts.json` in the data folder, so restarting the app does not shorten a
wait. Anyone who can delete that file can also copy the profile and guess
without the app; the wait slows guessing through the app, and the cost of each
guess (locks.py) is what protects the file.
"""

from __future__ import annotations

import json
import math
import threading
import time
from collections.abc import Callable
from pathlib import Path

from household.protection import SaveFailed, saving

LONGEST_WAIT = 60


def wait_after(wrong: int) -> int:
    """Seconds to wait after the `wrong`-th wrong password in a row."""
    if wrong <= 0:
        return 0
    return min(2 ** min(wrong, 6), LONGEST_WAIT)


class Attempts:
    """Wrong passwords in a row, per profile, and the wait each has earned."""

    def __init__(self, path: Path, clock: Callable[[], float] = time.time) -> None:
        self._path = path
        self._clock = clock
        self._lock = threading.Lock()
        # Used when the file cannot be written, so that a wait still applies.
        self._held: dict[str, dict] | None = None

    def _read(self) -> dict[str, dict]:
        if self._held is not None:
            return self._held
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict):
            return {}
        entries = {}
        for name, entry in data.items():
            wrong, last = (
                (entry.get("wrong"), entry.get("last")) if isinstance(entry, dict) else (0, 0)
            )
            if isinstance(wrong, int) and wrong > 0 and isinstance(last, int | float):
                entries[name] = {"wrong": wrong, "last": float(last)}
        return entries

    def _write(self, entries: dict[str, dict]) -> None:
        try:
            saving.save(self._path, json.dumps(entries, indent=2).encode("utf-8"))
            self._held = None
        except SaveFailed:
            self._held = entries

    def wait_left(self, profile: str) -> int:
        """Whole seconds until a password for `profile` will be looked at; 0 when none."""
        with self._lock:
            entries = self._read()
            entry = entries.get(profile.lower())
            if entry is None:
                return 0
            now = self._clock()
            if now < entry["last"]:
                # The clock has moved backwards. Count that as no time having passed,
                # from now, so the wait can never grow past its limit.
                entry["last"] = now
                self._write(entries)
            left = wait_after(entry["wrong"]) - (now - entry["last"])
            return max(0, math.ceil(left))

    def wrong(self, profile: str) -> int:
        """Record a wrong password. Returns the wait, in seconds, that now applies."""
        with self._lock:
            entries = self._read()
            count = entries.get(profile.lower(), {}).get("wrong", 0) + 1
            entries[profile.lower()] = {"wrong": count, "last": self._clock()}
            self._write(entries)
            return wait_after(count)

    def count(self, profile: str) -> int:
        with self._lock:
            return self._read().get(profile.lower(), {}).get("wrong", 0)

    def clear(self, profile: str) -> None:
        """The right password was given: the count returns to 0."""
        with self._lock:
            entries = self._read()
            if entries.pop(profile.lower(), None) is not None:
                self._write(entries)
