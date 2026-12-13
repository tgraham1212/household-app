"""Make the profile file that the tests open as "a file from another PC".

Run once, from the project folder:  uv run python tools/make_format_fixture.py

It builds a small profile of invented data the way the app builds a real one (the
full password setting, a Windows lock), and writes it as text to
tests/fixtures/profile-format-1.txt. Its password and recovery key are written at
the top of that file: they open invented data only.

The file is made once and never again. Every later version of the app has to open
this same file, which is what proves that files of format 1 stay readable
(requirement 9.10). The tool refuses to replace it.

Nothing is left on this PC: the profile is built in a temporary folder that is
removed, and its entry in Windows Credential Manager is deleted. That missing
entry is the point: on any PC that opens the file, the Windows lock has no secret,
as on a PC the profile was moved to.
"""

from __future__ import annotations

import base64
import sys
import tempfile
import textwrap
from pathlib import Path

from household.profiles import ProfileStore
from household.protection import format, locks

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "profile-format-1.txt"
NAME = "fixture"
PASSWORD = "fixture-password"  # noqa: S105  (published: it opens invented data only)
ACCOUNTS = [
    (1, "Fixture Checking", "checking", "USD"),
    (2, "Fixture Savings", "savings", "USD"),
]
TRANSACTIONS = [
    (1, 1, "2026-01-05", "Invented Grocer", -5432, "USD"),
    (2, 1, "2026-01-15", "Invented Employer", 250000, "USD"),
    (3, 2, "2026-01-16", "Transfer from checking", 40000, "USD"),
]
# The secret scan would stop this line, rightly: it is a real key. The mark lets this one
# line through, and the scan still reads the rest of the file (see docs/privacy.md).
ALLOWED = "# gitleaks:allow (published on purpose: it opens invented data only)"
HEADING = """\
# A profile file of invented data, made once by tools/make_format_fixture.py on the
# owner's PC. Do not regenerate it: tests/test_protection.py opens this same file with
# every later version of the app. The password and recovery key open invented data only.
"""


def build() -> tuple[bytes, str]:
    """The profile's file and its recovery key. Nothing stays on this PC."""
    with tempfile.TemporaryDirectory() as folder:
        store = ProfileStore(data_dir=Path(folder), cost=locks.FULL)
        profile, recovery_key = store.create(NAME, PASSWORD)
        try:
            with profile.change() as connection:
                connection.executemany(
                    "INSERT INTO accounts (id, name, kind, currency) VALUES (?, ?, ?, ?)",
                    ACCOUNTS,
                )
                connection.executemany(
                    "INSERT INTO transactions"
                    " (id, account_id, posted_on, description, amount_minor, currency)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    TRANSACTIONS,
                )
        finally:
            profile.close()
        blob = store.path(NAME).read_bytes()
        store.delete(NAME)  # removes the file and its entry in Credential Manager
    return blob, recovery_key


def as_text(blob: bytes, recovery_key: str) -> str:
    lines = [
        HEADING.rstrip(),
        f"format: {format.FORMAT}",
        f"password: {PASSWORD}",
        f"recovery key: {recovery_key}  {ALLOWED}",
        f"accounts: {'; '.join(row[1] for row in ACCOUNTS)}",
        f"transactions: {len(TRANSACTIONS)}",
        "---",
        *textwrap.wrap(base64.b64encode(blob).decode("ascii"), 76),
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    if FIXTURE.exists():
        sys.exit(
            f"{FIXTURE} is already there and is not replaced: later versions of the app "
            "must keep opening that same file."
        )
    blob, recovery_key = build()
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(as_text(blob, recovery_key), encoding="ascii", newline="\n")
    print(f"Wrote {FIXTURE} ({len(blob):,} bytes of profile).")


if __name__ == "__main__":
    main()
