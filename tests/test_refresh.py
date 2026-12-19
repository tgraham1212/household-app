"""The refresh: what it reads, what it stores, and what it leaves alone.

Plaid is played by tests/plaid_double.py; nothing here reaches the real service.
"""

from datetime import date

import pytest
from household import backup
from household.cashflow import records
from household.connections import store as conn
from household.connections.refresh import LOCKED, UNREACHABLE, Refresher, refresh
from household.connections.store import ConnectionProblem
from plaid_double import bank, broker, card_and_mortgage, connected, count, spend
from protection_tools import PASSWORD

DAY = date(2027, 1, 10)
NEXT_DAY = date(2027, 1, 11)
NOW = "2027-01-10T15:00:00Z"
LATER = "2027-01-10T19:30:00Z"


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _rows(profile, sql: str, *values) -> list[dict]:
    with profile.read() as connection:
        return [dict(row) for row in connection.execute(sql, values)]


def _one(profile, sql: str, *values) -> dict:
    (row,) = _rows(profile, sql, *values)
    return row


def _account_id(profile, name: str) -> int:
    return _one(profile, "SELECT id FROM accounts WHERE name = ?", name)["id"]


# -- requirement 10.4 ------------------------------------------------------------


def test_refresh_reads_every_connection(store, home, double):
    connected(home, double, bank(), broker())

    result = refresh(home, store, DAY, NOW)

    assert result["stored"] is True and result["message"] == "All connections were read."
    assert [(one["institution"], one["ok"]) for one in result["connections"]] == [
        ("Example Brokerage", True), ("First Example Bank", True)
    ]
    # The bank: accounts, balances and transactions.
    accounts = _rows(home, "SELECT name, kind, currency, mask, official_name FROM accounts"
                           " ORDER BY name")
    assert [(a["name"], a["kind"]) for a in accounts] == [
        ("Brokerage", "investment"), ("Everyday Checking", "checking"),
        ("Rainy Day Savings", "savings"), ("Retirement", "investment"),
    ]
    assert accounts[1]["mask"] == "0001" and accounts[1]["official_name"]
    checking = _account_id(home, "Everyday Checking")
    assert _one(home, "SELECT * FROM balances WHERE account_id = ?", checking) == {
        "account_id": checking, "on_date": "2027-01-10", "current_minor": 152033,
        "available_minor": 149033, "limit_minor": None, "currency": "USD",
    }
    assert count(home, "balances") == 4
    spent = _one(home, "SELECT * FROM transactions WHERE source_id = 'b1-t1'")
    assert (spent["amount_minor"], spent["posted_on"], spent["pending"]) == (-1999, "2027-01-04", 0)
    assert (spent["merchant"], spent["category"]) == ("Maple Street Market", "GENERAL_MERCHANDISE")
    assert count(home, "transactions") == 3

    # The broker: accounts, balances, positions and investment activity.
    retirement = _account_id(home, "Retirement")
    positions = _rows(
        home,
        "SELECT securities.ticker, positions.* FROM positions JOIN securities"
        " ON securities.id = positions.security_id WHERE account_id = ? ORDER BY ticker",
        retirement,
    )
    assert [p["ticker"] for p in positions] == ["EXBND", "EXCSH", "EXIDX"]
    index = positions[2]
    assert (index["quantity"], index["price"], index["price_on"]) == (
        "123.4567", "200.01", "2027-01-08"
    )
    assert (index["value_minor"], index["cost_basis_minor"], index["on_date"]) == (
        2469257, 1800000, "2027-01-10"
    )
    assert count(home, "positions") == 5 and count(home, "securities") == 3
    activity = _rows(home, "SELECT * FROM investment_activity ORDER BY source_id")
    assert [(a["kind"], a["subkind"], a["amount_minor"]) for a in activity] == [
        ("buy", "buy", -50000), ("cash", "dividend", 1234), ("sell", "sell", 30300)
    ]
    assert activity[1]["security_id"] is None
    # The first read of activity asks for the 730 days before today.
    asked = [body for path, body in double.requests if path == "/investments/transactions/get"]
    assert (asked[0]["start_date"], asked[0]["end_date"]) == ("2025-01-10", "2027-01-10")
    # A bank is not asked for investments, nor a broker for card and loan details.
    assert double.paths().count("/investments/holdings/get") == 1
    assert "/liabilities/get" not in double.paths()


def test_every_refresh_reads_two_years_of_activity(store, home, double):
    (login,) = connected(home, double, broker())
    buy = login.activity[0]
    login.activity = [
        dict(buy, investment_transaction_id="k1-recent", date="2026-12-20"),
        dict(buy, investment_transaction_id="k1-edge", date="2025-01-10"),
    ]
    refresh(home, store, DAY, NOW)

    # Plaid adds an older buy after the first refresh; the next refresh reads it.
    login.activity.append(dict(buy, investment_transaction_id="k1-late", date="2025-06-01"))
    refresh(home, store, NEXT_DAY, LATER)

    asked = [body for path, body in double.requests if path == "/investments/transactions/get"]
    assert (asked[-1]["start_date"], asked[-1]["end_date"]) == ("2025-01-11", "2027-01-11")
    # The item dated 2025-01-10 was not asked for again, and is still held.
    held = _rows(home, "SELECT source_id FROM investment_activity ORDER BY on_date")
    assert [row["source_id"] for row in held] == ["k1-edge", "k1-late", "k1-recent"]


def test_a_card_and_a_mortgage(store, home, double):
    connected(home, double, card_and_mortgage())
    refresh(home, store, DAY, NOW)

    card = _one(home, "SELECT * FROM card_details")
    assert card["account_id"] == _account_id(home, "Rewards Card")
    assert (card["statement_balance_minor"], card["minimum_payment_minor"]) == (38810, 3500)
    assert (card["next_due_on"], card["purchase_rate"]) == ("2027-01-28", "21.24")
    loan = _one(home, "SELECT * FROM loan_details")
    assert loan["account_id"] == _account_id(home, "Home Loan")
    assert (loan["interest_rate"], loan["next_payment_on"]) == ("3.375", "2027-02-01")
    assert loan["next_payment_minor"] == 183055
    assert (loan["original_minor"], loan["term_months"]) == (33000000, 360)
    # What is owed is a positive figure, with the kind saying it is a debt.
    owed = _one(home, "SELECT kind, current_minor FROM accounts JOIN balances"
                      " ON balances.account_id = accounts.id WHERE name = 'Home Loan'")
    assert owed == {"kind": "loan", "current_minor": 25130012}
    assert "/investments/holdings/get" not in double.paths()


def test_a_part_an_institution_does_not_give_is_noted(store, home, double):
    (login,) = connected(home, double, broker())
    login.activity_not_ready = True
    result = refresh(home, store, DAY, NOW)
    (one,) = result["connections"]
    assert one["ok"] is True
    assert one["notes"] == [
        "Investment activity: not ready yet at Plaid; a later refresh will have it"
    ]
    assert count(home, "positions") == 5 and count(home, "investment_activity") == 0

    # History still arriving is said, and the bookmark picks up the rest next time.
    (slow,) = connected(home, double, bank())
    slow.history_complete = False
    result = refresh(home, store, DAY, NOW)
    assert "Older transactions are still arriving at Plaid; refresh again later" in (
        result["connections"][1]["notes"]
    )
    slow.history_complete = True
    slow.batch(added=[spend("b1-old", "b1-chk-0001", 5.0, "2025-03-01", "OLDER HISTORY")])
    login.activity_not_ready = False
    result = refresh(home, store, DAY, LATER)
    assert [one["notes"] for one in result["connections"]] == [[], []]
    assert count(home, "transactions") == 4 and count(home, "investment_activity") == 3

    # An institution that does not offer the part at all.
    login.refuse = {"/investments/holdings/get": "PRODUCTS_NOT_SUPPORTED"}
    result = refresh(home, store, NEXT_DAY, LATER)
    assert result["connections"][0]["notes"] == ["Positions: not given by this institution"]


# -- requirement 10.6 ------------------------------------------------------------


def test_one_failure_does_not_stop_the_rest(store, home, double):
    first, second, third = connected(
        home,
        double,
        bank("First Example Bank", "b1"),
        bank("Second Example Bank", "b2"),
        bank("Third Example Bank", "b3"),
    )
    refresh(home, store, DAY, NOW)
    assert count(home, "transactions") == 9

    for login, prefix in ((first, "b1"), (second, "b2"), (third, "b3")):
        login.batch(added=[spend(f"{prefix}-t9", f"{prefix}-chk-0001", 7.0, "2027-01-09", "NEW")])
        login.accounts[0]["balances"]["current"] = 99.0
    second.error = "INSTITUTION_DOWN"

    result = refresh(home, store, DAY, LATER)

    by_name = {one["institution"]: one for one in result["connections"]}
    assert by_name["First Example Bank"]["ok"] and by_name["Third Example Bank"]["ok"]
    assert by_name["Second Example Bank"] == {
        "institution": "Second Example Bank", "ok": False,
        "message": "Refused by Plaid (INSTITUTION_DOWN).", "notes": [],
    }
    assert result["message"] == "2 of 3 connections were read."
    assert result["stored"] is True
    # The other 2 are updated; the failing one keeps its earlier data and bookmark.
    assert count(home, "transactions", "source_id LIKE '%-t9'") == 2
    assert count(home, "transactions", "source_id = 'b2-t9'") == 0
    balances = _rows(home, "SELECT source_id, current_minor FROM accounts JOIN balances"
                           " ON balances.account_id = accounts.id"
                           " WHERE source_id LIKE '%-chk-0001' ORDER BY source_id")
    assert [b["current_minor"] for b in balances] == [9900, 152033, 9900]
    rows = {row["institution"]: row for row in conn.listed(home, DAY)}
    assert rows["Second Example Bank"]["refreshed_at"] == NOW
    assert rows["Second Example Bank"]["outcome"] == "refused"
    assert rows["First Example Bank"]["refreshed_at"] == LATER
    bookmark = _one(home, "SELECT transactions_bookmark FROM connections"
                          " WHERE institution = 'Second Example Bank'")
    assert bookmark["transactions_bookmark"] == "cursor-1"

    # When it answers again, nothing was lost.
    second.error = None
    refresh(home, store, DAY, LATER)
    assert count(home, "transactions") == 12

    # Plaid cannot be reached: the profile is unchanged and the app says so.
    before = home.path.read_bytes()
    copies = len(backup.copies(store, "home"))
    double.offline = True
    result = refresh(home, store, NEXT_DAY, "2027-01-11T09:00:00Z")
    assert result["message"] == UNREACHABLE == "Plaid could not be reached."
    assert result["stored"] is False
    assert [one["ok"] for one in result["connections"]] == [False, False, False]
    assert home.path.read_bytes() == before
    assert len(backup.copies(store, "home")) == copies
    double.offline = False

    # A login that gained a forbidden product is left unread; the rest are read.
    third.products.append("transfer")
    result = refresh(home, store, NEXT_DAY, "2027-01-11T09:05:00Z")
    by_name = {one["institution"]: one for one in result["connections"]}
    assert by_name["Third Example Bank"]["ok"] is False
    assert "transfer" in by_name["Third Example Bank"]["message"]
    assert by_name["First Example Bank"]["ok"] and by_name["Second Example Bank"]["ok"]
    assert count(home, "balances", "on_date = '2027-01-11'") == 4, "2 accounts each of 2 banks"


# -- requirement 10.7 ------------------------------------------------------------


def test_repeated_refresh_holds_each_record_once(store, home, double):
    bank_login, broker_login, card_login = connected(
        home, double, bank(), broker(), card_and_mortgage()
    )

    # The same data twice.
    refresh(home, store, DAY, NOW)
    counted = (count(home, "transactions"), count(home, "investment_activity"))
    assert counted == (4, 3)
    refresh(home, store, DAY, LATER)
    assert (count(home, "transactions"), count(home, "investment_activity")) == counted
    # Read from the very start again (a lost bookmark), still once each.
    with home.change() as connection:
        connection.execute("UPDATE connections SET transactions_bookmark = NULL")
    refresh(home, store, NEXT_DAY, LATER)
    assert (count(home, "transactions"), count(home, "investment_activity")) == counted
    assert count(home, "securities") == 3

    # A pending payment posts.
    card = "c1-crd-0005"
    card_login.batch(added=[spend("c1-p1", card, 23.1, "2027-01-11", "CAFE PENDING", pending=True)])
    refresh(home, store, NEXT_DAY, LATER)
    assert _one(home, "SELECT pending FROM transactions WHERE source_id = 'c1-p1'")["pending"] == 1
    card_login.batch(
        added=[spend("c1-p2", card, 24.6, "2027-01-12", "BLUE DOOR CAFE", replaces="c1-p1")],
        removed=["c1-p1"],
    )
    refresh(home, store, NEXT_DAY, LATER)
    cafe = _rows(home, "SELECT source_id, pending, amount_minor FROM transactions"
                       " WHERE description LIKE '%CAFE%'")
    assert cafe == [{"source_id": "c1-p2", "pending": 0, "amount_minor": -2460}]
    # The posted form alone, without Plaid's separate word that the pending one is gone.
    card_login.batch(added=[spend("c1-p3", card, 8.0, "2027-01-12", "TEA PENDING", pending=True)])
    refresh(home, store, NEXT_DAY, LATER)
    card_login.batch(added=[spend("c1-p4", card, 8.0, "2027-01-13", "TEA", replaces="c1-p3")])
    refresh(home, store, NEXT_DAY, LATER)
    assert count(home, "transactions", "description LIKE 'TEA%'") == 1

    # The institution withdraws a transaction.
    assert count(home, "transactions", "source_id = 'b1-t3'") == 1
    bank_login.batch(removed=["b1-t3"])
    result = refresh(home, store, NEXT_DAY, LATER)
    assert count(home, "transactions", "source_id = 'b1-t3'") == 0
    assert "1 withdrawn" in result["connections"][-1]["message"]

    # A changed transaction is changed in place.
    bank_login.batch(
        modified=[spend("b1-t1", "b1-chk-0001", 21.49, "2027-01-04", "MAPLE ST MARKET #12")]
    )
    refresh(home, store, NEXT_DAY, LATER)
    assert _rows(home, "SELECT amount_minor FROM transactions WHERE source_id = 'b1-t1'") == [
        {"amount_minor": -2149}
    ]

    # Activity that fell out of the window Plaid was asked for is kept.
    broker_login.activity = broker_login.activity[:1]
    refresh(home, store, NEXT_DAY, LATER)
    assert count(home, "investment_activity") == 3


# -- requirement 10.8 ------------------------------------------------------------


def test_balances_and_positions_keep_one_record_per_day(store, home, double):
    bank_login, broker_login = connected(home, double, bank(), broker())
    checking = bank_login.accounts[0]

    # Two refreshes on one day: one record, with the later figures.
    refresh(home, store, DAY, NOW)
    checking["balances"]["current"] = 1480.0
    broker_login.holdings[0]["quantity"] = 125.0
    broker_login.holdings[0]["institution_value"] = 25001.25
    del broker_login.holdings[2]  # a position sold in full
    refresh(home, store, DAY, LATER)
    account = _account_id(home, "Everyday Checking")
    assert _rows(home, "SELECT on_date, current_minor FROM balances WHERE account_id = ?",
                 account) == [{"on_date": "2027-01-10", "current_minor": 148000}]
    retirement = _account_id(home, "Retirement")
    held = _rows(home, "SELECT quantity, value_minor FROM positions WHERE account_id = ?"
                       " ORDER BY value_minor DESC", retirement)
    assert held == [
        {"quantity": "125", "value_minor": 2500125}, {"quantity": "50", "value_minor": 507500}
    ]
    assert count(home, "positions") == 4

    # Refreshes on two days: a record for each day.
    checking["balances"]["current"] = 1500.5
    refresh(home, store, NEXT_DAY, "2027-01-11T08:00:00Z")
    assert _rows(home, "SELECT on_date, current_minor FROM balances WHERE account_id = ?"
                       " ORDER BY on_date", account) == [
        {"on_date": "2027-01-10", "current_minor": 148000},
        {"on_date": "2027-01-11", "current_minor": 150050},
    ]
    assert count(home, "balances") == 8
    assert count(home, "positions", "on_date = '2027-01-10'") == 4
    assert count(home, "positions", "on_date = '2027-01-11'") == 4


# -- requirement 10.9 ------------------------------------------------------------


def test_values_not_given_stay_empty(store, home, double):
    (login,) = connected(home, double, broker())
    login.accounts[0]["balances"] = {"current": None, "available": None, "limit": None,
                                     "iso_currency_code": "USD"}
    login.holdings[1]["cost_basis"] = None
    login.securities[1]["ticker_symbol"] = None
    login.holdings[0]["institution_price_as_of"] = None

    refresh(home, store, DAY, NOW)

    # An account without a balance.
    retirement = _account_id(home, "Retirement")
    balance = _one(home, "SELECT * FROM balances WHERE account_id = ?", retirement)
    assert balance["current_minor"] is None and balance["available_minor"] is None
    assert count(home, "balances", "current_minor = 0") == 0
    # A position without a cost basis keeps its value.
    bond = _one(home, "SELECT positions.*, securities.ticker, securities.name FROM positions"
                      " JOIN securities ON securities.id = positions.security_id"
                      " WHERE securities.name = 'Example Bond Fund'")
    assert bond["value_minor"] == 507500 and bond["cost_basis_minor"] is None
    assert bond["ticker"] is None
    assert count(home, "positions", "price_on IS NULL") == 1
    assert count(home, "positions", "cost_basis_minor = 0") == 0


# -- requirement 10.10 -----------------------------------------------------------


def test_owner_kind_is_kept(store, home, double):
    (login,) = connected(home, double, broker())
    refresh(home, store, DAY, NOW)
    retirement, brokerage = _account_id(home, "Retirement"), _account_id(home, "Brokerage")
    with home.change() as connection:
        connection.execute(
            "UPDATE accounts SET kind = 'investment', kind_set_by_owner = 1 WHERE id = ?",
            (retirement,),
        )

    # The institution's label changes for both accounts.
    for account in login.accounts:
        account["type"], account["subtype"] = "other", "stock plan"
    refresh(home, store, DAY, LATER)

    kept = _one(home, "SELECT kind, reported_type, reported_subtype FROM accounts WHERE id = ?",
                retirement)
    assert kept == {"kind": "investment", "reported_type": "other",
                    "reported_subtype": "stock plan"}
    # The owner has set nothing for the other: it takes the reported kind.
    followed = _one(home, "SELECT kind, reported_subtype FROM accounts WHERE id = ?", brokerage)
    assert followed == {"kind": "other", "reported_subtype": "stock plan"}


# -- requirement 11.7 ------------------------------------------------------------


def test_owner_category_is_kept(store, home, double):
    bank_login, card_login = connected(home, double, bank(), card_and_mortgage())
    refresh(home, store, DAY, NOW)
    dining = _one(home, "SELECT id FROM categories WHERE name = 'Dining out'")["id"]
    groceries = _one(home, "SELECT id FROM categories WHERE name = 'Groceries'")["id"]
    market = _one(home, "SELECT id FROM transactions WHERE source_id = 'b1-t1'")["id"]
    records.set_transaction_category(home, market, dining, False, DAY)
    records.match_label(home, "FOOD_AND_DRINK_RESTAURANT", groceries)
    records.mark_vendor(home, "Blue Door Cafe", "one_time", DAY)

    # A changed transaction is read again, with a new description.
    bank_login.batch(
        modified=[spend("b1-t1", "b1-chk-0001", 21.49, "2027-01-04", "MAPLE ST MARKET #12")]
    )
    refresh(home, store, NEXT_DAY, LATER)
    kept = _one(home, "SELECT description, owner_category_id FROM transactions WHERE id = ?",
                market)
    assert kept == {"description": "MAPLE ST MARKET #12", "owner_category_id": dining}

    # A pending transaction the owner changed posts.
    card = "c1-crd-0005"
    card_login.batch(added=[spend("c1-p1", card, 23.1, "2027-01-11", "CAFE PENDING", pending=True)])
    refresh(home, store, NEXT_DAY, LATER)
    pending = _one(home, "SELECT id FROM transactions WHERE source_id = 'c1-p1'")["id"]
    records.set_transaction_category(home, pending, dining, False, NEXT_DAY)
    card_login.batch(
        added=[spend("c1-p2", card, 24.6, "2027-01-12", "BLUE DOOR CAFE", replaces="c1-p1")],
        removed=["c1-p1"],
    )
    refresh(home, store, NEXT_DAY, LATER)
    posted = _rows(home, "SELECT source_id, pending, owner_category_id FROM transactions"
                         " WHERE description LIKE '%CAFE%'")
    assert posted == [{"source_id": "c1-p2", "pending": 0, "owner_category_id": dining}]

    # The owner's other choices are untouched.
    assert _one(home, "SELECT category_id FROM label_matches"
                      " WHERE label = 'FOOD_AND_DRINK_RESTAURANT'") == {"category_id": groceries}
    assert count(home, "vendor_repeats", "decision = 'one_time'") == 1


# -- the background worker -------------------------------------------------------


def test_one_refresh_at_a_time(store, home, double):
    connected(home, double, bank())
    held = []
    refresher = Refresher(store, today=lambda: DAY, now=lambda: NOW, run=held.append)
    assert refresher.state() == {"state": "idle"}

    refresher.start(home)
    assert refresher.state() == {"state": "running", "institution": None}
    with pytest.raises(ConnectionProblem, match="already running") as busy:
        refresher.start(home)
    assert busy.value.kind == "busy"
    assert len(held) == 1

    held[0]()
    state = refresher.state()
    assert state["state"] == "finished"
    assert state["result"]["stored"] is True and state["result"]["at"] == NOW
    assert count(home, "transactions") == 3

    # Finished, so another may start.
    refresher.start(home)
    held[1]()
    assert refresher.state()["result"]["message"] == "Everything is up to date."
    refresher.forget()
    assert refresher.state() == {"state": "idle"}


def test_closing_the_profile_mid_refresh_leaves_the_file_unchanged(store, double):
    profile, _ = store.create("home", PASSWORD)
    connected(profile, double, bank("First Example Bank", "b1"), bank("Second Example Bank", "b2"))
    before = profile.path.read_bytes()
    seen = []

    refresher = Refresher(store, today=lambda: DAY, now=lambda: NOW, run=lambda work: work())
    real_set = refresher._set

    def watch(**state):
        real_set(**state)
        seen.append(state.get("institution"))
        if state.get("institution") == "Second Example Bank":
            profile.close()  # the PC locks while the second institution is being read

    refresher._set = watch
    refresher.start(profile)

    assert seen[:2] == ["First Example Bank", "Second Example Bank"]
    assert refresher.state() == {
        "state": "finished",
        "result": {"stored": False, "connections": [], "message": LOCKED},
    }
    assert profile.path.read_bytes() == before
    assert backup.copies(store, "home") == []
    reopened = store.open("home", PASSWORD)
    assert count(reopened, "accounts") == 0
    reopened.close()


# -- requirement 10.5 ------------------------------------------------------------

VIEWS = ("/api/status", "/api/accounts", "/api/holdings", "/api/connections")


def test_plaid_is_contacted_only_on_request(started, store, double):
    import time

    from conftest import enter
    from household import launcher
    from protection_tools import sign_in

    profile, _ = store.create("home", PASSWORD)
    connected(
        profile,
        double,
        bank("First Example Bank", "b1"),
        bank("Second Example Bank", "b2"),
        broker("Example Brokerage", "k1"),
        broker("Other Example Brokerage", "k2"),
        card_and_mortgage(),
    )
    profile.close()
    store.create("empty", PASSWORD)[0].close()
    double.requests.clear()

    def finished() -> None:
        deadline = time.monotonic() + 20
        while client.get("/api/connections").json()["refresh"]["state"] != "finished":
            assert time.monotonic() < deadline, "the refresh did not finish"
            time.sleep(0.05)

    # Starting the app and signing in to a profile with no connections sends nothing.
    launcher.main(["--no-browser", "--port", "8399"])
    engine = started["app"]
    client = enter(engine)
    assert client.get("/api/profiles").status_code == 200
    assert sign_in(client, "empty").status_code == 200
    for path in VIEWS:
        assert client.get(path).status_code == 200
    assert double.requests == []
    assert started["opened"] == [], "and no browser was opened"

    # Signing in to a profile with 5 connections: requests are sent until the refresh it
    # started ends (requirement 10.30), and none after.
    assert sign_in(client, "home").status_code == 200
    finished()
    sent = double.paths()
    assert sent.count("/item/get") == 5 and sent.count("/accounts/get") == 5
    assert set(sent) == {
        "/item/get", "/accounts/get", "/transactions/sync", "/investments/holdings/get",
        "/investments/transactions/get", "/liabilities/get",
    }, "every request sent outside the PC is a read"
    assert double.linking_requests() == []
    for path in VIEWS:
        assert client.get(path).status_code == 200
    accounts = client.get("/api/accounts").json()["accounts"]
    assert len(accounts) == 10
    assert client.get(f"/api/accounts/{accounts[0]['id']}/transactions").status_code == 200
    time.sleep(0.2)
    assert double.paths() == sent, "nothing is sent after the sign-in's refresh ends"

    # The owner asks for a refresh: requests are sent until it ends, and none after.
    assert client.post("/api/connections/refresh").status_code == 202
    finished()
    asked = double.paths()
    assert len(asked) > len(sent) and set(asked) == set(sent)
    for path in VIEWS:
        assert client.get(path).status_code == 200
    time.sleep(0.2)
    assert double.paths() == asked, "nothing is sent after the refresh ends"


# Planned by the refresh-on-sign-in change (#35); each is written when it is built.
PLANNED = "planned in openspec/changes/refresh-on-sign-in, written when it is built"


# -- requirement 10.29 -----------------------------------------------------------


def _kept_rows(profile) -> int:
    return count(profile, "last_refresh")


def test_last_result_is_kept(store, double):
    from household.connections.refresh import kept_result

    profile, _ = store.create("home", PASSWORD)
    _, second = connected(
        profile, double, bank("First Example Bank", "b1"), bank("Second Example Bank", "b2")
    )
    second.error = "INSTITUTION_DOWN"
    times = iter([NOW, LATER, "2027-01-10T21:00:00Z", "2027-01-10T22:00:00Z"])
    refresher = Refresher(
        store, today=lambda: DAY, now=lambda: next(times), run=lambda work: work()
    )

    refresher.start(profile)
    first = refresher.state()["result"]
    assert first["message"] == "1 of 2 connections were read." and first["at"] == NOW
    assert [one["ok"] for one in first["connections"]] == [True, False]

    # Locked and signed in to again: the same result comes back from the profile.
    profile.close()
    profile = store.open("home", PASSWORD)
    assert kept_result(profile) == first

    # Only the latest is kept.
    second.error = None
    refresher.start(profile)
    latest = refresher.state()["result"]
    assert latest["at"] == LATER and latest["message"] == "All connections were read."
    assert kept_result(profile) == latest and _kept_rows(profile) == 1

    # Plaid cannot be reached: kept too, as it is worth reading later.
    double.offline = True
    refresher.start(profile)
    offline = refresher.state()["result"]
    assert offline["message"] == UNREACHABLE and kept_result(profile) == offline
    double.offline = False

    # A refresh stopped by locking leaves the result before it.
    real_set = refresher._set

    def lock_midway(**state):
        real_set(**state)
        if state.get("institution") == "Second Example Bank":
            profile.close()

    refresher._set = lock_midway
    refresher.start(profile)
    assert refresher.state()["result"]["message"] == LOCKED
    profile = store.open("home", PASSWORD)
    assert kept_result(profile) == offline
    profile.close()


def test_a_profile_with_no_connections_keeps_its_result(store):
    from household.connections.refresh import kept_result

    profile, _ = store.create("empty", PASSWORD)
    assert kept_result(profile) is None
    refresher = Refresher(store, today=lambda: DAY, now=lambda: NOW, run=lambda work: work())
    refresher.start(profile)
    assert kept_result(profile) == {
        "at": NOW, "stored": False, "connections": [],
        "message": "There are no connections to refresh.",
    }
    profile.close()


# -- requirement 10.30 -----------------------------------------------------------


def test_refresh_starts_at_sign_in(store, double):
    from conftest import enter
    from household.api import create_app
    from protection_tools import OTHER_PASSWORD, sign_in

    held = []
    engine = create_app(
        store=store,
        refresher=Refresher(store, today=lambda: DAY, now=lambda: NOW, run=held.append),
    )
    profile, recovery_key = store.create("home", PASSWORD)
    connected(profile, double, bank(), broker())
    profile.close()
    store.create("empty", PASSWORD)[0].close()
    client = enter(engine)

    def refresh_state():
        return client.get("/api/connections").json()["refresh"]

    try:
        # A profile with no connections starts none, and nothing is sent.
        double.requests.clear()
        assert sign_in(client, "empty").status_code == 200
        assert held == [] and refresh_state() == {"state": "idle"}
        assert double.requests == []

        # Signing in to one with connections starts a refresh of it at once.
        assert sign_in(client, "home").status_code == 200
        assert len(held) == 1
        assert refresh_state() == {"state": "running", "institution": None}
        held.pop()()
        assert refresh_state()["state"] == "finished"

        # Unlocking starts another.
        assert client.delete("/api/profiles/open").status_code == 200
        assert sign_in(client, "home").status_code == 200
        assert len(held) == 1

        # Locked while that one is still under way and unlocked at once: the new refresh
        # waits for the old one to end, then starts.
        assert client.delete("/api/profiles/open").status_code == 200
        assert sign_in(client, "home").status_code == 200
        assert len(held) == 1, "it waits for the refresh still running"
        held.pop()()  # the old one ends: its profile was locked
        assert len(held) == 1, "then the new one starts"
        held.pop()()
        ended = refresh_state()
        assert ended["state"] == "finished" and ended["result"]["message"] != LOCKED

        # A new password, set with the recovery key, opens the profile and starts one too.
        assert client.delete("/api/profiles/open").status_code == 200
        answer = client.post(
            "/api/profiles/home/password",
            json={"new_password": OTHER_PASSWORD, "recovery_key": recovery_key},
        )
        assert answer.status_code == 200
        assert len(held) == 1
        held.pop()()
    finally:
        engine.state.sign_in.lock()
