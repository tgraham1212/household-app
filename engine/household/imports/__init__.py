"""Older history from a bank's file (docs/statement-import.md, requirements 10.18 to 10.26).

The owner downloads an account's history from the bank's website as one OFX file and imports
it in Settings › History. `ofx.py` reads the file; `history.py` adds what it holds to the
open profile, lists each import and removes one; Calc 20 (`calculations/imported.py`) decides
which transactions a file adds. The file itself is never kept (requirement 2.19).
"""

import base64
import binascii

# What the owner is told when a file cannot be imported. The words are the requirements'.
NOT_OFX = (
    "This is not an OFX file. Download it as OFX or QFX (Quicken) from the bank's website."
)
INVESTMENTS_ONLY = (
    "This file holds only investment accounts. Only bank and card accounts are read."
)
NOTHING_NEW = (
    "Nothing to add: every transaction in this file is on or after the day Plaid's history"
    " begins for its account."
)
TOO_LARGE = "This file is larger than 15 MB, which is more than a bank's file for two years."

# The most base64 text an import may send: a file of 15 MB. A bank's file for 24 months is
# under 2 MB.
MOST_SENT = 20_000_000


def file_bytes(sent: str) -> bytes:
    """The file's bytes from the base64 text the page sent, refusing a file too large."""
    if len(sent) > MOST_SENT:
        raise ImportProblem("too_large", TOO_LARGE)
    try:
        return base64.b64decode(sent, validate=True)
    except binascii.Error:
        raise ImportProblem("invalid", NOT_OFX) from None


def no_match(last_digits: list[str]) -> str:
    """The refusal for a file in which no account matches one of the owner's (10.19)."""
    if len(last_digits) == 1:
        held = f"an account ending {last_digits[0]}"
    else:
        held = "accounts ending " + ", ".join(last_digits[:-1]) + f" and {last_digits[-1]}"
    return f"No account in this file matches yours. It holds {held}."


class ImportProblem(Exception):
    """A file or an import that cannot be dealt with, with what to tell the owner."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind  # "invalid", "too_large", "missing" or "not_built"
