"""The open profile: one database in memory, saved whole after each change.

While a profile is open the engine holds one `OpenProfile` for it: the
database connection, the data key and the file's header. The engine answers
requests on several threads, so they share the one connection behind a lock.

    with profile.read() as connection:      look at the data
    with profile.change() as connection:    change it; on leaving the block the
                                            change is committed and the file saved

There is no other way to reach the database. If the save is refused, the open
profile is loaded again from the file, so memory and disk never disagree
(requirement 9.2). Closing drops the connection, the key and the header.
"""

from __future__ import annotations

import sqlite3
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from household import storage
from household.protection import NotOpen, SaveFailed, format, guard, locks, saving
from household.protection.format import Parsed


class OpenProfile:
    """A profile that has been opened with one of its locks."""

    def __init__(
        self,
        name: str,
        path: Path,
        header: dict,
        data_key: bytes,
        connection: sqlite3.Connection,
        held: guard.Guard,
        waits: Sequence[float] = saving.RETRY_WAITS,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.name = name
        self.path = path
        self._header: dict | None = header
        self._data_key: bytes | None = data_key
        self._connection: sqlite3.Connection | None = connection
        self._guard = held
        self._waits = waits
        self._sleep = sleep
        self._lock = threading.RLock()

    # -- reading and changing ---------------------------------------------------

    @property
    def closed(self) -> bool:
        return self._connection is None

    def _open_connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise NotOpen(f"The profile {self.name!r} is closed.")
        return self._connection

    @property
    def header(self) -> dict:
        with self._lock:
            self._open_connection()
            return self._header  # type: ignore[return-value]

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        """The database, to look at. One thread at a time."""
        with self._lock:
            yield self._open_connection()

    @contextmanager
    def change(self) -> Iterator[sqlite3.Connection]:
        """The database, to change. Leaving the block commits and saves the file.

        If the block fails, nothing is changed. If the save is refused, nothing
        is changed either, and `SaveFailed` is raised.
        """
        with self._lock:
            connection = self._open_connection()
            try:
                yield connection
            except BaseException:
                connection.rollback()
                raise
            connection.commit()
            self.save()

    def save(self) -> None:
        """Write the open profile to its file, whole."""
        with self._lock:
            connection = self._open_connection()
            blob = format.write(self._header, self._data_key, connection.serialize())
            try:
                saving.save(self.path, blob, self._waits, self._sleep)
            except SaveFailed:
                self._reload()
                raise

    def replace_locks(self, **new_locks: dict | None) -> None:
        """Write new locks into the header and save. The data key stays the same."""
        with self._lock:
            self._open_connection()
            header = dict(self._header)
            header["locks"] = {**header["locks"], **new_locks}
            self._header = header
            self.save()  # a refused save puts the earlier header back

    def unlocked_copy_of_key(self) -> bytes:
        """The data key, for making a new lock. Never written anywhere by itself."""
        with self._lock:
            self._open_connection()
            return self._data_key  # type: ignore[return-value]

    def _reload(self) -> None:
        """Make memory match the file again, after a save that did not happen."""
        try:
            parsed = format.read(saving.read(self.path))
            image = format.decrypt(parsed, self._data_key)
            self._connection.deserialize(image)
            storage.prepare(self._connection)
            self._header = parsed.header
        except Exception:
            # Memory can no longer be trusted to match the file, so hold nothing.
            self.close()
            raise

    # -- closing ----------------------------------------------------------------

    def close(self) -> None:
        """Let go of everything: the database, the key, the header and the hold."""
        with self._lock:
            if self._connection is not None:
                self._connection.close()
            self._connection = None
            self._data_key = None
            self._header = None
            self._guard.release()


def unlock(
    parsed: Parsed,
    *,
    password: str | None = None,
    recovery_key: str | None = None,
    windows_account: bool = False,
) -> bytes:
    """The data key of a file that has been read, opened with one of its three locks."""
    if password is not None:
        return locks.open_with_password(parsed.header, password)
    if recovery_key is not None:
        return locks.open_with_recovery_key(parsed.header, recovery_key)
    if windows_account:
        return locks.open_with_windows_account(parsed.header)
    raise ValueError("One of the three locks must be named.")


def create(
    name: str,
    path: Path,
    password: str,
    cost: locks.Cost = locks.FULL,
    windows: bool = True,
    waits: Sequence[float] = saving.RETRY_WAITS,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[OpenProfile, str]:
    """Make a new, empty profile file. Returns it open, with its recovery key."""
    locks.check_new_password(password)
    held = guard.hold(path)
    try:
        header, data_key, recovery_key = locks.new_header(password, cost, windows)
        connection = storage.open_profile()
        storage.upgrade(connection)
        profile = OpenProfile(name, path, header, data_key, connection, held, waits, sleep)
        blob = format.write(header, data_key, connection.serialize())
        saving.save(path, blob, waits, sleep)
    except BaseException:
        held.release()
        raise
    return profile, recovery_key


def open_file(
    name: str,
    path: Path,
    *,
    password: str | None = None,
    recovery_key: str | None = None,
    windows_account: bool = False,
    before_upgrade: Callable[[], None] | None = None,
    waits: Sequence[float] = saving.RETRY_WAITS,
    sleep: Callable[[float], None] = time.sleep,
) -> OpenProfile:
    """Open a profile file with one of its locks and load its database into memory."""
    parsed = format.read(saving.read(path))
    held = guard.hold(path)
    try:
        # Safe only now that no other engine can be in the middle of a save.
        saving.remove_leftover(path)
        data_key = unlock(
            parsed, password=password, recovery_key=recovery_key, windows_account=windows_account
        )
        connection = storage.open_profile(format.decrypt(parsed, data_key))
        profile = OpenProfile(name, path, parsed.header, data_key, connection, held, waits, sleep)
        if storage.upgrades_due(connection):
            if before_upgrade is not None:
                before_upgrade()
            storage.upgrade(connection)
            profile.save()
    except BaseException:
        held.release()
        raise
    return profile
