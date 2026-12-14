"""Opening profile databases.

A profile's database exists only in memory. `open_profile` is the one place it
is opened: it is given the decrypted bytes of a profile file (or nothing, for a
new profile) and returns a database that lives in memory. No database file is
written to disk at any moment, and SQLite is told to keep its scratch space in
memory too. Reading and writing the encrypted file is the job of
`household.protection`; tests/test_protection.py checks that no other engine
code connects to a database.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def migrations() -> list[tuple[int, Path]]:
    """Numbered schema files, in the order they are applied."""
    found = []
    for path in MIGRATIONS_DIR.glob("*.sql"):
        found.append((int(path.name.split("_", 1)[0]), path))
    return sorted(found)


def latest_version() -> int:
    """The layout this version of the app brings a profile up to."""
    return migrations()[-1][0]


def schema_version(connection: sqlite3.Connection) -> int:
    return connection.execute("PRAGMA user_version").fetchone()[0]


def prepare(connection: sqlite3.Connection) -> None:
    """The settings every profile database is used with."""
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA temp_store = MEMORY")


def open_profile(image: bytes | None = None) -> sqlite3.Connection:
    """A database in memory, holding `image` (a profile's decrypted bytes) or nothing.

    The layout is not touched here: see `upgrades_due` and `upgrade`. The
    connection may be used from any thread; the caller sees to it that one
    thread uses it at a time (`household.protection.opened`).
    """
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    if image:
        connection.deserialize(image)
    prepare(connection)
    return connection


def upgrades_due(connection: sqlite3.Connection) -> bool:
    """Whether this database was made by an older version of the app."""
    current = schema_version(connection)
    return any(number > current for number, _ in migrations())


def upgrade(connection: sqlite3.Connection) -> None:
    """Bring the database's layout up to date. In a new database this creates it."""
    current = schema_version(connection)
    for number, script in migrations():
        if number > current:
            connection.executescript(script.read_text(encoding="utf-8"))
            # PRAGMA cannot take a bound value; `number` is an int from a file name.
            connection.execute(f"PRAGMA user_version = {int(number)}")
            connection.commit()
