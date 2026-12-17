"""Statement import: reading a file, matching its accounts, adding days (requirements 10.18 on)."""

from datetime import date

from household.imports.ofx import read
from ofx_samples import Account, Row, ofx1, ofx2

CHECKING = Account(
    number="000123454410",
    kind="CHECKING",
    rows=[
        Row("T-1", date(2024, 12, 18), "-45.10", name="MAPLE STREET MARKET #12"),
        Row("T-2", date(2024, 12, 20), "2850.00", name="BRIGHTWATER DESIGN PAYROLL"),
        Row("T-3", date(2024, 12, 23), "-12.00", name="Corner Café & Bakery"),
    ],
    balance="4812.33",
    balance_on=date(2026, 12, 15),
)
CARD = Account(
    number="9999888877702",
    kind="CREDITCARD",
    rows=[Row("C-1", date(2025, 1, 4), "-19.99", name="STREAMLINE TV")],
    balance="-640.12",
    balance_on=date(2026, 12, 15),
)


def test_reads_both_forms():
    """10.18: an OFX 1 file, the same in OFX 2, and a checking account with a card."""
    old = read(ofx1([CHECKING]))
    assert [account.last4 for account in old.accounts] == ["4410"]
    got = [(e.posted_on, e.description, e.amount_minor) for e in old.accounts[0].entries]
    assert got == [
        (date(2024, 12, 18), "MAPLE STREET MARKET #12", -4510),
        (date(2024, 12, 20), "BRIGHTWATER DESIGN PAYROLL", 285000),
        (date(2024, 12, 23), "Corner Café & Bakery", -1200),
    ]

    assert read(ofx2([CHECKING])) == old

    both = read(ofx1([CHECKING, CARD]))
    assert [(a.last4, a.kind, len(a.entries)) for a in both.accounts] == [
        ("4410", "bank", 3),
        ("7702", "card", 1),
    ]
    assert read(ofx2([CHECKING, CARD])) == both
