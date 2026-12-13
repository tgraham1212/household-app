"""Profile protection: the encrypted profile file and who may open it.

A profile is one encrypted file (format.py). Its contents are encrypted under
a random data key, and the file holds three locked copies of that key
(locks.py): one opened by the password, one by the recovery key, one by a
secret Windows keeps for the owner's account. See docs/profile-protection.md.

Every refusal this package makes is one of the errors below, so the local API
and the commands can answer each in plain words.
"""

from __future__ import annotations


class ProtectionError(Exception):
    """A profile file could not be opened, changed or saved."""

    kind = "protection"
    # Seconds until another password will be looked at, when the refusal sets a wait.
    wait_seconds: int | None = None


class DamagedFile(ProtectionError):
    """The file is not what was saved: cut short, altered, or not a profile at all."""

    kind = "damaged"


class UnknownFormat(ProtectionError):
    """The file carries a format number this version of the app does not know."""

    kind = "unknown_format"


class WrongSecret(ProtectionError):
    """The password or recovery key offered does not open the profile."""

    kind = "wrong"


class Waiting(ProtectionError):
    """A wait after wrong passwords is in force; the password offered was not looked at."""

    kind = "wait"


class Declined(ProtectionError):
    """Windows did not confirm the person, so the Windows-account reset was not done."""

    kind = "declined"


class InvalidPassword(ProtectionError):
    """A new password breaks the one rule: 12 to 1,024 characters."""

    kind = "invalid"


class InvalidRecoveryKey(ProtectionError):
    """What was typed cannot be a recovery key, whatever profile it is for."""

    kind = "invalid_key"


class NotAvailable(ProtectionError):
    """This PC does not hold the Windows secret for the profile."""

    kind = "unavailable"


class SaveFailed(ProtectionError):
    """Windows refused to replace the profile's file, so the change did not happen."""

    kind = "save_failed"


class InUse(ProtectionError):
    """Another running copy of the app has the profile open."""

    kind = "in_use"


class NotOpen(ProtectionError):
    """The profile has been closed; nothing of it is held any more."""

    kind = "not_open"
