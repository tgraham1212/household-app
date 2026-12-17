"""The builder of invented OFX files the statement import's tests use (tests/ofx_samples.py)."""

from datetime import date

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
BROKERAGE = Account(number="55512217", kind="INVESTMENT", rows=[])


def test_ofx1_is_sgml_with_its_header():
    data = ofx1([CHECKING, CARD, BROKERAGE])
    text = data.decode("cp1252")

    assert text.startswith("OFXHEADER:100\r\nDATA:OFXSGML\r\n")
    assert "CHARSET:1252" in text
    # Values have no closing tag; groups do.
    assert "<TRNAMT>-45.10\r\n" in text
    assert "</TRNAMT>" not in text
    assert text.count("<STMTTRN>") == text.count("</STMTTRN>") == 4
    # The three kinds of statement, each with what was given.
    assert "<STMTRS>" in text and "<ACCTID>000123454410" in text
    assert "<CCSTMTRS>" in text and "<ACCTID>9999888877702" in text
    assert "<INVSTMTRS>" in text and "<ACCTID>55512217" in text
    assert "<BALAMT>4812.33" in text and "<DTASOF>20261215" in text
    # Text is written in the file's own encoding, with & and < written as entities.
    assert "Corner Café &amp; Bakery" in text
    assert "é".encode("cp1252") in data


def test_ofx2_is_xml_with_its_header():
    data = ofx2([CHECKING])
    text = data.decode("utf-8")

    assert text.startswith('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n')
    assert '<?OFX OFXHEADER="200" VERSION="220"' in text
    # Every value has its closing tag.
    assert "<TRNAMT>-45.10</TRNAMT>" in text
    assert text.count("<TRNAMT>") == text.count("</TRNAMT>") == 3
    assert "<NAME>Corner Café &amp; Bakery</NAME>" in text
    assert text.rstrip().endswith("</OFX>")


def test_rows_without_an_amount_or_a_name():
    data = ofx1([Account("4410", "CHECKING", [Row("T-9", date(2025, 2, 1), None, memo="ADJ")])])
    text = data.decode("cp1252")

    assert "<TRNAMT>" not in text
    assert "<NAME>" not in text
    assert "<MEMO>ADJ" in text
