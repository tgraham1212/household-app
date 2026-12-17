"""Invented OFX files for the statement import's tests, built in code.

A real bank's file ends in .ofx or .qfx, and the project never holds one: those endings are
git-ignored (requirement 2.2). So the tests write the files they need here, as the bytes a
bank would give, in either form banks use:

- `ofx1`: OFX 1, a text header of KEY:VALUE lines, then tags where a value has no closing
  tag. Written in Windows-1252, as its header says.
- `ofx2`: OFX 2, which is XML: an XML header, an OFX header, and every value closed.

Every account number, name and amount here is invented. A test that needs a file shape
these do not write adds an option or a function; what they already write stays the same.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

# The day the invented bank made the file.
MADE_ON = date(2026, 12, 15)


@dataclass(frozen=True)
class Row:
    """One transaction (an STMTTRN)."""

    fitid: str
    posted_on: date
    amount: str | None  # as the bank writes it, e.g. "-45.10"; None leaves TRNAMT out
    name: str | None = None
    memo: str | None = None
    purchased_on: date | None = None  # DTUSER


@dataclass(frozen=True)
class Account:
    """One account's statement. `kind` is CHECKING, SAVINGS, MONEYMRKT, CREDITLINE,
    CREDITCARD or INVESTMENT."""

    number: str
    kind: str
    rows: list[Row] = field(default_factory=list)
    balance: str | None = None  # LEDGERBAL's BALAMT as written; None leaves LEDGERBAL out
    balance_on: date | None = None
    currency: str = "USD"


def _when(day: date) -> str:
    return f"{day:%Y%m%d}120000[-5:EST]"


def _text(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class _Writer:
    """Writes tags one per line; `closed` says whether values get closing tags (OFX 2)."""

    def __init__(self, closed: bool) -> None:
        self.closed = closed
        self.lines: list[str] = []

    def open(self, tag: str) -> None:
        self.lines.append(f"<{tag}>")

    def close(self, tag: str) -> None:
        self.lines.append(f"</{tag}>")

    def value(self, tag: str, value: str | None) -> None:
        if value is None:
            return
        end = f"</{tag}>" if self.closed else ""
        self.lines.append(f"<{tag}>{_text(value)}{end}")


def _status(out: _Writer) -> None:
    out.open("STATUS")
    out.value("CODE", "0")
    out.value("SEVERITY", "INFO")
    out.close("STATUS")


def _transactions(out: _Writer, account: Account) -> None:
    days = [row.posted_on for row in account.rows] or [MADE_ON]
    out.open("BANKTRANLIST")
    out.value("DTSTART", _when(min(days)))
    out.value("DTEND", _when(MADE_ON))
    for row in account.rows:
        out.open("STMTTRN")
        if row.amount is None:
            kind = "OTHER"
        else:
            kind = "DEBIT" if row.amount.startswith("-") else "CREDIT"
        out.value("TRNTYPE", kind)
        out.value("DTPOSTED", _when(row.posted_on))
        out.value("DTUSER", _when(row.purchased_on) if row.purchased_on else None)
        out.value("TRNAMT", row.amount)
        out.value("FITID", row.fitid)
        out.value("NAME", row.name)
        out.value("MEMO", row.memo)
        out.close("STMTTRN")
    out.close("BANKTRANLIST")
    if account.balance is not None:
        out.open("LEDGERBAL")
        out.value("BALAMT", account.balance)
        out.value("DTASOF", _when(account.balance_on or MADE_ON))
        out.close("LEDGERBAL")


def _bank(out: _Writer, account: Account) -> None:
    out.open("STMTTRNRS")
    out.value("TRNUID", "1")
    _status(out)
    out.open("STMTRS")
    out.value("CURDEF", account.currency)
    out.open("BANKACCTFROM")
    out.value("BANKID", "000000000")
    out.value("ACCTID", account.number)
    out.value("ACCTTYPE", account.kind)
    out.close("BANKACCTFROM")
    _transactions(out, account)
    out.close("STMTRS")
    out.close("STMTTRNRS")


def _card(out: _Writer, account: Account) -> None:
    out.open("CCSTMTTRNRS")
    out.value("TRNUID", "1")
    _status(out)
    out.open("CCSTMTRS")
    out.value("CURDEF", account.currency)
    out.open("CCACCTFROM")
    out.value("ACCTID", account.number)
    out.close("CCACCTFROM")
    _transactions(out, account)
    out.close("CCSTMTRS")
    out.close("CCSTMTTRNRS")


def _investment(out: _Writer, account: Account) -> None:
    out.open("INVSTMTTRNRS")
    out.value("TRNUID", "1")
    _status(out)
    out.open("INVSTMTRS")
    out.value("DTASOF", _when(MADE_ON))
    out.value("CURDEF", account.currency)
    out.open("INVACCTFROM")
    out.value("BROKERID", "brokerage.example")
    out.value("ACCTID", account.number)
    out.close("INVACCTFROM")
    out.close("INVSTMTRS")
    out.close("INVSTMTTRNRS")


def _body(accounts: list[Account], closed: bool) -> list[str]:
    out = _Writer(closed)
    out.open("OFX")
    out.open("SIGNONMSGSRSV1")
    out.open("SONRS")
    _status(out)
    out.value("DTSERVER", _when(MADE_ON))
    out.value("LANGUAGE", "ENG")
    out.close("SONRS")
    out.close("SIGNONMSGSRSV1")
    groups = [
        ("BANKMSGSRSV1", _bank, lambda a: a.kind not in ("CREDITCARD", "INVESTMENT")),
        ("CREDITCARDMSGSRSV1", _card, lambda a: a.kind == "CREDITCARD"),
        ("INVSTMTMSGSRSV1", _investment, lambda a: a.kind == "INVESTMENT"),
    ]
    for group, write, belongs in groups:
        chosen = [account for account in accounts if belongs(account)]
        if not chosen:
            continue
        out.open(group)
        for account in chosen:
            write(out, account)
        out.close(group)
    out.close("OFX")
    return out.lines


def ofx1(accounts: list[Account]) -> bytes:
    """An OFX 1 file holding `accounts`, as the bytes a bank gives."""
    header = [
        "OFXHEADER:100",
        "DATA:OFXSGML",
        "VERSION:102",
        "SECURITY:NONE",
        "ENCODING:USASCII",
        "CHARSET:1252",
        "COMPRESSION:NONE",
        "OLDFILEUID:NONE",
        "NEWFILEUID:NONE",
        "",
    ]
    return "\r\n".join([*header, *_body(accounts, closed=False), ""]).encode("cp1252")


def ofx2(accounts: list[Account]) -> bytes:
    """An OFX 2 (XML) file holding `accounts`, as the bytes a bank gives."""
    header = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        '<?OFX OFXHEADER="200" VERSION="220" SECURITY="NONE" OLDFILEUID="NONE"'
        ' NEWFILEUID="NONE"?>',
    ]
    return "\n".join([*header, *_body(accounts, closed=True), ""]).encode("utf-8")
