"""Sign-in: which profile the engine holds open, if any (requirements 8.3, 8.14).

The engine is in one of three states:

    signed out          nothing is held
    open: <profile>     the profile's database and key are in memory
    locked: <profile>   nothing is held; the engine remembers which profile
                        to offer, so the screen can say "home is locked"

This is the engine's own check. The screens only ask; a program that talks to
the engine directly meets the same refusals (see docs/profile-protection.md).
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from household import backup
from household.profiles import ProfileStore
from household.protection import Declined, InvalidRecoveryKey, NotOpen, locks
from household.protection.opened import OpenProfile

NONE_OPEN = "No profile is open. Sign in first."


class SignIn:
    """The engine's sign-in state. One sign-in runs at a time."""

    def __init__(
        self,
        store: ProfileStore,
        copy_to_clipboard: Callable[[str], None] | None = None,
        confirm_windows: Callable[[str], bool] | None = None,
        on_open: Callable[[OpenProfile], None] | None = None,
    ) -> None:
        self.store = store
        self._copy_to_clipboard = copy_to_clipboard
        # Told of each profile opened by a sign-in, an unlock, a new profile or a new
        # password, once the sign-in is over (the refresh at sign-in, requirement 10.30).
        self._on_open = on_open
        # Asks Windows to confirm the person; given the profile's name for the prompt.
        self._confirm_windows = confirm_windows
        # Held for the whole of a sign-in, so that Argon2id's memory is set aside
        # once, not once for every request that arrives together.
        self._signing = threading.RLock()
        self._open: OpenProfile | None = None
        self._locked: str | None = None
        self._recovery_key: str | None = None
        self._backup: backup.Outcome | None = None

    # -- what the status request reports ----------------------------------------

    @property
    def open_name(self) -> str | None:
        profile = self._open
        return profile.name if profile is not None and not profile.closed else None

    @property
    def locked_name(self) -> str | None:
        return self._locked

    @property
    def recovery_key_waiting(self) -> bool:
        return self._recovery_key is not None

    @property
    def backup_outcome(self) -> backup.Outcome | None:
        """What the backup at the last sign-in came to, while that profile is open."""
        return self._backup if self.open_name is not None else None

    def opened(self) -> OpenProfile:
        """The open profile. Every request that touches data goes through here."""
        profile = self._open
        if profile is None or profile.closed:
            raise NotOpen(NONE_OPEN)
        return profile

    # -- changing state ---------------------------------------------------------

    def _opened(self, profile: OpenProfile) -> None:
        if self._on_open is not None and not profile.closed:
            self._on_open(profile)

    def _hold(self, profile: OpenProfile, recovery_key: str | None = None) -> OpenProfile:
        # The file has just opened, so it is known to be good: the moment to copy it
        # to the backup folder (requirement 9.6). A missed backup does not stop sign-in.
        self._backup = backup.at_sign_in(self.store, profile.name)
        earlier = self._open
        self._open = profile
        self._locked = None
        self._recovery_key = recovery_key
        if earlier is not None and earlier is not profile:
            earlier.close()
        return profile

    def _let_go_of(self, name: str) -> None:
        """Close the open profile if it is `name`, so that its file can be opened afresh."""
        if self.open_name is not None and self.open_name.lower() == name.lower():
            self.lock()

    def open(self, name: str, password: str) -> None:
        """Sign in: open the named profile with its password.

        On a refusal the state is as it was, except that signing in again to the
        profile that is already open locks it first.
        """
        with self._signing:
            stored = self.store.stored_name(name)
            self._let_go_of(stored)
            profile = self._hold(self.store.open(stored, password))
        self._opened(profile)

    def lock(self) -> None:
        """Close the open profile and remember its name. Asked for by the owner
        (requirement 8.14) and by Windows locking or sleeping (requirement 8.12)."""
        with self._signing:
            profile = self._open
            if profile is None:
                return
            name = profile.name
            self._open = None
            self._recovery_key = None
            self._backup = None
            self._locked = name
            profile.close()

    def create(self, name: str, password: str) -> str:
        """Make a profile, open it, and hand back its recovery key (requirement 8.7)."""
        with self._signing:
            profile, recovery_key = self.store.create(name, password)
            self.store.remember(profile.name)
            self._hold(profile, recovery_key)
        self._opened(profile)
        return recovery_key

    def reset(
        self,
        name: str,
        new_password: str,
        *,
        recovery_key: str | None = None,
        windows_account: bool = False,
    ) -> None:
        """Set a new password and open the profile.

        The way in is the recovery key (requirement 8.8) or, on this PC, the
        owner's Windows account (requirement 8.10). The Windows account is used
        only after Windows itself has confirmed the person (requirement 8.11).
        """
        with self._signing:
            stored = self.store.stored_name(name)
            locks.check_new_password(new_password)
            if recovery_key is None:
                if not windows_account:
                    raise InvalidRecoveryKey("A recovery key is 8 groups of 4 characters.")
                # Windows is not asked about a profile its account cannot open anyway.
                self.store.check_windows_account_opens(stored)
                if self._confirm_windows is None or not self._confirm_windows(stored):
                    raise Declined(
                        "Windows did not confirm that it is you, so the password was not changed."
                    )
            self._let_go_of(stored)
            profile = self._hold(
                self.store.reset_password(
                    stored,
                    new_password,
                    recovery_key=recovery_key,
                    windows_account=recovery_key is None,
                )
            )
        self._opened(profile)

    # -- the recovery key that was just issued ----------------------------------

    def copy_recovery_key(self) -> None:
        """Put the waiting recovery key on the clipboard. The request carries no text,
        so a page cannot use it to put anything else there."""
        with self._signing:
            self.opened()
            if self._recovery_key is None:
                raise NotOpen("No recovery key is waiting to be saved.")
            if self._copy_to_clipboard is not None:
                self._copy_to_clipboard(self._recovery_key)

    def forget_recovery_key(self) -> None:
        """The owner has saved the key and continued. No later request returns it."""
        with self._signing:
            self.opened()
            self._recovery_key = None
