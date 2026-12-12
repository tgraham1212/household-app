"""Profiles: separate sets of data, one database file each (requirements 3.1 to 3.4)."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from household import config, storage

_NAME = re.compile(r"[A-Za-z0-9_-]{1,40}")
# Names Windows reserves for devices; a file cannot safely carry them.
_RESERVED = {"con", "prn", "aux", "nul"} | {f"{p}{n}" for p in ("com", "lpt") for n in range(1, 10)}


class ProfileError(Exception):
    """A profile request was refused. `kind` is one of: invalid, exists, missing."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


def check_name(name: str) -> None:
    if not isinstance(name, str) or not _NAME.fullmatch(name) or name.lower() in _RESERVED:
        raise ProfileError(
            "invalid",
            "A profile name is 1 to 40 characters: letters, digits, hyphen and underscore.",
        )


class ProfileStore:
    """The profiles in one data folder, and which of them is open."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir if data_dir is not None else config.data_dir()
        self.folder = self.data_dir / "profiles"
        self._settings = self.data_dir / "settings.json"

    # -- listing and creating -------------------------------------------------

    def list(self) -> list[str]:
        if not self.folder.is_dir():
            return []
        return sorted(path.stem for path in self.folder.glob("*.db"))

    def path(self, name: str) -> Path:
        check_name(name)
        return self.folder / f"{name}.db"

    def exists(self, name: str) -> bool:
        # Windows file names ignore case, so "Home" and "home" are one profile.
        return name.lower() in {existing.lower() for existing in self.list()}

    def _stored_name(self, name: str) -> str:
        for existing in self.list():
            if existing.lower() == name.lower():
                return existing
        raise ProfileError("missing", f"There is no profile named {name!r}.")

    def create(self, name: str) -> None:
        check_name(name)
        if self.exists(name):
            raise ProfileError("exists", f"A profile named {name!r} already exists.")
        storage.open_profile(self.path(name)).close()

    def delete(self, name: str) -> None:
        """Remove a profile file. Used to rebuild the demo profile."""
        stored = self._stored_name(name)
        self.path(stored).unlink()
        if self.open_name() == stored:
            self._write_settings({})

    # -- the open profile -----------------------------------------------------

    def _read_settings(self) -> dict:
        try:
            return json.loads(self._settings.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _write_settings(self, settings: dict) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._settings.write_text(json.dumps(settings, indent=2), encoding="utf-8")

    def open_name(self) -> str | None:
        """Name of the open profile, or None when no profile is open."""
        name = self._read_settings().get("open_profile")
        if isinstance(name, str) and name in self.list():
            return name
        return None

    def switch(self, name: str) -> str:
        """Make `name` the open profile. The open profile is unchanged on refusal."""
        check_name(name)
        stored = self._stored_name(name)
        self._write_settings({"open_profile": stored})
        return stored

    def connect(self) -> sqlite3.Connection:
        """A connection to the open profile's database."""
        name = self.open_name()
        if name is None:
            raise ProfileError("missing", "No profile is open.")
        return storage.open_profile(self.path(name))
