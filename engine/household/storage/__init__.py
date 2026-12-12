"""Opening profile databases.

Every profile database is opened through `open_profile`, so anything that
must apply to all of them (schema upgrades now, encryption later) has one
place to live.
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


def schema_version(connection: sqlite3.Connection) -> int:
    return connection.execute("PRAGMA user_version").fetchone()[0]


def open_profile(path: Path) -> sqlite3.Connection:
    """Open a profile database, creating or upgrading its layout as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    current = schema_version(connection)
    for number, script in migrations():
        if number > current:
            connection.executescript(script.read_text(encoding="utf-8"))
            # PRAGMA cannot take a bound value; `number` is an int from a file name.
            connection.execute(f"PRAGMA user_version = {int(number)}")
            connection.commit()
    return connection
