"""Add the app's RentCast key to Windows Credential Manager.

Run from the project folder:  uv run python -m tools.set_rentcast_key

The key is asked for without being shown, and is stored only in Credential
Manager, as `rentcast-key` under the name `HouseholdApp` (requirement 2.5). It
is never printed, and never written to a file. See docs/assets.md.
"""

from __future__ import annotations

import getpass
from collections.abc import Callable

from household import secrets
from household.sources.rentcast import KEY_NAME


def main(ask: Callable[[str], str] = getpass.getpass, say: Callable[[str], None] = print) -> int:
    if secrets.get_secret(KEY_NAME):
        say("A RentCast key is already held on this PC. Typing a new one replaces it.")
    key = ask("Paste your RentCast key (it will not be shown), then press Enter: ").strip()
    if not key:
        say("Nothing was typed, so nothing was changed.")
        return 1
    if any(character.isspace() for character in key):
        say("A RentCast key has no spaces in it, so nothing was changed.")
        return 1
    secrets.set_secret(KEY_NAME, key)
    say(
        "The RentCast key is saved in Windows Credential Manager. The next refresh reads the "
        "value of each home in Settings › Real estate."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
