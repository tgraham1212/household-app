"""What a bank's file adds (Calc 20 in docs/calculations.md; requirements 10.19 to 10.23).

Each account in the file is matched to the one bank or card account of the owner's whose
last 4 digits are the same. For each matched account only the transactions dated before
Plaid's first transaction for it are added, and none whose file id is already stored. The
file's closing balance is compared with the balance the app works out for that day. Nothing
here reads or writes the profile: `imports/history.py` gives it what it needs.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence, Set
from dataclasses import dataclass
from datetime import date

from household.imports.ofx import Entry, FileAccount

# An imported transaction's own id is this followed by the id the file gives it, so it can
# never be the same as an id from Plaid.
SOURCE_PREFIX = "ofx:"


def source_id(entry: Entry) -> str:
    """The id an imported transaction is stored under."""
    return SOURCE_PREFIX + entry.fitid


@dataclass(frozen=True)
class OwnAccount:
    """One of the owner's accounts, as Calc 20 needs it."""

    id: int
    name: str
    kind: str  # checking, savings, credit_card, investment, loan or other
    mask: str | None  # the last digits of its number, as Plaid gave them


@dataclass(frozen=True)
class Matches:
    matched: tuple[tuple[FileAccount, OwnAccount], ...]
    # Each account in the file left out: why ("none" or "several") and how many matched.
    skipped: tuple[tuple[FileAccount, str, int], ...]


@dataclass(frozen=True)
class Added:
    entries: tuple[Entry, ...]  # to be stored, oldest first
    repeats: int  # already stored, by their file id
    unreadable: int  # with no amount that could be read
    after_plaid: int  # on or after Plaid's first day for the account, so left to Plaid


@dataclass(frozen=True)
class Check:
    state: str  # "agrees", "off" or "unknown"
    off_minor: int | None  # the file's balance less the app's, when "off"


def match(file_accounts: Sequence[FileAccount], accounts: Sequence[OwnAccount]) -> Matches:
    """Match each account in the file by its last 4 digits (10.19). Built by piece B."""
    raise NotImplementedError("Calc 20 is built by piece B.")


def plaid_begins(rows: Iterable[Mapping]) -> date | None:
    """The first day of Plaid's history for an account: the earliest `posted_on` among its
    rows with no `import_id` and `pending` 0, or None when it has none (10.20). Built by
    piece B."""
    raise NotImplementedError("Calc 20 is built by piece B.")


def to_add(entries: Iterable[Entry], begins: date | None, known_ids: Set[str]) -> Added:
    """The entries a file adds to one account (10.20, 10.21, 10.22). Built by piece B."""
    raise NotImplementedError("Calc 20 is built by piece B.")


def balance_check(file_minor: int | None, kind: str, worked_minor: int | None) -> Check:
    """Compare the file's balance with the app's for the same day, a card's turned to this
    app's sign first (10.23). Built by piece B."""
    raise NotImplementedError("Calc 20 is built by piece B.")
