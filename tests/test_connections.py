"""Connections: whose they are, taking over, the read-only check, connecting and renewing.

Plaid is played by tests/plaid_double.py. Credential Manager is played by a
dictionary (the `credentials` fixture), so the owner's own entries are never
read or written here.
"""

import json
import webbrowser
from datetime import date

import pytest
from household import backup, demo
from household.connections import linking
from household.connections import store as conn
from household.connections.linking import Linking
from household.connections.refresh import refresh
from household.connections.store import ConnectionProblem
from plaid_double import (
    SECRET,
    Login,
    bank,
    broker,
    card_and_mortgage,
    connected,
    count,
    hold,
)
from protection_tools import PASSWORD

TODAY = date(2027, 1, 10)
NOW = "2027-01-10T15:00:00Z"


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _institutions(profile, today=TODAY) -> list[str]:
    return [row["institution"] for row in conn.listed(profile, today)]


# -- requirement 10.1 ------------------------------------------------------------


def test_connections_belong_to_a_profile(store, home, double):
    connected(home, double, bank("First Example Bank"), broker("Example Brokerage"))
    assert _institutions(home) == ["Example Brokerage", "First Example Bank"]

    rental, _ = store.create("rental", PASSWORD)
    try:
        assert conn.listed(rental, TODAY) == []
        asked = len(double.requests)
        result = refresh(rental, store, TODAY, NOW)
        assert result["connections"] == [] and result["stored"] is False
        assert len(double.requests) == asked, "a profile without connections contacts nothing"
        assert count(rental, "accounts") == 0
    finally:
        rental.close()

    # The demo profile holds no connection and can take none.
    demo.build(store)
    opened = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        assert conn.listed(opened, TODAY) == []
        assert conn.waiting(opened) == []
        with pytest.raises(ConnectionProblem) as refused:
            conn.take_over(opened)
        assert refused.value.kind == "demo"
        with pytest.raises(ConnectionProblem):
            Linking(open_browser=pytest.fail).connect(opened)
        assert count(opened, "connections") == 0
    finally:
        opened.close()
    assert len(double.requests) == asked


# -- requirement 10.2 ------------------------------------------------------------


def test_existing_logins_are_taken_over(store, home, double, credentials):
    logins = hold(
        double,
        bank("First Example Bank", "b1"),
        bank("Second Example Bank", "b2"),
        broker("Example Brokerage", "k1"),
        broker("Other Example Brokerage", "k2"),
        card_and_mortgage("Example Credit Union", "c1"),
    )
    assert json.loads(credentials["plaid-items"]) == [login.item_id for login in logins]
    assert len(conn.waiting(home)) == 5

    taken = conn.take_over(home)

    assert sorted(taken["taken"]) == sorted(login.institution for login in logins)
    assert taken["refused"] == []
    assert _institutions(home) == sorted(login.institution for login in logins)
    assert double.linking_requests() == [], "no login was created at Plaid"
    assert double.paths() == ["/item/get"] * 5
    assert conn.waiting(home) == []
    listed = conn.listed(home, TODAY)
    assert all(row["connected_here"] for row in listed)
    assert {row["permission_ends_on"] for row in listed} == {"2027-12-08"}

    # Nothing to take over: the app says so and the profile is unchanged.
    before = home.path.read_bytes()
    with pytest.raises(ConnectionProblem, match="nothing to take over") as nothing:
        conn.take_over(home)
    assert nothing.value.kind == "nothing"
    assert home.path.read_bytes() == before
    assert double.paths() == ["/item/get"] * 5

    # A login whose token is missing on this PC is not offered.
    extra = double.add(bank("Third Example Bank", "b3"))
    listed_ids = [*json.loads(credentials["plaid-items"]), extra.item_id]
    credentials["plaid-items"] = json.dumps(listed_ids)
    assert conn.waiting(home) == []


def test_take_over_changes_nothing_when_plaid_cannot_be_reached(home, double):
    hold(double, bank())
    double.offline = True
    before = home.path.read_bytes()
    with pytest.raises(ConnectionProblem) as problem:
        conn.take_over(home)
    assert problem.value.kind == "plaid"
    assert home.path.read_bytes() == before


def test_plaid_keys_are_needed(home, double, credentials):
    hold(double, bank())
    del credentials["plaid-secret"]
    with pytest.raises(ConnectionProblem) as problem:
        conn.take_over(home)
    assert problem.value.kind == "no_keys"
    assert SECRET not in str(problem.value)
    assert double.requests == []


# -- requirement 1.3 -------------------------------------------------------------


def test_only_read_logins_are_accepted(store, home, double, credentials):
    # A login with read products only, or fewer, is accepted.
    for products in (
        ["transactions"],
        ["transactions", "investments"],
        ["transactions", "investments", "liabilities"],
        [],
    ):
        conn.check_read_only({"institution": "First Example Bank", "products": products})

    reader = bank("First Example Bank", "b1")
    reader.products = ["transactions", "investments", "liabilities"]
    mover = bank("Second Example Bank", "b2")
    mover.products = ["transactions", "transfer"]
    hold(double, reader, mover)

    taken = conn.take_over(home)
    assert taken["taken"] == ["First Example Bank"]
    (message,) = taken["refused"]
    assert "Second Example Bank" in message and "transfer" in message
    assert _institutions(home) == ["First Example Bank"]

    # A new login with another product: refused by name, and its token is not kept.
    def finish(seconds):
        newcomer = Login("Third Example Bank", products=["transactions", "auth"])
        double.finish_link(newcomer)
        finish.token = newcomer.token

    connecting = Linking(open_browser=lambda page: None, wait=finish, run=lambda work: work())
    connecting.connect(home)
    state = connecting.state()
    assert state["state"] == "finished" and state["ok"] is False
    assert "auth" in state["message"] and "Third Example Bank" in state["message"]
    assert finish.token not in credentials.values()
    assert _institutions(home) == ["First Example Bank"]

    # A stored login that gains a product is not read, and is reported.
    refresh(home, store, TODAY, NOW)
    assert count(home, "accounts") == 2
    reader.products.append("payment_initiation")
    reader.batch(added=[])
    asked = len(double.requests)
    result = refresh(home, store, TODAY, NOW)
    assert double.paths()[asked:] == ["/item/get"], "nothing is read from such a login"
    (one,) = result["connections"]
    assert one["ok"] is False and "payment_initiation" in one["message"]
    (row,) = conn.listed(home, TODAY)
    assert any("payment_initiation" in note for note in row["attention"])

    # The app stores an access token and never asks for, or sends, a bank password.
    allowed = {
        "access_token", "client_name", "language", "country_codes", "user", "hosted_link",
        "products", "additional_consented_products", "transactions", "link_token",
        "public_token", "count", "cursor", "start_date", "end_date", "options",
    }
    for _, body in double.requests:
        assert set(body) <= allowed
    assert credentials[conn.token_name(reader.item_id)] == reader.token


# -- requirement 2.13 ------------------------------------------------------------


def test_tokens_reach_no_file(store, data_dir, tmp_path, double, credentials):
    profile, _ = store.create("home", PASSWORD)
    first, second = connected(profile, double, bank(), broker())
    backup.set_backup_folder(store, str(tmp_path / "usb"))
    result = refresh(profile, store, TODAY, NOW)
    assert result["stored"] is True
    backup.backup_copy(store, "home")
    assert len(backup.copies(store, "home")) >= 2, "a safety copy and a backup copy exist"

    secrets_held = [first.token.encode(), second.token.encode(), SECRET.encode()]
    with profile.read() as connection:
        decrypted = connection.serialize()
    assert first.item_id.encode() in decrypted, "the search can find what is there"
    files = [path for path in tmp_path.rglob("*") if path.is_file()]
    assert len(files) >= 4
    for held in secrets_held:
        assert held not in decrypted
        for path in files:
            assert held not in path.read_bytes(), path
    profile.close()

    # The profile arrives on a PC whose Credential Manager holds no tokens.
    for name in [name for name in credentials if name.startswith("plaid-")]:
        del credentials[name]
    moved = store.open("home", PASSWORD)
    try:
        assert count(moved, "accounts") == 4 and count(moved, "transactions") == 3
        listed = conn.listed(moved, TODAY)
        assert len(listed) == 2
        for row in listed:
            assert row["connected_here"] is False
            assert "Not connected on this PC" in row["attention"]
        assert conn.waiting(moved) == []
    finally:
        moved.close()


# -- requirement 10.3 ------------------------------------------------------------


class Script:
    """Stands in for waiting: moves the clock, and plays the owner at a chosen moment."""

    def __init__(self, act_at_poll=None, act=None):
        self.now, self.polls = 0.0, 0
        self.act_at_poll, self.act = act_at_poll, act
        self.acted_at = None

    def clock(self) -> float:
        return self.now

    def wait(self, seconds: float) -> None:
        assert seconds == linking.POLL_SECONDS
        self.polls += 1
        self.now += seconds
        if self.polls == self.act_at_poll:
            self.act()
            self.acted_at = self.now


def _linking(script, pages) -> Linking:
    return Linking(
        open_browser=pages.append, clock=script.clock, wait=script.wait, run=lambda work: work()
    )


def test_connecting_runs_in_the_browser(home, double, credentials, monkeypatch):
    monkeypatch.setattr(webbrowser, "open", lambda page: pytest.fail("the real browser opened"))
    connected(home, double, bank("Second Example Bank", "b2"))

    # The owner finishes linking.
    pages: list[str] = []
    script = Script(act_at_poll=3, act=lambda: double.finish_link(bank("First Example Bank")))
    connecting = _linking(script, pages)
    connecting.connect(home)

    assert len(pages) == 1 and pages[0].startswith("https://secure.plaid.com/")
    state = connecting.state()
    assert state == {"state": "finished", "ok": True, "message": "Connected First Example Bank."}
    assert _institutions(home) == ["First Example Bank", "Second Example Bank"]
    assert script.now - script.acted_at <= 10, "listed within 10 seconds of the page finishing"
    new = next(login for login in double.logins.values() if login.institution.startswith("First"))
    assert credentials[conn.token_name(new.item_id)] == new.token
    assert new.item_id in json.loads(credentials["plaid-items"])
    create = next(body for path, body in double.requests if path == "/link/token/create")
    assert create["client_name"] == "Personal finance app"
    assert create["user"] == {"client_user_id": credentials["plaid-user-id"]}
    assert len(credentials["plaid-user-id"]) == 32

    # The owner abandons linking.
    before = home.path.read_bytes()
    script = Script(act_at_poll=2, act=double.abandon_link)
    connecting = _linking(script, pages)
    connecting.connect(home)
    assert connecting.state() == {
        "state": "finished", "ok": False, "message": "No institution was connected."
    }
    assert home.path.read_bytes() == before

    # Plaid's page is not finished in time: 30 minutes, then the app stops waiting.
    script = Script()
    connecting = _linking(script, pages)
    asked = len(double.requests)
    connecting.connect(home)
    state = connecting.state()
    assert state["ok"] is False and "No institution was connected." in state["message"]
    assert "30 minutes" in state["message"]
    assert script.now == 30 * 60
    assert double.paths()[asked:] == ["/link/token/create"] + ["/link/token/get"] * 360
    assert home.path.read_bytes() == before
    assert len(pages) == 3


def test_one_linking_page_at_a_time_and_it_stops_with_the_profile(store, double):
    profile, _ = store.create("home", PASSWORD)
    held = []
    waiting = Linking(open_browser=lambda page: None, run=held.append)
    waiting.connect(profile)
    assert waiting.state() == {"state": "waiting", "what": "connect"}
    with pytest.raises(ConnectionProblem) as busy:
        waiting.connect(profile)
    assert busy.value.kind == "busy"

    # The profile is locked while Plaid's page is open: the worker stops at once.
    profile.close()
    asked = len(double.requests)
    held[0]()
    state = waiting.state()
    assert state["state"] == "finished" and state["ok"] is False
    assert len(double.requests) == asked


def test_a_page_that_is_not_plaids_is_never_opened(home, double, monkeypatch):
    real = double._link_create

    def elsewhere(body):
        return {**real(body), "hosted_link_url": "https://plaid.com.example.test/hl/1"}

    monkeypatch.setattr(double, "_link_create", elsewhere)
    connecting = Linking(open_browser=pytest.fail, run=pytest.fail)
    with pytest.raises(ConnectionProblem):
        connecting.connect(home)
    assert connecting.state() == {"state": "idle"}


# -- requirement 10.12 -----------------------------------------------------------


def test_renewal_keeps_the_login(store, home, double, credentials):
    (login,) = connected(home, double, bank("First Example Bank"))
    login.item_error = login.error = "ITEM_LOGIN_REQUIRED"
    refresh(home, store, TODAY, NOW)
    (row,) = conn.listed(home, TODAY)
    assert any("new sign-in" in note for note in row["attention"])
    items_before = credentials["plaid-items"]

    def owner_signs_in():
        login.permission_ends = "2028-01-10T00:00:00Z"
        double.finish_link()

    pages: list[str] = []
    script = Script(act_at_poll=1, act=owner_signs_in)
    renewing = _linking(script, pages)
    renewing.renew(home, row["id"])

    assert renewing.state() == {
        "state": "finished", "ok": True, "message": "Renewed First Example Bank."
    }
    assert len(pages) == 1
    create = [body for path, body in double.requests if path == "/link/token/create"][-1]
    assert create["access_token"] == login.token, "the page renews the login it was given"
    assert "products" not in create
    assert "/item/public_token/exchange" not in double.paths(), "no new login is collected"
    (after,) = conn.listed(home, TODAY)
    assert after["login_id"] == row["login_id"] == login.item_id
    assert after["permission_ends_on"] == "2028-01-10"
    assert after["attention"] == []
    assert credentials["plaid-items"] == items_before
    assert len(double.logins) == 1

    # The next refresh reads it again.
    result = refresh(home, store, TODAY, NOW)
    assert result["connections"][0]["ok"] is True

    with pytest.raises(ConnectionProblem) as missing:
        renewing.renew(home, 999)
    assert missing.value.kind == "missing"


# -- requirement 10.11 -----------------------------------------------------------


def test_connections_needing_attention_are_reported(store, home, double, credentials):
    ending, ended, refused, renew, fine = connected(
        home,
        double,
        bank("A Ends Soon Bank", "b1"),
        bank("B Ended Bank", "b2"),
        bank("C Refused Bank", "b3"),
        bank("D Sign In Bank", "b4"),
        bank("E Fine Bank", "b5"),
    )
    ending.permission_ends = "2027-12-08T00:00:00Z"
    ended.permission_ends = "2027-11-01T00:00:00Z"
    fine.permission_ends = None  # an institution that states no end
    today = date(2027, 11, 20)
    refresh(home, store, today, NOW)
    assert count(home, "transactions") == 15

    refused.error = "INSTITUTION_DOWN"
    renew.error = "ITEM_LOGIN_REQUIRED"
    result = refresh(home, store, today, "2027-11-20T18:00:00Z")
    assert [one["ok"] for one in result["connections"]] == [True, True, False, False, True]

    rows = {row["institution"]: row for row in conn.listed(home, today)}
    assert rows["A Ends Soon Bank"]["attention"] == [
        "Permission ends in 18 days, on 2027-12-08. Renew it"
    ]
    assert rows["B Ended Bank"]["attention"] == ["Permission ended on 2027-11-01. Renew it"]
    assert "Refused at the last refresh (INSTITUTION_DOWN)" in rows["C Refused Bank"]["attention"]
    assert "The institution asks for a new sign-in. Renew it" in rows["D Sign In Bank"]["attention"]
    assert rows["E Fine Bank"]["attention"] == []
    assert rows["E Fine Bank"]["permission_ends_on"] is None

    # Each keeps its earlier data, and the time it was last read.
    assert count(home, "transactions") == 15
    assert rows["C Refused Bank"]["refreshed_at"] == NOW
    assert rows["C Refused Bank"]["tried_at"] == "2027-11-20T18:00:00Z"
    assert rows["E Fine Bank"]["refreshed_at"] == "2027-11-20T18:00:00Z"

    # 31 days ahead is not yet reported; the day itself is.
    assert conn.listed(home, date(2027, 11, 7))[0]["attention"] == []
    assert "in 0 days" in conn.listed(home, date(2027, 12, 8))[0]["attention"][0]

    del credentials[conn.token_name(fine.item_id)]
    rows = {row["institution"]: row for row in conn.listed(home, today)}
    assert rows["E Fine Bank"]["attention"] == ["Not connected on this PC"]
