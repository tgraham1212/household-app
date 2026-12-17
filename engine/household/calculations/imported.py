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


# The kinds of the owner's accounts a file's account can match: bank and card accounts.
MATCHABLE = frozenset({"checking", "savings", "credit_card"})
# A file calls a card account "card"; the app calls it "credit_card".
CARD_KINDS = frozenset({"card", "credit_card"})


def match(file_accounts: Sequence[FileAccount], accounts: Sequence[OwnAccount]) -> Matches:
    """Match each account in the file by its last 4 digits (10.19)."""
    matched: list[tuple[FileAccount, OwnAccount]] = []
    skipped: list[tuple[FileAccount, str, int]] = []
    for file_account in file_accounts:
        found = [
            account
            for account in accounts
            if account.kind in MATCHABLE
            and account.mask is not None
            and account.mask[-4:] == file_account.last4
        ]
        if len(found) == 1:
            matched.append((file_account, found[0]))
        else:
            skipped.append((file_account, "none" if not found else "several", len(found)))
    return Matches(tuple(matched), tuple(skipped))


def _day(value: date | str) -> date:
    return value if isinstance(value, date) else date.fromisoformat(value)


def plaid_begins(rows: Iterable[Mapping]) -> date | None:
    """The first day of Plaid's history for an account: the earliest `posted_on` among its
    rows with no `import_id` and `pending` 0, or None when it has none (10.20)."""
    days = [
        _day(row["posted_on"])
        for row in rows
        if row["import_id"] is None and not row["pending"]
    ]
    return min(days) if days else None


def to_add(entries: Iterable[Entry], begins: date | None, known_ids: Set[str]) -> Added:
    """The entries a file adds to one account (10.20, 10.21, 10.22).

    `known_ids` are the ids already stored for the account, as stored (`ofx:` + the file's
    id). A transaction on or after `begins` is left to Plaid; one already stored, or listed
    twice in the file, is a repeat; one with no amount that could be read is counted and
    skipped. The amount is kept as the file gives it: money out is negative, as the app
    keeps it for bank and card accounts alike."""
    seen = set(known_ids)
    chosen: list[Entry] = []
    repeats = unreadable = after_plaid = 0
    for entry in entries:
        if begins is not None and entry.posted_on >= begins:
            after_plaid += 1
        elif source_id(entry) in seen:
            repeats += 1
        elif entry.amount_minor is None:
            unreadable += 1
        else:
            seen.add(source_id(entry))
            chosen.append(entry)
    chosen.sort(key=lambda entry: entry.posted_on)  # stable: the file's order within a day
    return Added(tuple(chosen), repeats, unreadable, after_plaid)


def balance_check(file_minor: int | None, kind: str, worked_minor: int | None) -> Check:
    """Compare the file's balance with the app's for the same day, a card's turned to this
    app's sign first (10.23).

    A file writes a card's balance as a bank does, negative when money is owed. The app keeps
    what is owed as a positive figure, so a card's balance is turned over first."""
    if file_minor is None or worked_minor is None:
        return Check("unknown", None)
    in_app_sign = -file_minor if kind in CARD_KINDS else file_minor
    if in_app_sign == worked_minor:
        return Check("agrees", None)
    return Check("off", in_app_sign - worked_minor)
