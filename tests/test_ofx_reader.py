"""Reading a bank's OFX file (engine/household/imports/ofx.py; requirement 10.18).

Every file here is invented and built in code by tests/ofx_samples.py.
"""

from datetime import date

import pytest
from household.imports import INVESTMENTS_ONLY, NOT_OFX
from household.imports.ofx import InvestmentsOnly, NotOfx, read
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


def _one(rows, **options):
    account = Account("000123454410", "CHECKING", rows, **options)
    return read(ofx1([account])).accounts[0]


def test_both_forms_give_the_same_statement():
    assert read(ofx1([CHECKING, CARD])) == read(ofx2([CHECKING, CARD]))


def test_an_account_has_its_last_4_digits_kind_currency_and_balance():
    statement = read(ofx1([CHECKING, CARD]))
    bank, card = statement.accounts
    assert (bank.last4, bank.kind, bank.currency) == ("4410", "bank", "USD")
    assert (bank.balance_minor, bank.balance_on) == (481233, date(2026, 12, 15))
    assert (card.last4, card.kind) == ("7702", "card")
    assert card.balance_minor == -64012


def test_a_transaction_has_its_id_day_amount_and_description():
    first = read(ofx2([CHECKING])).accounts[0].entries[0]
    assert first.fitid == "T-1"
    assert first.posted_on == date(2024, 12, 18)
    assert first.amount_minor == -4510
    assert first.description == "MAPLE STREET MARKET #12"
    assert first.purchased_on is None


def test_amounts_are_whole_cents_with_their_sign():
    entries = read(ofx1([CHECKING])).accounts[0].entries
    assert [entry.amount_minor for entry in entries] == [-4510, 285000, -1200]


def test_amounts_never_lose_a_cent_to_rounding():
    account = _one([Row("A", date(2025, 1, 1), "-0.07"), Row("B", date(2025, 1, 1), "1234.56")])
    assert [entry.amount_minor for entry in account.entries] == [-7, 123456]


def test_an_amount_with_a_comma_for_its_decimal_point_is_read():
    assert _one([Row("A", date(2025, 1, 1), "-45,10")]).entries[0].amount_minor == -4510


def test_an_amount_with_a_thousands_comma_is_read_and_never_shrunk():
    rows = [Row("A", date(2025, 1, 1), "-1,234.56"), Row("B", date(2025, 1, 1), "2,850.00"),
            Row("C", date(2025, 1, 1), "1,234")]
    # "1,234" could be either; it is left unreadable (counted and skipped), never $1.23.
    assert [e.amount_minor for e in _one(rows).entries] == [-123456, 285000, None]


def test_a_missing_amount_is_left_as_none():
    assert _one([Row("A", date(2025, 1, 1), None, memo="ADJ")]).entries[0].amount_minor is None


def test_an_amount_that_is_not_a_number_is_left_as_none():
    for written in ("abc", "NaN", "Infinity", "1.005"):
        assert _one([Row("A", date(2025, 1, 1), written)]).entries[0].amount_minor is None


def test_a_windows_1252_description_is_read_correctly():
    data = ofx1([CHECKING])
    assert "Café".encode("cp1252") in data
    assert read(data).accounts[0].entries[2].description == "Corner Café & Bakery"


def test_a_utf_8_description_is_read_correctly():
    data = ofx2([CHECKING])
    assert "Café".encode() in data
    assert read(data).accounts[0].entries[2].description == "Corner Café & Bakery"


def test_a_file_with_no_encoding_in_its_header_is_tried_as_utf_8_then_windows_1252():
    as_utf8 = ofx2([CHECKING]).replace(b' encoding="UTF-8"', b"")
    assert read(as_utf8).accounts[0].entries[2].description == "Corner Café & Bakery"
    as_1252 = ofx1([CHECKING]).replace(b"CHARSET:1252\r\n", b"")
    assert read(as_1252).accounts[0].entries[2].description == "Corner Café & Bakery"


def test_ofx_2_values_with_and_without_a_closing_tag_are_both_read():
    data = ofx2([CHECKING])
    text = data.decode().replace("</TRNAMT>", "").replace("</FITID>", "")
    assert text != data.decode()
    assert read(text.encode()) == read(data)


def test_the_five_standard_entities_are_decoded_and_no_others():
    row = Row("A", date(2025, 1, 1), "-1.00", name="X")
    text = ofx2([Account("000123454410", "CHECKING", [row])]).decode()
    text = text.replace(
        "<NAME>X</NAME>",
        "<NAME>&lt;A&gt; &amp; &quot;B&quot; &apos;C&apos; &amp;lt; &copy; &#65;</NAME>",
    )
    entry = read(text.encode()).accounts[0].entries[0]
    assert entry.description == "<A> & \"B\" 'C' &lt; &copy; &#65;"


def test_a_file_that_names_an_outside_address_is_read_without_following_it():
    header = '<!DOCTYPE OFX SYSTEM "http://invalid.example/ofx.dtd" [<!ENTITY xxe SYSTEM "file:///c:/x">]>\n'
    text = ofx2([CHECKING]).decode().replace("<OFX>", header + "<OFX>", 1)
    text = text.replace("MAPLE STREET MARKET #12", "&xxe;")
    entry = read(text.encode()).accounts[0].entries[0]
    assert entry.description == "&xxe;"


def test_an_address_in_the_header_is_never_kept():
    text = ofx1([CHECKING]).decode("cp1252").replace(
        "NEWFILEUID:NONE", "NEWFILEUID:NONE\r\nURL:https://bank.example/secret-token"
    )
    statement = read(text.encode("cp1252"))
    assert "secret-token" not in repr(statement)
    assert len(statement.accounts[0].entries) == 3


def test_only_the_last_4_digits_of_the_account_number_are_kept():
    statement = read(ofx1([CHECKING, CARD]))
    assert "000123454410" not in repr(statement)
    assert "9999888877702" not in repr(statement)


def test_a_masked_account_number_gives_its_last_4_digits():
    masked = Account("XXXXXXXX4410", "CHECKING", [])
    assert read(ofx1([masked])).accounts[0].last4 == "4410"
    starred = Account("****4410", "CHECKING", [])
    assert read(ofx2([starred])).accounts[0].last4 == "4410"


def test_the_description_is_the_name_else_the_payee_else_the_memo():
    both = _one([Row("A", date(2025, 1, 1), "-1.00", name="THE NAME", memo="THE MEMO")])
    assert both.entries[0].description == "THE NAME"
    memo_only = _one([Row("B", date(2025, 1, 1), "-1.00", memo="THE MEMO")])
    assert memo_only.entries[0].description == "THE MEMO"
    nothing = _one([Row("C", date(2025, 1, 1), "-1.00")])
    assert nothing.entries[0].description == ""
    text = ofx1([Account("000123454410", "CHECKING", [Row("D", date(2025, 1, 1), "-1.00")])])
    text = text.decode("cp1252").replace(
        "<FITID>D\r\n", "<FITID>D\r\n<PAYEE>\r\n<NAME>THE PAYEE\r\n</PAYEE>\r\n"
    )
    assert read(text.encode("cp1252")).accounts[0].entries[0].description == "THE PAYEE"


def test_a_day_is_read_from_the_first_8_digits():
    row = Row("A", date(2025, 3, 9), "-1.00", purchased_on=date(2025, 3, 7))
    entry = _one([row]).entries[0]
    assert (entry.posted_on, entry.purchased_on) == (date(2025, 3, 9), date(2025, 3, 7))


def test_an_account_without_a_balance_has_none():
    account = _one([Row("A", date(2025, 1, 1), "-1.00")])
    assert (account.balance_minor, account.balance_on) == (None, None)


def test_a_file_with_an_investment_account_too_counts_it_and_reads_the_rest():
    statement = read(ofx1([CHECKING, BROKERAGE]))
    assert len(statement.accounts) == 1
    assert statement.investment_accounts == 1


def test_a_file_with_only_investment_accounts_is_refused():
    for data in (ofx1([BROKERAGE]), ofx2([BROKERAGE])):
        with pytest.raises(InvestmentsOnly) as caught:
            read(data)
        assert str(caught.value) == INVESTMENTS_ONLY
        assert caught.value.kind == "invalid"


def test_a_file_that_is_not_ofx_is_refused():
    not_ofx = [
        b"",
        b"date,amount,description\n2025-01-01,-4.50,Coffee\n",
        b"\x89PNG\r\n\x1a\n\x00\x00",
        b"%PDF-1.7 not a statement",
        b"<html><body>Sign in</body></html>",
        b"<OFX><SIGNONMSGSRSV1></SIGNONMSGSRSV1></OFX>",
    ]
    for data in not_ofx:
        with pytest.raises(NotOfx) as caught:
            read(data)
        assert str(caught.value) == NOT_OFX
        assert caught.value.kind == "invalid"


def test_a_file_cut_short_still_gives_what_was_whole_or_is_refused():
    data = ofx1([CHECKING])
    cut = data[: data.index(b"<ACCTID>")]
    with pytest.raises(NotOfx):
        read(cut)
    assert len(read(data[: data.index(b"<LEDGERBAL>")]).accounts[0].entries) == 3
