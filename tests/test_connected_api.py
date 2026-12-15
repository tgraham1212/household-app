"""The engine's requests for accounts, holdings and connections (design Decision 10).

Plaid is played by tests/plaid_double.py. The refresh and the wait for Plaid's page run
on the spot here instead of in the background, so each request can be checked at once.
"""

from datetime import date

import pytest
from conftest import enter
from household import demo, secrets
from household.api import create_app
from household.connections.linking import Linking
from household.connections.refresh import Refresher
from plaid_double import bank, broker, card_and_mortgage, hold, spend
from protection_tools import PASSWORD, make_profile, sign_in

DAY = date(2027, 1, 10)
NOW = "2027-01-10T15:00:00Z"

REQUESTS = [
    ("get", "/api/accounts"),
    ("put", "/api/accounts/1/kind"),
    ("put", "/api/accounts/1/investment-type"),
    ("get", "/api/accounts/1/transactions"),
    ("get", "/api/transactions"),
    ("get", "/api/holdings"),
    ("get", "/api/connections"),
    ("post", "/api/connections/take-over"),
    ("post", "/api/connections"),
    ("post", "/api/connections/1/renewal"),
    ("post", "/api/connections/refresh"),
]


@pytest.fixture
def engine(store, double):
    """The engine with the stand-in for Plaid, a browser that only records, and no waiting."""
    pages: list[str] = []
    engine = create_app(
        store=store,
        refresher=Refresher(store, today=lambda: DAY, now=lambda: NOW, run=lambda work: work()),
        linking=Linking(
            open_browser=pages.append,
            wait=lambda seconds: double.finish_link(bank("Fourth Example Bank", "b4")),
            run=lambda work: work(),
        ),
        today=lambda: DAY,
    )
    engine.state.pages = pages
    yield engine
    engine.state.sign_in.lock()


@pytest.fixture
def home(engine, store, double):
    """Signed in to `home`, with three institutions held on this PC and not yet taken over."""
    make_profile(store, "home")
    hold(double, bank(), broker(), card_and_mortgage())
    client = enter(engine)
    assert sign_in(client, "home").status_code == 200
    return client


def _refreshed(client):
    assert client.post("/api/connections/take-over").status_code == 200
    assert client.post("/api/connections/refresh").status_code == 202
    return client


def test_every_request_needs_an_open_profile(engine, store, double):
    make_profile(store, "home")
    client = enter(engine)
    for method, path in REQUESTS:
        body = {"json": {"kind": "savings", "type": "brokerage"}} if method == "put" else {}
        answer = getattr(client, method)(path, **body)
        assert answer.status_code == 423, f"{method} {path}"
        assert answer.json()["detail"] == "No profile is open. Sign in first."
        assert answer.headers["cache-control"] == "no-store"
    assert double.requests == []

    # Without the session key nothing answers at all.
    from fastapi.testclient import TestClient

    stranger = TestClient(engine, base_url="http://127.0.0.1")
    for method, path in REQUESTS:
        assert getattr(stranger, method)(path).status_code == 401


def test_accounts_and_setting_a_kind(home):
    assert home.get("/api/accounts").json() == {"accounts": []}
    _refreshed(home)

    answer = home.get("/api/accounts")
    assert answer.headers["cache-control"] == "no-store"
    accounts = answer.json()["accounts"]
    assert [(a["kind"], a["institution"], a["name"]) for a in accounts] == [
        ("checking", "First Example Bank", "Everyday Checking"),
        ("savings", "First Example Bank", "Rainy Day Savings"),
        ("credit_card", "Example Credit Union", "Rewards Card"),
        ("investment", "Example Brokerage", "Brokerage"),
        ("investment", "Example Brokerage", "Retirement"),
        ("loan", "Example Credit Union", "Home Loan"),
    ]
    checking = accounts[0]
    assert checking["balance"] == {"minor": 152033, "currency": "USD"}
    assert checking["available"] == {"minor": 149033, "currency": "USD"}
    assert checking["limit"] is None and checking["balance_on"] == "2027-01-10"
    assert checking["mask"] == "0001" and checking["kind_set_by_owner"] is False
    assert accounts[4]["reported"] == "ira"
    assert "login_id" not in str(accounts) and "source_id" not in str(accounts)

    # The owner sets a kind.
    retirement = accounts[4]["id"]
    assert home.put(f"/api/accounts/{retirement}/kind", json={"kind": "other"}).status_code == 204
    changed = {a["id"]: a for a in home.get("/api/accounts").json()["accounts"]}[retirement]
    assert (changed["kind"], changed["kind_set_by_owner"]) == ("other", True)
    # And hands it back to what the institution reports.
    assert home.put(f"/api/accounts/{retirement}/kind", json={"kind": None}).status_code == 204
    changed = {a["id"]: a for a in home.get("/api/accounts").json()["accounts"]}[retirement]
    assert (changed["kind"], changed["kind_set_by_owner"]) == ("investment", False)

    refused = home.put(f"/api/accounts/{retirement}/kind", json={"kind": "piggy bank"})
    assert refused.status_code == 400 and "not a kind of account" in refused.json()["detail"]
    assert home.put("/api/accounts/999/kind", json={"kind": "savings"}).status_code == 404
    assert home.put(f"/api/accounts/{retirement}/kind", json={"kind": 5}).status_code == 400
    assert home.put(f"/api/accounts/{retirement}/kind", json={}).status_code == 400


def test_setting_retirement_or_brokerage(home):
    _refreshed(home)
    accounts = {a["name"]: a for a in home.get("/api/accounts").json()["accounts"]}
    taxable, checking = accounts["Brokerage"]["id"], accounts["Everyday Checking"]["id"]
    assert (
        accounts["Retirement"]["investment_type"],
        accounts["Brokerage"]["investment_type"],
    ) == ("retirement", "brokerage")
    assert accounts["Everyday Checking"]["investment_type"] is None

    path = f"/api/accounts/{taxable}/investment-type"
    assert home.put(path, json={"type": "retirement"}).status_code == 204
    changed = {a["id"]: a for a in home.get("/api/accounts").json()["accounts"]}[taxable]
    assert (changed["investment_type"], changed["investment_type_set_by_owner"]) == (
        "retirement",
        True,
    )
    assert home.put(path, json={"type": None}).status_code == 204
    changed = {a["id"]: a for a in home.get("/api/accounts").json()["accounts"]}[taxable]
    assert (changed["investment_type"], changed["investment_type_set_by_owner"]) == (
        "brokerage",
        False,
    )

    refused = home.put(path, json={"type": "pension pot"})
    assert refused.status_code == 400 and "not retirement or brokerage" in refused.json()["detail"]
    refused = home.put(f"/api/accounts/{checking}/investment-type", json={"type": "retirement"})
    assert refused.status_code == 400 and "Only an investment account" in refused.json()["detail"]
    assert (
        home.put("/api/accounts/999/investment-type", json={"type": "brokerage"}).status_code == 404
    )
    assert home.put(path, json={"type": 5}).status_code == 400
    assert home.put(path, json={}).status_code == 400


def test_an_account_without_a_balance(home, double):
    login = next(one for one in double.logins.values() if one.institution == "Example Brokerage")
    login.accounts[0]["balances"]["current"] = None
    _refreshed(home)
    retirement = next(
        a for a in home.get("/api/accounts").json()["accounts"] if a["name"] == "Retirement"
    )
    assert retirement["balance"] is None, "not given, and never a zero"
    assert retirement["balance_on"] == "2027-01-10"


def test_transactions_newest_first_in_pages(home, double):
    login = next(one for one in double.logins.values() if one.institution == "First Example Bank")
    days = [date(2026, 3, 1).replace(day=1 + n % 28, month=3 + n // 28) for n in range(248)]
    login.batch(
        added=[
            spend(f"b1-x{n}", "b1-chk-0001", 1 + n / 100, day.isoformat(), f"Shop {n}")
            for n, day in enumerate(days)
        ]
        + [spend("b1-p1", "b1-chk-0001", 5.0, "2027-01-09", "Coffee", pending=True)]
    )
    _refreshed(home)
    checking = home.get("/api/accounts").json()["accounts"][0]["id"]

    first = home.get(f"/api/accounts/{checking}/transactions").json()
    assert (first["total"], first["page"], first["pages"]) == (251, 1, 3)
    assert first["account"]["name"] == "Everyday Checking"
    assert first["history_begins_on"] == "2026-03-01"
    assert len(first["transactions"]) == 100
    dates = [t["posted_on"] for t in first["transactions"]]
    assert dates == sorted(dates, reverse=True) and dates[0] == "2027-01-09"
    newest = first["transactions"][0]
    assert newest["pending"] is True and newest["description"] == "Coffee"
    assert newest["amount"] == {"minor": -500, "currency": "USD"}
    # The bank's label, and the owner's category: none yet (docs/cash-flow.md).
    assert (newest["bank_label"], newest["category"], newest["category_from"]) == (
        "OTHER",
        None,
        "none",
    )

    last = home.get(f"/api/accounts/{checking}/transactions", params={"page": 3}).json()
    assert len(last["transactions"]) == 51 and last["page"] == 3
    assert last["transactions"][-1]["posted_on"] == "2026-03-01"
    beyond = home.get(f"/api/accounts/{checking}/transactions", params={"page": 99}).json()
    assert beyond["page"] == 3
    assert home.get("/api/accounts/999/transactions").status_code == 404
    assert home.get(f"/api/accounts/{checking}/transactions?page=x").status_code == 400

    # An account with no transactions has no beginning of history.
    loan = home.get("/api/accounts").json()["accounts"][-1]["id"]
    empty = home.get(f"/api/accounts/{loan}/transactions").json()
    assert (empty["transactions"], empty["total"], empty["history_begins_on"]) == ([], 0, None)


def test_transactions_of_all_accounts_together(home, double):
    assert home.get("/api/transactions").json()["total"] == 0
    by_name = {one.institution: one for one in double.logins.values()}
    by_name["First Example Bank"].batch(
        added=[spend("b1-a", "b1-chk-0001", 1.0, "2027-01-02", "Bakery")]
    )
    by_name["Example Credit Union"].batch(
        added=[spend("c1-a", "c1-crd-0005", 2.0, "2026-12-20", "Hardware")]
    )
    _refreshed(home)
    accounts = {a["id"]: a["name"] for a in home.get("/api/accounts").json()["accounts"]}
    each = sum(home.get(f"/api/accounts/{one}/transactions").json()["total"] for one in accounts)

    answer = home.get("/api/transactions")
    assert answer.headers["cache-control"] == "no-store"
    together = answer.json()
    assert together["account"] is None
    assert (together["total"], together["page"], together["pages"]) == (each, 1, 1)
    dates = [t["posted_on"] for t in together["transactions"]]
    assert dates == sorted(dates, reverse=True)
    named = {accounts[t["account_id"]] for t in together["transactions"]}
    assert {"Everyday Checking", "Rewards Card"} <= named
    assert together["history_begins_on"] == min(dates)
    assert home.get("/api/transactions?page=x").status_code == 400


def test_holdings(home, double):
    login = next(one for one in double.logins.values() if one.institution == "Example Brokerage")
    login.securities[1]["ticker_symbol"] = None
    login.holdings[1]["cost_basis"] = None
    assert home.get("/api/holdings").json() == {"accounts": []}
    _refreshed(home)

    brokerage, retirement = home.get("/api/holdings").json()["accounts"]
    assert (brokerage["name"], retirement["name"]) == ("Brokerage", "Retirement")
    assert retirement["institution"] == "Example Brokerage"
    assert retirement["as_of"] == "2027-01-10"
    assert retirement["total"] == {"minor": 2469257 + 507500 + 60280, "currency": "USD"}
    assert [p["symbol"] for p in retirement["positions"]] == ["EXIDX", None, "EXCSH"]
    index, bond, _ = retirement["positions"]
    assert index == {
        "name": "Example Index Fund",
        "symbol": "EXIDX",
        "quantity": "123.4567",
        "price": "200.01",
        "price_on": "2027-01-08",
        "currency": "USD",
        "value": {"minor": 2469257, "currency": "USD"},
        "cost_basis": {"minor": 1800000, "currency": "USD"},
    }
    assert bond["name"] == "Example Bond Fund" and bond["cost_basis"] is None
    assert len(brokerage["positions"]) == 2


def test_connections_take_over_and_refresh(home, double, engine):
    before = home.get("/api/connections").json()
    assert before == {
        "connections": [],
        "waiting": 3,
        "logins_used": 3,
        "login_limit": 10,
        "can_connect": True,
        "refresh": {"state": "idle"},
        "linking": {"state": "idle"},
    }
    assert double.requests == [], "looking at the list contacts nothing"

    taken = home.post("/api/connections/take-over").json()
    assert sorted(taken["taken"]) == [
        "Example Brokerage",
        "Example Credit Union",
        "First Example Bank",
    ]
    assert taken["refused"] == [] and taken["waiting"] == 0
    assert [c["institution"] for c in taken["connections"]] == sorted(taken["taken"])
    assert taken["connections"][0] == {
        "id": taken["connections"][0]["id"],
        "institution": "Example Brokerage",
        "refreshed_at": None,
        "tried_at": None,
        "permission_ends_on": "2027-12-08",
        "connected_here": True,
        "attention": [],
    }
    again = home.post("/api/connections/take-over")
    assert again.status_code == 409 and "nothing to take over" in again.json()["detail"]

    # A refresh: started, and (run on the spot here) finished with its result.
    login = next(one for one in double.logins.values() if one.institution == "First Example Bank")
    login.error = "INSTITUTION_DOWN"
    answer = home.post("/api/connections/refresh")
    assert answer.status_code == 202
    state = answer.json()["refresh"]
    assert state["state"] == "finished"
    assert state["result"]["message"] == "2 of 3 connections were read."
    assert [(c["institution"], c["ok"]) for c in state["result"]["connections"]] == [
        ("Example Brokerage", True),
        ("Example Credit Union", True),
        ("First Example Bank", False),
    ]
    listed = {c["institution"]: c for c in home.get("/api/connections").json()["connections"]}
    assert listed["Example Brokerage"]["refreshed_at"] == NOW
    assert listed["First Example Bank"]["refreshed_at"] is None
    assert listed["First Example Bank"]["tried_at"] == NOW
    assert listed["First Example Bank"]["attention"] == [
        "Refused at the last refresh (INSTITUTION_DOWN)"
    ]
    assert "free text" not in home.get("/api/connections").text

    # Another profile is told nothing of this profile's refresh.
    made = home.post("/api/profiles", json={"name": "rental", "password": PASSWORD})
    assert made.status_code == 201
    other = home.get("/api/connections").json()
    assert other["connections"] == [] and other["refresh"] == {"state": "idle"}
    assert other["waiting"] == 3, "the logins on this PC are offered to any profile of the owner"


def test_connecting_and_renewing(home, double, engine, credentials):
    home.post("/api/connections/take-over")
    answer = home.post("/api/connections")
    assert answer.status_code == 202
    body = answer.json()
    assert body["linking"] == {
        "state": "finished",
        "ok": True,
        "message": "Connected Fourth Example Bank.",
    }
    assert len(engine.state.pages) == 1
    assert "Fourth Example Bank" in [c["institution"] for c in body["connections"]]
    assert body["logins_used"] == 4

    renewed = body["connections"][0]["id"]
    assert home.post(f"/api/connections/{renewed}/renewal").status_code == 202
    assert home.get("/api/connections").json()["linking"]["message"] == "Renewed Example Brokerage."
    assert home.get("/api/connections").json()["logins_used"] == 4
    assert home.post("/api/connections/999/renewal").status_code == 404

    del credentials["plaid-secret"]
    refused = home.post("/api/connections")
    assert refused.status_code == 409 and "plaid-secret" in refused.json()["detail"]
    assert (
        home.post("/api/connections/refresh")
        .json()["refresh"]["result"]["message"]
        .startswith("Plaid's keys are not in Windows Credential Manager")
    )


def test_a_busy_refresh_and_an_engine_without_a_browser(store, double):
    held = []
    engine = create_app(store=store, refresher=Refresher(store, run=held.append))
    make_profile(store, "home")
    hold(double, bank())
    client = enter(engine)
    sign_in(client, "home")
    client.post("/api/connections/take-over")
    try:
        first = client.post("/api/connections/refresh")
        assert first.json()["refresh"] == {"state": "running", "institution": None}
        second = client.post("/api/connections/refresh")
        assert second.status_code == 409
        assert second.json()["detail"] == "A refresh is already running."

        # Built without a way to open a browser, as every test's engine is by default.
        refused = client.post("/api/connections")
        assert refused.status_code == 409 and "cannot open a browser" in refused.json()["detail"]
        assert client.post("/api/connections/1/renewal").status_code == 409
        assert "/link/token/create" not in double.paths()
    finally:
        engine.state.sign_in.lock()


def test_the_demo_profile_takes_no_connection(engine, store, double, credentials, monkeypatch):
    demo.build(store)
    hold(double, bank())
    client = enter(engine)
    sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD)
    asked: list[str] = []
    monkeypatch.setattr(
        secrets, "get_secret", lambda name: asked.append(name) or credentials.get(name)
    )
    listed = client.get("/api/connections").json()
    assert (listed["can_connect"], listed["waiting"], listed["connections"]) == (False, 0, [])
    assert listed["logins_used"] == 0
    assert client.get("/api/accounts").status_code == 200
    assert client.get("/api/transactions").status_code == 200
    assert asked == [], "the demo's views never ask Credential Manager"
    for path in ("/api/connections/take-over", "/api/connections"):
        refused = client.post(path)
        assert refused.status_code == 403 and "demo profile" in refused.json()["detail"]
    assert client.post("/api/connections/refresh").json()["refresh"]["result"]["message"] == (
        "There are no connections to refresh."
    )
    assert double.requests == []
