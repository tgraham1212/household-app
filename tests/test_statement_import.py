"""Older history from a bank's file: reading it, what an import adds, the balance check, the list of
imports and removing one (requirements 10.18 to 10.24, and 9.4's two new scenarios).

Everything here is invented. The first test runs piece A's reader on files built in code;
the rest hand the import ready-made `Statement` values, either straight to Calc 20 or
through a stand-in for `household.imports.ofx.read`.
"""

import base64
import time
from datetime import date

import pytest
from conftest import enter
from household import net
from household.calculations import imported
from household.calculations.imported import OwnAccount
from household.imports import NOTHING_NEW, ImportProblem, history, no_match, ofx
from household.imports.ofx import Entry, FileAccount, Statement
from household.protection import SaveFailed
from ofx_samples import Account, Row, ofx1, ofx2
from protection_tools import PASSWORD, sign_in

TODAY = date(2026, 12, 17)


# -- invented values ------------------------------------------------------------


def entry(fitid, posted, amount, description="Corner Market"):
    return Entry(fitid, date.fromisoformat(posted), None, amount, description)


def file_account(last4, entries, balance=None, balance_on="2026-12-15", kind="bank"):
    return FileAccount(
        last4=last4,
        kind=kind,
        currency="USD",
        entries=tuple(entries),
        balance_minor=balance,
        balance_on=date.fromisoformat(balance_on) if balance is not None else None,
    )


def statement(*accounts):
    return Statement(accounts=tuple(accounts), investment_accounts=0)


def own(account_id, mask, kind="checking", name=None):
    return OwnAccount(account_id, name or f"Account {account_id}", kind, mask)


# -- reading a file (piece A's reader) ------------------------------------------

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
    old = ofx.read(ofx1([CHECKING]))
    assert [account.last4 for account in old.accounts] == ["4410"]
    got = [(e.posted_on, e.description, e.amount_minor) for e in old.accounts[0].entries]
    assert got == [
        (date(2024, 12, 18), "MAPLE STREET MARKET #12", -4510),
        (date(2024, 12, 20), "BRIGHTWATER DESIGN PAYROLL", 285000),
        (date(2024, 12, 23), "Corner Café & Bakery", -1200),
    ]

    assert ofx.read(ofx2([CHECKING])) == old

    both = ofx.read(ofx1([CHECKING, CARD]))
    assert [(a.last4, a.kind, len(a.entries)) for a in both.accounts] == [
        ("4410", "bank", 3),
        ("7702", "card", 1),
    ]
    assert ofx.read(ofx2([CHECKING, CARD])) == both


# -- Calc 20 on its own ---------------------------------------------------------


def test_accounts_matched_by_last_digits():
    mine = [own(1, "4410"), own(2, "7702", "credit_card"), own(3, "5555"), own(4, "5555")]
    # One account matches.
    found = imported.match([file_account("4410", [])], mine)
    assert [(f.last4, o.id) for f, o in found.matched] == [("4410", 1)]
    assert found.skipped == ()
    # One account in the file matches none of the owner's: it is named and skipped.
    found = imported.match([file_account("4410", []), file_account("7731", [])], mine)
    assert [o.id for _, o in found.matched] == [1]
    assert [(f.last4, why, count) for f, why, count in found.skipped] == [("7731", "none", 0)]
    # Two accounts share the last 4 digits: skipped, with how many matched.
    found = imported.match([file_account("5555", [])], mine)
    assert found.matched == ()
    assert [(f.last4, why, count) for f, why, count in found.skipped] == [("5555", "several", 2)]
    # A card matches a card; an investment account, a loan and an account with no digits
    # never match.
    others = [
        own(5, "9001", "investment"),
        own(6, "9001", "loan"),
        own(7, None),
        own(8, "9002", "savings"),
    ]
    found = imported.match([file_account("9001", []), file_account("9002", [])], others)
    assert [o.id for _, o in found.matched] == [8]
    assert [(f.last4, why) for f, why, _ in found.skipped] == [("9001", "none")]
    # Plaid gives 4 digits, but a longer mask still matches by its last 4.
    other = imported.match([file_account("4410", [])], [own(9, "004410")])
    assert [o.id for _, o in other.matched] == [9]


def test_only_days_before_plaid():
    rows = [
        {"posted_on": "2026-10-16", "import_id": None, "pending": 0},
        {"posted_on": "2026-11-01", "import_id": None, "pending": 0},
        # Not Plaid's first day: pending, or an earlier import's.
        {"posted_on": "2026-10-01", "import_id": None, "pending": 1},
        {"posted_on": "2026-01-01", "import_id": 3, "pending": 0},
    ]
    assert imported.plaid_begins(rows) == date(2026, 10, 16)
    assert imported.plaid_begins([]) is None
    assert imported.plaid_begins(rows[2:]) is None

    # The file covers 2024-12-18 to 2026-12-15: the days from 2026-10-16 on are left out.
    entries = [
        entry("a", "2024-12-18", -100),
        entry("b", "2026-10-15", -200),
        entry("c", "2026-10-16", -300),
        entry("d", "2026-12-15", -400),
    ]
    added = imported.to_add(entries, date(2026, 10, 16), set())
    assert [e.fitid for e in added.entries] == ["a", "b"]
    assert added.after_plaid == 2
    # An account with nothing from Plaid gets every transaction, oldest first.
    added = imported.to_add(reversed(entries), None, set())
    assert [e.fitid for e in added.entries] == ["a", "b", "c", "d"]
    assert added.after_plaid == 0


def test_amounts():
    entries = [
        entry("a", "2026-01-02", -4510),
        entry("b", "2026-01-03", 285000),
        entry("c", "2026-01-04", None),
    ]
    added = imported.to_add(entries, None, set())
    # Stored as the file gives them: money out negative, in positive.
    assert [e.amount_minor for e in added.entries] == [-4510, 285000]
    # One whose amount cannot be read is skipped and counted.
    assert added.unreadable == 1


def test_balance_check():
    # A checking account's balance is the file's as given.
    assert imported.balance_check(481233, "checking", 481233) == imported.Check("agrees", None)
    assert imported.balance_check(481233, "checking", 479993) == imported.Check("off", 1240)
    assert imported.balance_check(479993, "checking", 481233) == imported.Check("off", -1240)
    # A card's file balance is turned to what is owed, so a file's -250.00 is 250.00 owed.
    assert imported.balance_check(-25000, "credit_card", 25000) == imported.Check("agrees", None)
    assert imported.balance_check(-25000, "card", 25000) == imported.Check("agrees", None)
    assert imported.balance_check(-25000, "credit_card", 23760) == imported.Check("off", 1240)
    # A bank that writes the card's balance as owed (positive) shows as off by twice it.
    assert imported.balance_check(25000, "credit_card", 25000) == imported.Check("off", -50000)
    # No balance in the file, or none the app can work out.
    assert imported.balance_check(None, "checking", 100) == imported.Check("unknown", None)
    assert imported.balance_check(100, "checking", None) == imported.Check("unknown", None)


# -- an invented profile --------------------------------------------------------


@pytest.fixture
def home(store):
    """`home`, open, holding Everyday Checking (4410), Rewards Card (7702) and Store Card
    (3381), with transactions from Plaid for the first two and none for the third."""
    profile, _ = store.create("home", PASSWORD)
    with profile.change() as connection:
        connection.execute("INSERT INTO connections (id, login_id, institution)"
                           " VALUES (1, 'login-1', 'Bank A')")
        for account_id, name, kind, mask in [
            (1, "Everyday Checking", "checking", "4410"),
            (2, "Rewards Card", "credit_card", "7702"),
            (3, "Store Card", "credit_card", "3381"),
            (4, "Brokerage", "investment", "4410"),
        ]:
            connection.execute(
                "INSERT INTO accounts (id, name, kind, currency, connection_id, source_id, mask)"
                " VALUES (?, ?, ?, 'USD', 1, ?, ?)",
                (account_id, name, kind, f"acct-{account_id}", mask),
            )
        # Plaid's history for checking begins 2026-10-16; the card's, 2026-11-20.
        for account_id, day, amount in [(1, "2026-10-16", -1000), (1, "2026-12-01", -2000),
                                        (2, "2026-11-20", -3000)]:
            connection.execute(
                "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
                " currency, source_id) VALUES (?, ?, 'Plaid row', ?, 'USD', ?)",
                (account_id, day, amount, f"plaid-{account_id}-{day}"),
            )
        # What the app knows of each balance: the day after the file's, and the day of it.
        connection.execute("INSERT INTO balances (account_id, on_date, current_minor, currency)"
                           " VALUES (1, '2026-12-16', 479993, 'USD')")
        connection.execute("INSERT INTO balances (account_id, on_date, current_minor, currency)"
                           " VALUES (2, '2026-12-16', 25000, 'USD')")
    yield profile
    profile.close()


def read_as(monkeypatch, *accounts):
    """Stand in for piece A's reader: whatever bytes come, this statement is read."""
    monkeypatch.setattr(ofx, "read", lambda data: statement(*accounts))


def rows(profile, where="1 = 1", params=()):
    with profile.read() as connection:
        return [dict(r) for r in connection.execute(
            f"SELECT * FROM transactions WHERE {where} ORDER BY posted_on, id",  # noqa: S608
            params)]


def import_it(store, home, monkeypatch, *accounts, today=TODAY):
    read_as(monkeypatch, *accounts)
    return history.import_file(home, b"anything", today, store)


def checking_file(balance=None):
    return file_account(
        "4410",
        [
            entry("c1", "2026-10-14", -4510, "CORNER MARKET 0042"),
            entry("c2", "2026-10-15", 285000, "Payroll"),
            entry("c3", "2026-10-16", -999, "On Plaid's first day"),
        ],
        balance=balance,
    )


def test_amounts_stored_in_the_profile(store, home, monkeypatch):
    # A purchase and a paycheck on a checking account; a charge and a payment on a card.
    charges = [entry("k1", "2026-11-01", -1999), entry("k2", "2026-11-02", 50000)]
    card = file_account("7702", charges,
                        kind="card")
    import_it(store, home, monkeypatch, checking_file(), card)
    stored = rows(home, "import_id IS NOT NULL")
    assert [(r["account_id"], r["amount_minor"], r["currency"]) for r in stored] == [
        (1, -4510, "USD"), (1, 285000, "USD"), (2, -1999, "USD"), (2, 50000, "USD")]
    first = stored[0]
    assert first["source_id"] == "ofx:c1"
    assert first["description"] == "CORNER MARKET 0042"
    assert first["posted_on"] == "2026-10-14"
    assert first["pending"] == 0
    # A row from Plaid has no import.
    assert all(r["import_id"] is None for r in rows(home, "source_id LIKE 'plaid-%'"))


def test_imported_once(store, home, monkeypatch):
    many = [entry(f"f{n}", "2026-09-01", -100 - n) for n in range(30)]
    first = import_it(store, home, monkeypatch, file_account("4410", many))
    assert first["accounts"][0]["added"] == 30
    assert first["accounts"][0]["repeats"] == 0

    # The same file again: nothing added, every transaction a repeat, and no new import.
    again = import_it(store, home, monkeypatch, file_account("4410", many))
    assert again["accounts"][0]["added"] == 0
    assert again["accounts"][0]["repeats"] == 30
    assert again["accounts"][0]["first_day"] is None
    assert len(rows(home, "import_id IS NOT NULL")) == 30
    with home.read() as connection:
        assert connection.execute("SELECT COUNT(*) FROM imports").fetchone()[0] == 1

    # A longer file later: the same transactions and 6 older ones; only the 6 are added.
    older = [entry(f"o{n}", "2026-08-01", -50 - n) for n in range(6)]
    later = import_it(store, home, monkeypatch, file_account("4410", [*older, *many]))
    assert later["accounts"][0]["added"] == 6
    assert later["accounts"][0]["repeats"] == 30
    assert len(rows(home, "import_id IS NOT NULL")) == 36

    # A file with the same id twice holds it once.
    twice = [entry("t1", "2026-07-01", -10), entry("t1", "2026-07-01", -10)]
    result = import_it(store, home, monkeypatch, file_account("4410", twice))
    assert result["accounts"][0]["added"] == 1
    assert result["accounts"][0]["repeats"] == 1


def test_matching_and_days_through_an_import(store, home, monkeypatch):
    result = import_it(
        store, home, monkeypatch,
        checking_file(),
        file_account("7731", [entry("z", "2020-01-01", -1)]),
        # The store card has nothing from Plaid, so every row in the file is added.
        file_account("3381", [entry("s1", "2026-12-10", -500)], kind="card"),
    )
    by_name = {a["name"]: a for a in result["accounts"]}
    assert by_name["Everyday Checking"]["added"] == 2  # the 16 Oct row is Plaid's day
    assert by_name["Everyday Checking"]["first_day"] == "2026-10-14"
    assert by_name["Everyday Checking"]["last_day"] == "2026-10-15"
    assert by_name["Store Card"]["added"] == 1
    assert result["skipped"] == [{"mask": "7731", "reason": "none", "matches": 0}]
    # The investment account ending 4410 is never the match.
    assert rows(home, "account_id = 4") == []


def test_unreadable_amount_is_skipped_and_counted(store, home, monkeypatch):
    result = import_it(store, home, monkeypatch, file_account(
        "4410", [entry("u1", "2026-01-01", None), entry("u2", "2026-01-02", -100)]))
    assert result["accounts"][0]["added"] == 1
    assert result["accounts"][0]["unreadable"] == 1


def test_balance_check_through_an_import(store, home, monkeypatch):
    # The app works the checking balance back to 2026-12-15 from 479993 (16 Dec) through the
    # Plaid rows after the 15th (none), so it is 479993 there.
    result = import_it(store, home, monkeypatch,
                       checking_file(balance=481233),
                       file_account("7702", [entry("k1", "2026-01-01", -100)],
                                    balance=-25000, kind="card"))
    by_name = {a["name"]: a for a in result["accounts"]}
    assert by_name["Everyday Checking"]["balance"] == {
        "state": "off", "off_minor": 1240, "on": "2026-12-15"}
    assert by_name["Rewards Card"]["balance"] == {
        "state": "agrees", "off_minor": None, "on": "2026-12-15"}
    # Both figures are kept with the import, the card's in the app's sign.
    with home.read() as connection:
        saved = {r["account_id"]: dict(r) for r in connection.execute("SELECT * FROM imports")}
    assert (saved[1]["balance_on"], saved[1]["file_minor"], saved[1]["worked_minor"]) == (
        "2026-12-15", 481233, 479993)
    assert (saved[2]["file_minor"], saved[2]["worked_minor"]) == (25000, 25000)

    # No balance in the file: the check says it could not be made, and the import still adds.
    result = import_it(store, home, monkeypatch,
                       file_account("4410", [entry("n1", "2026-01-05", -5)]))
    assert result["accounts"][0]["balance"] == {"state": "unknown", "off_minor": None, "on": None}
    assert result["accounts"][0]["added"] == 1


def test_list_and_remove(store, home, monkeypatch):
    import_it(store, home, monkeypatch,
              file_account("4410", [entry("a", "2024-12-18", -100),
                                    entry("b", "2026-10-15", -200)]),
              file_account("7702", [entry("k", "2025-01-01", -300)], kind="card"))
    listed = history.history(home, TODAY)
    accounts = {a["name"]: a for a in listed["accounts"]}
    # Only bank and card accounts are listed.
    assert set(accounts) == {"Everyday Checking", "Rewards Card", "Store Card"}
    checking = accounts["Everyday Checking"]
    assert checking["institution"] == "Bank A"
    assert checking["mask"] == "4410"
    assert checking["kind"] == "checking"
    assert (checking["plaid_from"], checking["plaid_to"]) == ("2026-10-16", "2026-12-01")
    assert checking["begins_on"] == "2024-12-18"
    (one,) = checking["imports"]
    assert (one["first_day"], one["last_day"], one["transactions"], one["imported_on"]) == (
        "2024-12-18", "2026-10-15", 2, "2026-12-17")
    # One file, two accounts: two imports, one for each.
    (card,) = accounts["Rewards Card"]["imports"]
    assert card["id"] != one["id"]
    assert accounts["Store Card"]["imports"] == []
    assert accounts["Store Card"]["plaid_from"] is None
    assert accounts["Store Card"]["begins_on"] is None
    # The scale: the earlier of the earliest month held and 24 months before this month.
    assert (listed["from_month"], listed["to_month"]) == ("2024-12", "2026-12")

    # The owner changes the category of one imported row, then removes that import.
    with home.change() as connection:
        connection.execute("UPDATE transactions SET owner_category_id ="
                           " (SELECT MIN(id) FROM categories)"
                           " WHERE source_id = 'ofx:a'")
    before_plaid = rows(home, "import_id IS NULL")
    history.remove(home, one["id"], store)
    assert rows(home, "account_id = 1 AND import_id IS NOT NULL") == []
    assert rows(home, "source_id IN ('ofx:a', 'ofx:b')") == []
    assert rows(home, "import_id IS NULL") == before_plaid
    # The other account's import is untouched, and can be removed alone.
    assert len(rows(home, "account_id = 2 AND import_id IS NOT NULL")) == 1
    after = {a["name"]: a for a in history.history(home, TODAY)["accounts"]}
    assert after["Everyday Checking"]["imports"] == []
    assert len(after["Rewards Card"]["imports"]) == 1
    # An import that is not there is refused.
    with pytest.raises(ImportProblem) as refused:
        history.remove(home, one["id"], store)
    assert refused.value.kind == "missing"


def test_safety_copy_before_import(store, home, monkeypatch):
    def copies():
        folder = store.data_dir / "safety-copies" / "home"
        return sorted(folder.glob("*.household")) if folder.exists() else []

    assert copies() == []
    file_before = store.path("home").read_bytes()
    import_it(store, home, monkeypatch, checking_file(),
              file_account("7702", [entry("k", "2025-01-01", -300)], kind="card"))
    # One copy for the whole import, holding the profile as it was before it.
    (copy,) = copies()
    assert copy.read_bytes() == file_before
    assert store.path("home").read_bytes() != file_before

    # A removal makes one too, of the profile as it was before the removal.
    file_before = store.path("home").read_bytes()
    (first, *_) = history.history(home, TODAY)["accounts"][0]["imports"]
    history.remove(home, first["id"], store)
    assert len(copies()) == 2
    assert copies()[-1].read_bytes() == file_before

    # An import refused for having nothing to add makes none.
    with pytest.raises(ImportProblem):
        import_it(store, home, monkeypatch, file_account("4410", [entry("late", "2026-12-10", -1)]))
    assert len(copies()) == 2

    # If the copy cannot be made, nothing is imported.
    def cannot(stored):
        raise SaveFailed("The safety folder cannot be written to.")

    monkeypatch.setattr(store, "before_bulk_rewrite", cannot)
    file_before = store.path("home").read_bytes()
    count = len(rows(home))
    with pytest.raises(SaveFailed):
        import_it(store, home, monkeypatch, file_account("4410", [entry("x", "2025-05-05", -1)]))
    assert len(rows(home)) == count
    assert store.path("home").read_bytes() == file_before
    with home.read() as connection:
        assert connection.execute("SELECT COUNT(*) FROM imports").fetchone()[0] == 1


def test_categories_counted_for_an_import(store, home, monkeypatch):
    # Until a vendor has a usual category (piece C), every imported row waits to be sorted.
    result = import_it(store, home, monkeypatch, checking_file())
    assert result["accounts"][0]["usual_category"] == 0
    assert result["accounts"][0]["to_sort"] == 2


# -- the three requests ---------------------------------------------------------


@pytest.fixture
def client(app, store, home, monkeypatch):
    home.close()
    web = enter(app)
    assert sign_in(web, "home").status_code == 200
    return web


def post(client, monkeypatch, *accounts, raw="eA=="):
    read_as(monkeypatch, *accounts)
    return client.post("/api/accounts/history/imports", json={"file": raw})


def test_requests_answer_every_field(client, monkeypatch):
    shown = client.get("/api/accounts/history")
    assert shown.status_code == 200
    body = shown.json()
    assert set(body) == {"from_month", "to_month", "accounts"}
    assert set(body["accounts"][0]) == {
        "id", "name", "institution", "mask", "kind", "plaid_from", "plaid_to", "imports",
        "begins_on"}

    sent = post(client, monkeypatch, checking_file(balance=481233))
    assert sent.status_code == 200
    result = sent.json()
    assert set(result) == {"accounts", "skipped"}
    assert set(result["accounts"][0]) == {
        "account_id", "name", "mask", "added", "repeats", "unreadable", "usual_category",
        "to_sort", "first_day", "last_day", "balance"}
    assert set(result["accounts"][0]["balance"]) == {"state", "off_minor", "on"}
    assert result["accounts"][0]["balance"]["off_minor"] == 1240  # whole minor units

    listed = client.get("/api/accounts/history").json()
    (made,) = listed["accounts"][0]["imports"]
    assert set(made) == {"id", "first_day", "last_day", "transactions", "imported_on"}
    removed = client.delete(f"/api/accounts/history/imports/{made['id']}")
    assert removed.status_code == 204
    assert client.get("/api/accounts/history").json()["accounts"][0]["imports"] == []
    assert client.delete(f"/api/accounts/history/imports/{made['id']}").status_code == 404


def test_requests_refuse_with_their_messages(client, monkeypatch):
    # 10.19: no account in the file matches.
    none = post(client, monkeypatch, file_account("7731", []), file_account("8842", []))
    assert none.status_code == 422
    assert none.json()["detail"] == no_match(["7731", "8842"])
    assert none.json()["detail"].startswith("No account in this file matches yours. It holds")
    # 10.20: nothing older than Plaid's history.
    late = post(client, monkeypatch, file_account("4410", [entry("l", "2026-12-10", -1)]))
    assert late.status_code == 422
    assert late.json()["detail"] == NOTHING_NEW
    # 10.18: the reader's refusals come through with their messages.
    def not_ofx(data):
        raise ofx.NotOfx()

    monkeypatch.setattr(ofx, "read", not_ofx)
    bad = client.post("/api/accounts/history/imports", json={"file": "eA=="})
    assert bad.status_code == 422
    assert bad.json()["detail"].startswith("This is not an OFX file.")
    # Nothing was added by any refusal.
    assert client.get("/api/accounts/history").json()["accounts"][0]["imports"] == []


def test_body_over_20_mb_is_refused(client):
    big = base64.b64encode(b"x" * 15_100_000).decode()
    assert len(big) > 20_000_000
    refused = client.post("/api/accounts/history/imports", json={"file": big})
    assert refused.status_code == 413
    assert refused.json()["detail"].startswith("This file is larger than 15 MB")


# -- the whole way through: real files, the request, the profile (wave 3) ---------------


def _held(folder):
    """Every file under a folder with its bytes."""
    files = [path for path in folder.rglob("*") if path.is_file()]
    return {path.relative_to(folder): path.read_bytes() for path in files}


def _every_value(profile):
    """Every value in every table of the open profile."""
    with profile.read() as connection:
        tables = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'")]
        for table in tables:
            for row in connection.execute(f'SELECT * FROM "{table}"'):  # noqa: S608
                yield from tuple(row)


def test_files_go_through_the_request(app, store, home):
    """OFX 1 and OFX 2 files, sent as the screen sends them, land in the profile through
    piece A's reader, and imported rows take their vendor's usual category."""
    with home.change() as connection:
        groceries = connection.execute(
            "SELECT id FROM categories WHERE name = 'Groceries'").fetchone()[0]
        for day in ("2026-10-20", "2026-11-03"):
            connection.execute(
                "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
                " currency, source_id, owner_category_id)"
                " VALUES (1, ?, 'MAPLE STREET MARKET #12', -2500, 'USD', ?, ?)",
                (day, f"plaid-maple-{day}", groceries),
            )
    home.close()
    web = enter(app)
    assert sign_in(web, "home").status_code == 200

    def send(data):
        return web.post("/api/accounts/history/imports",
                        json={"file": base64.b64encode(data).decode()})

    first = send(ofx1([CHECKING]))
    assert first.status_code == 200, first.text
    (checking,) = first.json()["accounts"]
    assert (checking["mask"], checking["added"], checking["repeats"]) == ("4410", 3, 0)
    # The market has a usual category from Plaid's rows; the payroll and the café do not.
    assert (checking["usual_category"], checking["to_sort"]) == (1, 2)
    assert (checking["first_day"], checking["last_day"]) == ("2024-12-18", "2024-12-23")

    # The same days again in the other form, now with the card: only the card's day is new.
    second = send(ofx2([CHECKING, CARD]))
    assert second.status_code == 200, second.text
    found = {a["mask"]: (a["added"], a["repeats"]) for a in second.json()["accounts"]}
    assert found == {"4410": (0, 3), "7702": (1, 0)}

    listed = web.get("/api/accounts/history").json()
    begins = {a["mask"]: a["begins_on"] for a in listed["accounts"]}
    assert begins["4410"] == "2024-12-18" and begins["7702"] == "2025-01-04"


def test_file_not_kept(store, home):
    """2.19: after an import the profile holds the transactions, but no copy of the file
    and no full account number; no file anywhere holds the file's text."""
    data = ofx1([CHECKING, CARD])
    result = history.import_file(home, data, TODAY, store)
    assert sum(a["added"] for a in result["accounts"]) == 4

    values = [v for v in _every_value(home) if isinstance(v, str | bytes)]
    as_text = [v.decode("latin-1") if isinstance(v, bytes) else v for v in values]
    for full_number in (CHECKING.number, CARD.number):
        assert not any(full_number in v for v in as_text), "a full account number was kept"
    for part_of_the_file in ("OFXHEADER", "<OFX>", "<STMTTRN>", "<BANKACCTFROM>"):
        assert not any(part_of_the_file in v for v in as_text), "the file's text was kept"
    with home.read() as connection:
        masks = {row[0] for row in connection.execute("SELECT mask FROM accounts")}
        kept = [row[0] for row in connection.execute(
            "SELECT source_id FROM transactions WHERE import_id IS NOT NULL ORDER BY id")]
    assert masks == {"4410", "7702", "3381"}
    assert kept and all(one.startswith(imported.SOURCE_PREFIX) for one in kept)

    # Nothing on disk under the test's folders holds the file or a piece of it.
    for path, held in _held(store.data_dir.parent).items():
        assert data not in held and b"OFXHEADER" not in held, f"{path} holds the file"


def _refresh_finished(client) -> None:
    deadline = time.monotonic() + 20
    while client.get("/api/connections").json()["refresh"]["state"] != "finished":
        assert time.monotonic() < deadline, "the refresh started at sign-in did not finish"
        time.sleep(0.05)


def test_import_stays_local(app, store, home, data_dir, monkeypatch):
    """10.26: an import contacts nothing outside the PC and writes no file but the profile
    and its safety copy."""
    tried = []

    def refuse(request, timeout):
        tried.append(request.full_url)
        raise AssertionError(f"The import tried to contact {request.full_url}.")

    monkeypatch.setattr(net, "send", refuse)
    monkeypatch.setattr(net, "open_stream", refuse)
    home.close()
    web = enter(app)
    assert sign_in(web, "home").status_code == 200
    # Signing in starts a refresh (10.30), which saves its result. Let it finish first: this
    # test is about the import alone.
    _refresh_finished(web)
    tried.clear()
    before = _held(data_dir)

    sent = web.post("/api/accounts/history/imports",
                    json={"file": base64.b64encode(ofx2([CHECKING, CARD])).decode()})
    assert sent.status_code == 200, sent.text
    after = _held(data_dir)

    changed = {path for path in set(before) | set(after) if before.get(path) != after.get(path)}
    copies = {path for path in changed if path.parts[0] == "safety-copies"}
    assert len(copies) == 1, "one safety copy was made"
    profile_files = changed - copies
    assert len(profile_files) == 1 and all(path in before for path in profile_files), (
        f"files other than the profile and its safety copy changed: {sorted(profile_files)}")
    assert tried == []
