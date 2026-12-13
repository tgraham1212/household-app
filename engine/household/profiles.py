"""Profiles: separate sets of data, one encrypted file each (requirements 3.1 to 3.4).

A profile is the file `<name>.household` in the profiles folder. It is created
with a password and opened with that password; how the file is protected is
described in docs/profile-protection.md.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from household import backup, config
from household import secrets as credentials
from household.protection import (
    ProtectionError,
    SaveFailed,
    Waiting,
    WrongSecret,
    format,
    guard,
    locks,
    opened,
    saving,
)
from household.protection.attempts import Attempts
from household.protection.opened import OpenProfile

EXTENSION = ".household"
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
    """The profiles in one data folder.

    `cost` is what Argon2id spends on each password of a profile made here. The
    app always uses the full setting; tests hand in a lighter one. It can be
    set here and nowhere else: not by a request, a file or the environment.
    """

    def __init__(
        self,
        data_dir: Path | None = None,
        cost: locks.Cost = locks.FULL,
        clock: Callable[[], float] = time.time,
        waits: Sequence[float] = saving.RETRY_WAITS,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.data_dir = data_dir if data_dir is not None else config.data_dir()
        self.folder = self.data_dir / "profiles"
        self.cost = cost
        self.clock = clock
        self.attempts = Attempts(self.data_dir / "attempts.json", clock)
        self._settings = self.data_dir / "settings.json"
        self._waits = waits
        self._sleep = sleep

    # -- listing ----------------------------------------------------------------

    def list(self) -> list[str]:
        if not self.folder.is_dir():
            return []
        return sorted(path.name[: -len(EXTENSION)] for path in self.folder.glob(f"*{EXTENSION}"))

    def leftovers(self) -> list[str]:
        """Database files from before profiles were encrypted. They are never opened."""
        if not self.folder.is_dir():
            return []
        return sorted(path.name for path in self.folder.glob("*.db"))

    def path(self, name: str) -> Path:
        check_name(name)
        return self.folder / f"{name}{EXTENSION}"

    def exists(self, name: str) -> bool:
        # Windows file names ignore case, so "Home" and "home" are one profile.
        return name.lower() in {existing.lower() for existing in self.list()}

    def stored_name(self, name: str) -> str:
        """The name as the file carries it, or a refusal when there is no such profile."""
        check_name(name)
        for existing in self.list():
            if existing.lower() == name.lower():
                return existing
        raise ProfileError("missing", f"There is no profile named {name!r}.")

    # -- creating and deleting --------------------------------------------------

    def create(
        self,
        name: str,
        password: str,
        cost: locks.Cost | None = None,
        windows: bool = True,
    ) -> tuple[OpenProfile, str]:
        """Make an empty profile. Returns it open, with its recovery key, which is
        shown once and kept nowhere."""
        check_name(name)
        locks.check_new_password(password)
        if self.exists(name):
            raise ProfileError("exists", f"A profile named {name!r} already exists.")
        return opened.create(
            name, self.path(name), password, cost or self.cost, windows, self._waits, self._sleep
        )

    def delete(self, name: str) -> None:
        """Remove a profile's file and its entry in Credential Manager.

        Used to rebuild the demo profile. Refused while the profile is open in a
        running copy of the app.
        """
        stored = self.stored_name(name)
        path = self.path(stored)
        held = guard.hold(path)
        try:
            try:
                header = format.read(saving.read(path)).header
                if locks.has_windows_lock(header):
                    locks.forget_windows_secret(locks.profile_id(header))
            except (ProtectionError, OSError):
                pass  # a file too damaged to read names no entry to remove
            path.unlink()
            saving.remove_leftover(path)
        finally:
            held.release()
        self.attempts.clear(stored)
        if self.last_used() == stored:
            self.set_setting("last_used", None)

    # -- opening ----------------------------------------------------------------

    def _open_with_password(self, stored: str, password: str) -> OpenProfile:
        """Open a profile's file with its password, keeping the count of wrong ones."""
        left = self.attempts.wait_left(stored)
        if left > 0:
            waiting = Waiting(f"Wait {left} seconds before trying another password for {stored}.")
            waiting.wait_seconds = left
            raise waiting
        try:
            profile = opened.open_file(
                stored,
                self.path(stored),
                password=password,
                before_upgrade=lambda: self.before_bulk_rewrite(stored),
                waits=self._waits,
                sleep=self._sleep,
            )
        except WrongSecret as error:
            wrong = WrongSecret(f"That password does not open the {stored} profile.")
            wrong.wait_seconds = self.attempts.wrong(stored)
            raise wrong from error
        self.attempts.clear(stored)
        return profile

    def open(self, name: str, password: str) -> OpenProfile:
        """Open a profile with its password (requirement 8.3)."""
        stored = self.stored_name(name)
        profile = self._open_with_password(stored, password)
        self._lock_for_this_windows_account(profile)
        self.remember(stored)
        return profile

    def _lock_for_this_windows_account(self, profile: OpenProfile) -> None:
        """Make the Windows-account reset available on this PC, if it is not already.

        A profile brought from another PC carries a Windows lock that nothing on
        this PC opens. The first time it is opened here its data key is locked
        again under a secret of this PC's Windows account, so a reset through
        that account works from then on (requirement 8.10). A profile made
        without a Windows lock (the demo profile) is left without one. Failing
        to do this never stops the profile from opening.
        """
        try:
            header = profile.header
            if not locks.has_windows_lock(header) or locks.windows_lock_opens(header):
                return
            data_key = profile.unlocked_copy_of_key()
            profile.replace_locks(windows=locks.windows_lock(locks.profile_id(header), data_key))
        except (SaveFailed, credentials.Unavailable):
            pass

    def check_windows_account_opens(self, name: str) -> None:
        """Refuse, without opening anything, when this PC's Windows account cannot open
        the profile. Asked before Windows is asked to confirm the person."""
        header = format.read(saving.read(self.path(self.stored_name(name)))).header
        locks.open_with_windows_account(header)

    def before_bulk_rewrite(self, stored: str) -> None:
        """Called before an operation that rewrites a profile in bulk: a safety copy is
        made first, and the operation is refused if it cannot be (requirement 9.4)."""
        backup.safety_copy(self, stored)

    def reset_password(
        self,
        name: str,
        new_password: str,
        *,
        recovery_key: str | None = None,
        windows_account: bool = False,
    ) -> OpenProfile:
        """Set a new password, given the recovery key or this PC's Windows account.

        The data key is opened with the other lock and locked again under the
        new password; the profile's contents and its recovery key are unchanged.
        Returns the profile open.
        """
        stored = self.stored_name(name)
        locks.check_new_password(new_password)
        profile = opened.open_file(
            stored,
            self.path(stored),
            recovery_key=recovery_key,
            windows_account=windows_account,
            before_upgrade=lambda: self.before_bulk_rewrite(stored),
            waits=self._waits,
            sleep=self._sleep,
        )
        try:
            self.before_bulk_rewrite(stored)
            data_key = profile.unlocked_copy_of_key()
            profile.replace_locks(password=locks.password_lock(new_password, data_key, self.cost))
        except BaseException:
            profile.close()
            raise
        self._lock_for_this_windows_account(profile)
        self.attempts.clear(stored)
        self.remember(stored)
        return profile

    def new_recovery_key(self, name: str, password: str) -> str:
        """Replace a profile's recovery key, given its password (requirement 8.9)."""
        stored = self.stored_name(name)
        profile = self._open_with_password(stored, password)
        try:
            self.before_bulk_rewrite(stored)
            recovery_key = locks.new_recovery_key()
            data_key = profile.unlocked_copy_of_key()
            profile.replace_locks(recovery=locks.recovery_lock(recovery_key, data_key))
        finally:
            profile.close()
        return recovery_key

    # -- settings ---------------------------------------------------------------

    def _read_settings(self) -> dict:
        try:
            settings = json.loads(self._settings.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return settings if isinstance(settings, dict) else {}

    def setting(self, key: str) -> object:
        return self._read_settings().get(key)

    def set_setting(self, key: str, value: object) -> None:
        settings = self._read_settings()
        settings.pop("open_profile", None)  # from before profiles needed a password
        if value is None:
            settings.pop(key, None)
        else:
            settings[key] = value
        saving.save(
            self._settings,
            json.dumps(settings, indent=2).encode("utf-8"),
            self._waits,
            self._sleep,
        )

    def last_used(self) -> str | None:
        """The profile opened most recently, which the sign-in screen offers first."""
        name = self.setting("last_used")
        return name if isinstance(name, str) and name in self.list() else None

    def remember(self, stored: str) -> None:
        if self.last_used() != stored:
            try:
                self.set_setting("last_used", stored)
            except SaveFailed:
                pass  # a convenience only; the profile is open all the same
