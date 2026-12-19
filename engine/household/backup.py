"""Copies of profile files, and restoring from one (requirements 9.4 to 9.9 and 2.11).

There are two kinds of copy. Both are the profile's file exactly as it is:
encrypted, and opened only by the password or recovery key it had when the
copy was made.

    safety copies   in the data folder on this PC, made before each operation
                    that rewrites a profile in bulk; the 10 newest are kept.
                    If one cannot be made, the operation is refused.
    backup copies   in the backup folder the owner has set, made at sign-in
                    when the file differs from the newest copy there; the
                    newest copy of each day is kept, for the 30 newest days.
                    If one cannot be made, sign-in goes ahead and the screen
                    says the backup was missed.

A copy is named `<profile>-<date>-<time>.household`, the time in UTC so that
names sort in the order they were made through a clock change. It is written
through the saving module (under a temporary name, then renamed), read back
and compared with the original.

See docs/backups.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from household import config, storage
from household.protection import SaveFailed, WrongSecret, format, guard, opened, saving

EXTENSION = ".household"
SAFETY_KEPT = 10  # copies
BACKUP_DAYS_KEPT = 30  # days, one copy each (requirement 9.7)
SAFETY_FOLDER = "safety-copies"
BACKUP_FOLDER_SETTING = "backup_folder"
NO_FOLDER_SET = "No backup folder is set."
# <profile>-<YYYYMMDD>-<HHMMSS><letter>.household; the letter tells apart copies
# made within one second, and sorts after the copy that has none.
_COPY_NAME = re.compile(r"(?P<profile>.+)-(?P<stamp>\d{8}-\d{6})(?P<again>[a-z]?)\.household")
_STAMP = "%Y%m%d-%H%M%S"


class BackupError(Exception):
    """A backup or restore request was refused."""


@dataclass(frozen=True)
class Copy:
    """One copy of a profile's file."""

    kind: str  # "safety" or "backup"
    path: Path
    made: datetime  # in UTC, as the copy's name records it


@dataclass(frozen=True)
class Outcome:
    """What a sign-in's backup came to. The screen shows one or the other."""

    newest: datetime | None  # when the newest backup copy was made
    missed: str | None  # why no copy could be made this time


# -- the copies in one folder ---------------------------------------------------


def _copies(folder: Path, kind: str) -> list[Copy]:
    """The copies in a folder, oldest first. Other files there are left alone."""
    found = []
    for path in folder.glob(f"*{EXTENSION}"):
        named = _COPY_NAME.fullmatch(path.name)
        if named is None:
            continue
        try:
            made = datetime.strptime(named["stamp"], _STAMP).replace(tzinfo=UTC)
        except ValueError:
            continue
        found.append(Copy(kind, path, made))
    return sorted(found, key=lambda copy: copy.path.name)


def _free_name(folder: Path, profile: str, now: float) -> Path:
    stamp = datetime.fromtimestamp(now, UTC).strftime(_STAMP)
    for again in ("", *"abcdefghijklmnopqrstuvwxyz"):
        path = folder / f"{profile}-{stamp}{again}{EXTENSION}"
        if not path.exists():
            return path
    raise SaveFailed(f"Too many copies of {profile} were asked for within one second.")


def _day(copy: Copy):
    """The PC's own date of a copy, so a day is the owner's day."""
    return copy.made.astimezone().date()


def _dropped(copies: list[Copy], keep: int, by_day: bool) -> list[Copy]:
    """The copies to remove: beyond the `keep` newest; or, by day, every copy but the newest
    of its day, and every day beyond the `keep` newest days."""
    if not by_day:
        return copies[:-keep]
    newest_of_day: dict = {}
    for copy in copies:  # oldest first, so each day ends with its newest
        newest_of_day[_day(copy)] = copy
    kept = set(sorted(newest_of_day)[-keep:])
    return [copy for copy in copies if _day(copy) not in kept or newest_of_day[_day(copy)] != copy]


def _copy_into(
    folder: Path, kind: str, store, stored: str, keep: int, blob: bytes, by_day: bool = False
) -> Copy:
    """Write `blob` as the newest copy in `folder`, check it, and drop the oldest: beyond
    `keep` copies, or with `by_day`, beyond one a day for `keep` days."""
    target = _free_name(folder, stored, store.clock())
    saving.save(target, blob)
    try:
        intact = saving.read(target) == blob
    except OSError:
        intact = False
    if not intact:
        target.unlink(missing_ok=True)
        raise SaveFailed(f"The copy written to {target} did not read back as it was written.")
    copies = _copies(folder, kind)
    for old in _dropped(copies, keep, by_day):
        try:
            old.path.unlink()
        except OSError:
            pass  # still listed, and tried again when the next copy is made
    return copies[-1]


def _read_profile(store, stored: str) -> bytes:
    try:
        return saving.read(store.path(stored))
    except OSError as error:
        raise SaveFailed(f"The profile's file could not be read: {error}") from error


# -- safety copies (requirements 9.4 and 9.5) -----------------------------------


def safety_folder(store, stored: str) -> Path:
    return store.data_dir / SAFETY_FOLDER / stored


def safety_copy(store, stored: str) -> Copy:
    """Copy the profile's file to the safety folder, or refuse the operation that asked."""
    folder = safety_folder(store, stored)
    try:
        blob = _read_profile(store, stored)
        return _copy_into(folder, "safety", store, stored, SAFETY_KEPT, blob)
    except (SaveFailed, OSError) as error:
        raise SaveFailed(
            f"A safety copy of {stored} could not be made in {folder}, so nothing was "
            f"changed. ({error})"
        ) from error


# -- the backup folder (requirement 2.11) ---------------------------------------


def _outside_project(folder: Path) -> Path:
    folder = folder.expanduser().resolve()
    root = config.project_root()
    if root is not None and (folder == root or root in folder.parents):
        raise BackupError(
            f"The backup folder ({folder}) is inside the project folder ({root}). Backup "
            "copies are profile files, and must be kept outside the project so they can "
            "never be committed."
        )
    return folder


def backup_folder(store) -> Path | None:
    """The folder the owner has set for backup copies, or None when none is set."""
    setting = store.setting(BACKUP_FOLDER_SETTING)
    if not isinstance(setting, str) or not setting:
        return None
    return _outside_project(Path(setting))


def set_backup_folder(store, folder: str) -> Path:
    """Set where backup copies go. Refused, with the earlier setting kept, if the
    folder is inside the project or cannot be made."""
    if not folder.strip():
        raise BackupError("Name the folder backup copies should go to.")
    chosen = _outside_project(Path(folder))
    try:
        chosen.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise BackupError(f"The backup folder {chosen} could not be made: {error}") from error
    store.set_setting(BACKUP_FOLDER_SETTING, str(chosen))
    return chosen


# -- backup copies (requirements 9.6 to 9.8) ------------------------------------


def backup_copy(store, stored: str) -> Copy:
    """Copy the profile's file to the backup folder unless the newest copy there
    is identical. Returns the newest copy. Raises when no copy could be made."""
    base = backup_folder(store)
    if base is None:
        raise BackupError(NO_FOLDER_SET)
    folder = base / stored
    blob = _read_profile(store, stored)
    if not base.is_dir():
        # Not made here: a missing folder most often means its drive is absent.
        raise BackupError(f"The backup was not made: the folder {base} could not be reached.")
    try:
        earlier = _copies(folder, "backup")
        if earlier and saving.read(earlier[-1].path) == blob:
            return earlier[-1]
        return _copy_into(folder, "backup", store, stored, BACKUP_DAYS_KEPT, blob, by_day=True)
    except (SaveFailed, OSError) as error:
        raise BackupError(f"The backup was not made in {base}: {error}") from error


def at_sign_in(store, stored: str) -> Outcome:
    """The backup that goes with a sign-in. It never stops the sign-in."""
    try:
        return Outcome(newest=backup_copy(store, stored).made, missed=None)
    except (BackupError, SaveFailed, OSError) as error:
        return Outcome(newest=None, missed=str(error))


def copies(store, stored: str) -> list[Copy]:
    """Every copy of a profile, safety and backup, oldest first."""
    found = _copies(safety_folder(store, stored), "safety")
    try:
        base = backup_folder(store)
    except BackupError:
        base = None
    if base is not None:
        found += _copies(base / stored, "backup")
    return sorted(found, key=lambda copy: (copy.made, copy.path.name))


# -- restore (requirement 9.9) --------------------------------------------------


def restore(
    store,
    name: str,
    file: Path,
    *,
    password: str | None = None,
    recovery_key: str | None = None,
) -> Copy | None:
    """Put a copy in a profile's place, once the copy has opened.

    Returns the safety copy made of the file that was replaced, or None when
    the name was new and the restore created the profile.
    """
    path = store.path(name)  # refuses a name that cannot be a profile's
    for existing in store.list():
        if existing.lower() == name.lower():
            name, path = existing, store.path(existing)
    try:
        blob = saving.read(Path(file))
    except FileNotFoundError as error:
        raise BackupError(f"The copy could not be read: there is no file at {file}") from error
    except OSError as error:
        raise BackupError(f"The copy {file} could not be read: {error.strerror}") from error

    # Prove the copy opens, in memory, before anything on disk is touched.
    parsed = format.read(blob)
    try:
        data_key = opened.unlock(parsed, password=password, recovery_key=recovery_key)
    except WrongSecret as error:
        used = "password" if password is not None else "recovery key"
        raise WrongSecret(
            f"That {used} does not open the copy. A copy opens with the {used} it had "
            "when it was made. Nothing was changed."
        ) from error
    storage.open_profile(format.decrypt(parsed, data_key)).close()

    held = guard.hold(path)  # refused while the profile is open in a running app
    try:
        replaced = safety_copy(store, name) if path.exists() else None
        saving.save(path, blob)
    finally:
        held.release()
    return replaced
