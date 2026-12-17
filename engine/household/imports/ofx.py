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

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from household.imports import INVESTMENTS_ONLY, NOT_OFX, ImportProblem
from household.money import minor_digits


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


_ENTITIES = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'"}
_ENTITY = re.compile(r"&(amp|lt|gt|quot|apos);")
_TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9_.]*)>([^<]*)")
_OFX_START = re.compile(r"<OFX>", re.IGNORECASE)


class _Node:
    """One tag: a value (it has text) or a group (it has children)."""

    def __init__(self, tag: str, text: str = "") -> None:
        self.tag = tag
        self.text = text
        self.children: list[_Node] = []

    def child(self, tag: str) -> _Node | None:
        return next((node for node in self.children if node.tag == tag), None)

    def value(self, tag: str) -> str | None:
        node = self.child(tag)
        return node.text if node is not None and node.text else None

    def find_all(self, tag: str) -> list[_Node]:
        found = [self] if self.tag == tag else []
        for node in self.children:
            found.extend(node.find_all(tag))
        return found


def _decode(data: bytes) -> str:
    """The file's text, in the encoding its header names (UTF-8, else Windows-1252)."""
    head = data[:2000].decode("latin-1").upper()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    says_utf8 = "UTF-8" in head or "UTF8" in head
    says_1252 = "CHARSET:1252" in head or "WINDOWS-1252" in head or "ISO-8859-1" in head
    if says_1252 and not says_utf8:
        return data.decode("cp1252", errors="replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _unescape(text: str) -> str:
    # One pass, so "&amp;lt;" becomes "&lt;" and not "<". No other entity is expanded.
    return _ENTITY.sub(lambda match: _ENTITIES[match.group(1)], text).strip()


def _tree(text: str) -> _Node | None:
    """The tags from <OFX> on as a tree, or None when there is no <OFX>."""
    start = _OFX_START.search(text)
    if start is None:
        return None
    root = _Node("OFX")
    open_groups = [root]
    last_value: str | None = None  # a value's tag whose closing tag may come next
    for match in _TAG.finditer(text, start.end()):
        closing, tag, after = match.group(1), match.group(2).upper(), _unescape(match.group(3))
        if closing:
            if tag == last_value:  # OFX 2 closes each value; the value is already read
                last_value = None
                continue
            last_value = None
            for index in range(len(open_groups) - 1, 0, -1):
                if open_groups[index].tag == tag:
                    del open_groups[index:]  # closes this group and any left open inside it
                    break
            continue
        node = _Node(tag, after)
        open_groups[-1].children.append(node)
        if after:
            last_value = tag
        else:
            last_value = None
            open_groups.append(node)
    return root


def _day(text: str | None) -> date | None:
    """A date from the first 8 digits of an OFX date such as 20241218120000[-5:EST]."""
    if text is None or len(text) < 8 or not text[:8].isdigit():
        return None
    try:
        return date(int(text[:4]), int(text[4:6]), int(text[6:8]))
    except ValueError:
        return None


def _cents(text: str | None, currency: str) -> int | None:
    """An amount in whole minor units, never through a float; None when not a clean amount."""
    if text is None:
        return None
    written = text.strip().replace(" ", "")
    if "," in written and "." not in written:
        written = written.replace(",", ".")  # some banks write a comma for the decimal point
    else:
        written = written.replace(",", "")
    try:
        value = Decimal(written)
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    scaled = value.scaleb(minor_digits(currency))
    if scaled != scaled.to_integral_value():
        return None
    return int(scaled)


def _entry(node: _Node, currency: str) -> Entry | None:
    fitid = node.value("FITID")
    posted = _day(node.value("DTPOSTED"))
    if fitid is None or posted is None:
        return None  # a transaction with no id or no day cannot be kept
    payee = node.child("PAYEE")
    description = node.value("NAME") or (payee.value("NAME") if payee else None)
    return Entry(
        fitid=fitid,
        posted_on=posted,
        purchased_on=_day(node.value("DTUSER")),
        amount_minor=_cents(node.value("TRNAMT"), currency),
        description=description or node.value("MEMO") or "",
    )


def _account(node: _Node, kind: str) -> FileAccount | None:
    holder = node.child("BANKACCTFROM" if kind == "bank" else "CCACCTFROM")
    number = holder.value("ACCTID") if holder else None
    if number is None:
        return None
    currency = (node.value("CURDEF") or "USD").upper()
    if len(currency) != 3 or not currency.isalpha():
        currency = "USD"
    entries = []
    for transactions in node.find_all("STMTTRN"):
        entry = _entry(transactions, currency)
        if entry is not None:
            entries.append(entry)
    ledger = node.child("LEDGERBAL")
    return FileAccount(
        last4=number[-4:],
        kind=kind,
        currency=currency,
        entries=tuple(entries),
        balance_minor=_cents(ledger.value("BALAMT"), currency) if ledger else None,
        balance_on=_day(ledger.value("DTASOF")) if ledger else None,
    )


def read(data: bytes) -> Statement:
    """Read a file's bytes into the bank and card accounts it holds.

    Raises NotOfx when the bytes are not OFX or hold no statement, and InvestmentsOnly when
    the only accounts are investment accounts.
    """
    root = _tree(_decode(data))
    if root is None:
        raise NotOfx
    accounts = []
    for tag, kind in (("STMTRS", "bank"), ("CCSTMTRS", "card")):
        for node in root.find_all(tag):
            account = _account(node, kind)
            if account is not None:
                accounts.append(account)
    investments = len(root.find_all("INVSTMTRS"))
    if not accounts:
        raise InvestmentsOnly if investments else NotOfx
    return Statement(accounts=tuple(accounts), investment_accounts=investments)
