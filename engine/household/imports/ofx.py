"""Reading a bank's OFX file (design Decision 3 of change statement-import; requirement 10.18).

Banks give an account's history as OFX in one of two forms: OFX 1, whose values have no
closing tag, and OFX 2, which is XML. One small tag reader reads both. It is not an XML
parser: it expands no entity beyond the five standard ones and follows no reference to
anything outside the file. It is given the file's bytes, never a path, and reads the text
encoding from the file's header.

Only what the app keeps is taken from the file: for each bank or card account, the last 4
digits of its number, its currency, its transactions and its closing balance. The full
account number is never kept (requirement 2.19).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from household.imports import INVESTMENTS_ONLY, NOT_OFX, ImportProblem


@dataclass(frozen=True)
class Entry:
    """One transaction in the file (an STMTTRN)."""

    fitid: str  # the file's own id for it
    posted_on: date  # DTPOSTED, its first 8 digits
    purchased_on: date | None  # DTUSER
    amount_minor: int | None  # TRNAMT in whole cents, sign as given; None if unreadable
    description: str  # NAME, else PAYEE's NAME, else MEMO; empty when none


@dataclass(frozen=True)
class FileAccount:
    """One bank (STMTRS) or card (CCSTMTRS) account in the file."""

    last4: str  # the last 4 digits of ACCTID; the rest is not kept
    kind: str  # "bank" or "card"
    currency: str  # CURDEF
    entries: tuple[Entry, ...]
    balance_minor: int | None  # LEDGERBAL's BALAMT in whole cents, sign as given
    balance_on: date | None  # LEDGERBAL's DTASOF


@dataclass(frozen=True)
class Statement:
    """Everything the app reads from one file."""

    accounts: tuple[FileAccount, ...]
    investment_accounts: int  # investment accounts (INVSTMTRS) seen and not read


class NotOfx(ImportProblem):
    """The file is not OFX, or holds no statement at all."""

    def __init__(self) -> None:
        super().__init__("invalid", NOT_OFX)


class InvestmentsOnly(ImportProblem):
    """The file holds investment accounts and no bank or card account."""

    def __init__(self) -> None:
        super().__init__("invalid", INVESTMENTS_ONLY)


def read(data: bytes) -> Statement:
    """Read a file's bytes. Built by piece A."""
    raise ImportProblem("not_built", "Reading an OFX file is not built yet.")
