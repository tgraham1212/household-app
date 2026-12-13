"""Requirements 8.3, 8.4, 8.6 to 8.10 and 8.14: signing in through the local API."""

import json
import re
import sys

import pytest
from conftest import enter
from household import launcher, secrets
from household.api import NOT_UNDERSTOOD, create_app
from household.profiles import ProfileStore
from household.protection import NotOpen, clipboard, format, locks
from protection_tools import (
    OTHER_PASSWORD,
    PASSWORD,
    TEST_COST,
    WRONG_PASSWORD,
    account_names,
    add_account,
    make_profile,
    sign_in,
)

KEY_FORM = re.compile(r"([A-Z2-7]{4}-){7}[A-Z2-7]{4}")
# Every request that needs an open profile, as docs/local-api.md lists them.
NEEDS_AN_OPEN_PROFILE = [
    ("POST", "/api/profiles/open/recovery-key/copy"),
    ("DELETE", "/api/profiles/open/recovery-key"),
]


def _status(client):
    return client.get("/api/status").json()


def _reset(client, name, new_password=None, recovery_key=None, **more):
    body = {"new_password": new_password, "recovery_key": recovery_key, **more}
    return client.post(
        f"/api/profiles/{name}/password",
        json={key: value for key, value in body.items() if value is not None},
    )


# -- requirement 8.3 ------------------------------------------------------------


def test_data_needs_a_sign_in(app, client, store):
    make_profile(store, "demo", "Demo Checking")
    make_profile(store, "home", "Home Checking", password=OTHER_PASSWORD)
    state = app.state.sign_in

    # No profile is open: requests that need one are refused, with no figures.
    assert _status(client)["profile"] is None
    for method, path in NEEDS_AN_OPEN_PROFILE:
        refused = client.request(method, path)
        assert refused.status_code == 423, f"{method} {path}"
        assert refused.json() == {"detail": "No profile is open. Sign in first."}
    # The one way engine code reaches a profile's data refuses too.
    with pytest.raises(NotOpen):
        state.opened()
    # Before sign-in the names can be listed, and nothing else about a profile.
    listed = client.get("/api/profiles").json()
    assert listed["profiles"] == ["demo", "home"]
    assert "Checking" not in json.dumps(listed)

    # A wrong password: refused with a message, and no profile is open.
    refused = sign_in(client, "home", WRONG_PASSWORD)
    assert refused.status_code == 403
    assert refused.json()["detail"] == "That password does not open the home profile."
    assert _status(client)["profile"] is None
    with pytest.raises(NotOpen):
        state.opened()
    # The password of another profile is a wrong password too.
    assert sign_in(client, "demo", OTHER_PASSWORD).status_code == 403

    # The right password: later requests are answered from that profile.
    store.attempts.clear("home")
    opened = sign_in(client, "home", OTHER_PASSWORD)
    assert opened.status_code == 200
    assert opened.json()["profile"] == "home"
    assert _status(client)["profile"] == "home"
    home = state.opened()
    assert account_names(home) == ["Home Checking"]
    add_account(home, "Home Savings")

    # A second profile is opened: the first is closed, and answers come from the second.
    store.attempts.clear("demo")
    assert sign_in(client, "demo").json()["profile"] == "demo"
    assert home.closed
    with pytest.raises(NotOpen):
        account_names(home)
    assert account_names(state.opened()) == ["Demo Checking"]

    # A profile that does not exist, and a name that is not a name.
    assert sign_in(client, "missing").status_code == 404
    assert sign_in(client, "..\\other").status_code == 400
    assert _status(client)["profile"] == "demo", "the open profile stays the same"

    # The change made to home was saved before it was closed.
    assert sign_in(client, "home", OTHER_PASSWORD).status_code == 200
    assert account_names(state.opened()) == ["Home Checking", "Home Savings"]


def test_badly_formed_requests_are_answered_with_a_fixed_sentence(client, store):
    make_profile(store, "home")
    secret = "a-password-that-must-not-be-echoed"
    for method, path, body in [
        ("PUT", "/api/profiles/open", {"name": "home"}),
        ("PUT", "/api/profiles/open", {"name": "home", "password": 12345678901234}),
        ("PUT", "/api/profiles/open", {"name": ["home"], "password": secret}),
        ("PUT", "/api/profiles/open", [secret]),
        ("POST", "/api/profiles", {"password": secret}),
        ("POST", "/api/profiles", {"name": 7, "password": secret}),
        ("POST", "/api/profiles/home/password", {"recovery_key": secret}),
        ("POST", "/api/profiles/home/password", {"new_password": secret, "recovery_key": 5}),
        ("POST", "/api/profiles/home/password", {"new_password": secret, "windows_account": "y"}),
    ]:
        answer = client.request(method, path, json=body)
        assert answer.status_code == 400, f"{method} {path} {body}"
        assert answer.json() == {"detail": NOT_UNDERSTOOD}
        assert secret not in answer.text
    # Not JSON at all.
    answer = client.put(
        "/api/profiles/open", content=f"password={secret}", headers={"content-type": "text/plain"}
    )
    assert answer.status_code == 400
    assert secret not in answer.text
    assert _status(client)["profile"] is None
    assert store.list() == ["home"]


# -- requirement 8.14 -----------------------------------------------------------


def test_lock_closes_the_profile(app, client, store):
    make_profile(store, "home", "Home Checking")
    state = app.state.sign_in

    # Locking with nothing open changes nothing.
    assert client.delete("/api/profiles/open").json()["locked"] is None

    assert sign_in(client, "home").status_code == 200
    held = state.opened()
    locked = client.delete("/api/profiles/open")
    assert locked.status_code == 200
    assert locked.json()["profile"] is None
    assert locked.json()["locked"] == "home"
    assert _status(client) == {**_status(client), "profile": None, "locked": "home"}

    # The engine holds nothing of it.
    assert held.closed
    assert held._data_key is None and held._connection is None
    with pytest.raises(NotOpen):
        state.opened()
    for method, path in NEEDS_AN_OPEN_PROFILE:
        assert client.request(method, path).status_code == 423

    # A wrong password leaves it locked; the right one opens it again.
    assert sign_in(client, "home", WRONG_PASSWORD).status_code == 403
    assert _status(client)["locked"] == "home"
    store.attempts.clear("home")
    unlocked = sign_in(client, "home")
    assert unlocked.json() == {**unlocked.json(), "profile": "home", "locked": None}
    assert account_names(state.opened()) == ["Home Checking"]

    # Another running copy can open it once it is locked here.
    client.delete("/api/profiles/open")
    store.open("home", PASSWORD).close()


# -- requirement 8.6 ------------------------------------------------------------


def test_wrong_passwords_meet_a_growing_wait(app, client, store, clock, monkeypatch):
    make_profile(store, "home", "Home Checking")
    make_profile(store, "demo")
    checked = []
    real = locks.hash_secret_raw

    def watched(**given):
        checked.append(given)
        return real(**given)

    monkeypatch.setattr(locks, "hash_secret_raw", watched)

    def wrong():
        return sign_in(client, "home", WRONG_PASSWORD)

    # Each wrong password in a row doubles the wait: 2, 4, 8, 16, 32, then 60 for good.
    stated = []
    for _ in range(8):
        refused = wrong()
        assert refused.status_code == 403
        assert refused.json()["detail"] == "That password does not open the home profile."
        stated.append(refused.json()["wait_seconds"])
        clock.advance(stated[-1])
    assert stated == [2, 4, 8, 16, 32, 60, 60, 60]
    assert stated[2] == 8, "the third wrong password"
    assert len(checked) == 8

    # During the wait any password, the right one too, is refused without being checked.
    assert wrong().json()["wait_seconds"] == 60  # the ninth
    clock.advance(25)
    for offered in (PASSWORD, WRONG_PASSWORD):
        refused = sign_in(client, "home", offered)
        assert refused.status_code == 429
        assert refused.json()["wait_seconds"] == 35, "the seconds left"
        assert "35 seconds" in refused.json()["detail"]
    assert len(checked) == 9, "nothing was worked out for them"
    assert _status(client)["profile"] is None
    clock.advance(34.5)
    assert sign_in(client, "home").json()["wait_seconds"] == 1, "part of a second counts as one"

    # The wait is the profile's own: another profile opens meanwhile.
    assert sign_in(client, "demo").status_code == 200

    # The engine is restarted during the wait: the rest of it still applies.
    restarted = enter(create_app(store=ProfileStore(cost=TEST_COST, clock=clock)))
    assert sign_in(restarted, "home").status_code == 429
    assert sign_in(restarted, "home").json()["wait_seconds"] == 1

    # A clock put back is counted as no time having passed, never as a longer wait.
    clock.advance(-86_400)
    assert sign_in(restarted, "home").json()["wait_seconds"] == 60
    clock.advance(59)
    assert sign_in(restarted, "home").status_code == 429
    clock.advance(1)

    # After 100 wrong passwords the right one, once the wait is over, still opens it.
    while store.attempts.count("home") < 100:
        assert wrong().json()["wait_seconds"] == 60
        clock.advance(60)
    assert store.attempts.count("home") == 100
    opened = sign_in(client, "home")
    assert opened.status_code == 200 and opened.json()["profile"] == "home"
    assert account_names(app.state.sign_in.opened()) == ["Home Checking"]
    assert store.attempts.count("home") == 0, "the count returns to 0"
    client.delete("/api/profiles/open")
    assert wrong().json()["wait_seconds"] == 2, "and the next wrong one starts again at 2"

    # The record of wrong passwords holds counts and times, and no password.
    record = (store.data_dir / "attempts.json").read_text(encoding="utf-8")
    assert json.loads(record) == {"home": {"wrong": 1, "last": clock.now}}
    assert WRONG_PASSWORD not in record and PASSWORD not in record


# -- requirement 8.4 ------------------------------------------------------------


def test_short_password_is_refused(client, store):
    # 11 characters: refused with the minimum stated, and no file is created.
    refused = client.post("/api/profiles", json={"name": "home", "password": "a" * 11})
    assert refused.status_code == 400
    assert refused.json()["detail"] == "A password is at least 12 characters."
    assert store.list() == []
    assert not store.folder.exists() or not any(store.folder.iterdir())
    assert _status(client)["profile"] is None

    # 12 lower-case letters: created. Length is the only rule.
    created = client.post("/api/profiles", json={"name": "home", "password": "a" * 12})
    assert created.status_code == 201
    assert store.list() == ["home"]
    recovery_key = created.json()["recovery_key"]
    client.delete("/api/profiles/open")

    # Too long is refused as well, with the limit stated.
    refused = client.post("/api/profiles", json={"name": "other", "password": "a" * 1025})
    assert refused.status_code == 400
    assert "1,024" in refused.json()["detail"]
    assert store.list() == ["home"]

    # A reset with a short password: refused, and the earlier password still opens it.
    before = store.path("home").read_bytes()
    refused = _reset(client, "home", "b" * 11, recovery_key)
    assert refused.status_code == 400
    assert refused.json()["detail"] == "A password is at least 12 characters."
    assert store.path("home").read_bytes() == before
    assert sign_in(client, "home", "a" * 12).status_code == 200


# -- requirement 8.7 ------------------------------------------------------------


def test_recovery_key_is_issued_once(store):
    copied = []
    engine = create_app(store=store, copy_to_clipboard=copied.append)
    client = enter(engine)

    created = client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
    assert created.status_code == 201
    recovery_key = created.json()["recovery_key"]
    assert created.json() == {"name": "home", "recovery_key": recovery_key}
    assert KEY_FORM.fullmatch(recovery_key), "8 groups of 4 characters"
    assert len(locks.read_recovery_key(recovery_key)) * 8 == 160

    # The new profile is open, and the engine says a key is waiting to be saved.
    status = _status(client)
    assert status["profile"] == "home" and status["recovery_key_waiting"] is True
    assert recovery_key not in json.dumps(status)

    # Copy asks the engine, which copies the key it holds. The request carries no text.
    assert client.post("/api/profiles/open/recovery-key/copy").status_code == 204
    assert client.post(
        "/api/profiles/open/recovery-key/copy", json={"text": "something else"}
    ).status_code == 204
    assert copied == [recovery_key, recovery_key]

    # The owner confirms the key is saved and continues: no later request returns it.
    assert client.delete("/api/profiles/open/recovery-key").status_code == 204
    assert _status(client)["recovery_key_waiting"] is False
    assert client.post("/api/profiles/open/recovery-key/copy").status_code == 423
    assert copied == [recovery_key, recovery_key]
    assert engine.state.sign_in._recovery_key is None
    for path in ("/api/status", "/api/profiles"):
        assert recovery_key not in client.get(path).text
    assert recovery_key not in sign_in(client, "home").text

    # A key that was never confirmed is forgotten when the profile is locked.
    made = client.post("/api/profiles", json={"name": "second", "password": PASSWORD})
    assert _status(client)["recovery_key_waiting"] is True
    client.delete("/api/profiles/open")
    assert _status(client)["recovery_key_waiting"] is False
    assert sign_in(client, "second").json()["recovery_key_waiting"] is False
    assert client.post("/api/profiles/open/recovery-key/copy").status_code == 423
    assert copied == [recovery_key, recovery_key]
    assert made.json()["recovery_key"] != recovery_key, "each profile has its own key"

    # Every profile is created with a different key, and the key is not in its file.
    assert recovery_key.encode() not in store.path("home").read_bytes()
    engine.state.sign_in.lock()


@pytest.mark.skipif(sys.platform != "win32", reason="the app targets Windows")
def test_copied_key_stays_out_of_clipboard_history(client):
    import clipboard_tools

    before = clipboard_tools.snapshot()
    try:
        created = client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
        recovery_key = created.json()["recovery_key"]
        clipboard_tools.restore([(clipboard.CF_UNICODETEXT, "earlier\0".encode("utf-16-le"))])
        assert clipboard_tools.text() == "earlier"

        assert client.post("/api/profiles/open/recovery-key/copy").status_code == 204
        assert clipboard_tools.text() == recovery_key, "the key is on the Windows clipboard"
        # The three marks that keep it out of clipboard history and cloud sync.
        assert clipboard_tools.read(clipboard.EXCLUDE) is not None
        assert clipboard_tools.read(clipboard.HISTORY)[:4] == (0).to_bytes(4, "little")
        assert clipboard_tools.read(clipboard.CLOUD)[:4] == (0).to_bytes(4, "little")

        # Ordinary copying carries none of them, so the check above can fail.
        clipboard_tools.restore([(clipboard.CF_UNICODETEXT, "plain\0".encode("utf-16-le"))])
        assert clipboard_tools.text() == "plain"
        assert clipboard_tools.read(clipboard.HISTORY) is None

        # Once the key is forgotten, Copy puts nothing on the clipboard.
        assert client.delete("/api/profiles/open/recovery-key").status_code == 204
        assert client.post("/api/profiles/open/recovery-key/copy").status_code == 423
        assert clipboard_tools.text() == "plain"
    finally:
        clipboard_tools.restore(before)
    assert clipboard_tools.snapshot() == before, "the clipboard is as the test found it"


# -- requirement 8.8 ------------------------------------------------------------


def _contents(profile):
    with profile.read() as connection:
        return [
            [tuple(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY id")]  # noqa: S608
            for table in ("accounts", "transactions")
        ]


def test_recovery_key_sets_a_new_password(app, client, store):
    created = client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
    recovery_key = created.json()["recovery_key"]
    home = app.state.sign_in.opened()
    add_account(home, "Home Checking")
    with home.change() as connection:
        connection.execute(
            "INSERT INTO transactions (account_id, posted_on, description, amount_minor, currency)"
            " VALUES (1, '2026-11-30', 'Paycheck', 285000, 'USD')"
        )
    before = _contents(home)
    client.delete("/api/profiles/open")

    # A key that is not the profile's: refused, and the file is unchanged.
    untouched = store.path("home").read_bytes()
    refused = _reset(client, "home", OTHER_PASSWORD, locks.new_recovery_key())
    assert refused.status_code == 403
    assert refused.json() == {"detail": "That recovery key does not open the profile."}
    assert store.path("home").read_bytes() == untouched
    assert _status(client)["profile"] is None
    # A key that cannot be a key at all says what is wrong with it.
    refused = _reset(client, "home", OTHER_PASSWORD, recovery_key[:-1])
    assert refused.status_code == 400 and "has 31" in refused.json()["detail"]
    assert _reset(client, "home", OTHER_PASSWORD).status_code == 400
    assert store.path("home").read_bytes() == untouched
    # No wait is set by a wrong recovery key: it cannot be guessed.
    assert store.attempts.count("home") == 0

    # The right key, typed loosely: lower case, no hyphens, with spaces.
    loosely = "  " + recovery_key.lower().replace("-", " ") + " "
    done = _reset(client, "home", OTHER_PASSWORD, loosely)
    assert done.status_code == 200
    assert done.json()["profile"] == "home", "the profile is open after a reset"
    assert _contents(app.state.sign_in.opened()) == before, "the same accounts and transactions"
    client.delete("/api/profiles/open")

    # The new password opens it and the earlier one is refused.
    assert sign_in(client, "home", PASSWORD).status_code == 403
    store.attempts.clear("home")
    assert sign_in(client, "home", OTHER_PASSWORD).status_code == 200
    assert _contents(app.state.sign_in.opened()) == before
    client.delete("/api/profiles/open")

    # The recovery key is unchanged: it works again.
    assert _reset(client, "home", PASSWORD, recovery_key).status_code == 200
    client.delete("/api/profiles/open")
    assert sign_in(client, "home", PASSWORD).status_code == 200

    # A reset clears a wait earned by wrong passwords, and works on the open profile.
    client.delete("/api/profiles/open")
    assert sign_in(client, "home", WRONG_PASSWORD).json()["wait_seconds"] == 2
    assert sign_in(client, "home", PASSWORD).status_code == 429
    assert _reset(client, "home", OTHER_PASSWORD, recovery_key).status_code == 200
    assert _reset(client, "home", PASSWORD, recovery_key).status_code == 200
    assert _status(client)["profile"] == "home"
    assert _reset(client, "missing", PASSWORD, recovery_key).status_code == 404


# -- requirements 8.10 and 8.11 ---------------------------------------------------


def test_windows_account_sets_a_new_password(store, credentials):
    # Windows' own prompt is replaced by a stand-in whose answers the test sets.
    answers, asked = [], []

    def windows_confirms(name):
        asked.append(name)
        return answers.pop(0)

    engine = create_app(store=store, confirm_windows=windows_confirms)
    client = enter(engine)
    try:
        client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
        home = engine.state.sign_in.opened()
        add_account(home, "Home Checking")
        with home.change() as connection:
            connection.execute(
                "INSERT INTO transactions"
                " (account_id, posted_on, description, amount_minor, currency)"
                " VALUES (1, '2026-11-30', 'Paycheck', 285000, 'USD')"
            )
        before = _contents(home)
        client.delete("/api/profiles/open")

        # Windows confirms the person: the new password is set and the profile opens.
        answers.append(True)
        done = _reset(client, "home", OTHER_PASSWORD, windows_account=True)
        assert done.status_code == 200 and done.json()["profile"] == "home"
        assert asked == ["home"], "Windows was asked once, about this profile"
        assert _contents(engine.state.sign_in.opened()) == before, "the same contents"
        client.delete("/api/profiles/open")
        assert sign_in(client, "home", PASSWORD).status_code == 403
        store.attempts.clear("home")
        assert sign_in(client, "home", OTHER_PASSWORD).status_code == 200
        assert _contents(engine.state.sign_in.opened()) == before
        client.delete("/api/profiles/open")

        # The prompt is cancelled or failed: refused, and nothing is changed.
        untouched = store.path("home").read_bytes()
        answers.append(False)
        declined = _reset(client, "home", PASSWORD, windows_account=True)
        assert declined.status_code == 403
        assert declined.json() == {
            "detail": "Windows did not confirm that it is you, so the password was not changed."
        }
        assert store.path("home").read_bytes() == untouched
        assert _status(client)["profile"] is None
        assert sign_in(client, "home", OTHER_PASSWORD).status_code == 200
        client.delete("/api/profiles/open")

        # An engine that was handed no prompt declines every such reset.
        bare = create_app(store=store)
        refused = _reset(enter(bare), "home", PASSWORD, windows_account=True)
        assert refused.status_code == 403 and "did not confirm" in refused.json()["detail"]

        # The file on a PC where this Windows account has never opened it: Credential
        # Manager holds nothing for the profile. Refused, and Windows is not even asked.
        credentials.clear()
        asked.clear()
        elsewhere = _reset(client, "home", PASSWORD, windows_account=True)
        assert elsewhere.status_code == 403
        assert elsewhere.json() == {"detail": locks.NOT_ON_THIS_PC}
        assert "recovery key" in locks.NOT_ON_THIS_PC
        assert asked == [] and store.path("home").read_bytes() == untouched

        # Opened there with its password for the first time: from then on the
        # Windows account can reset it on that PC too.
        assert sign_in(client, "home", OTHER_PASSWORD).status_code == 200
        header = engine.state.sign_in.opened().header
        assert locks.credential_name(header["profile_id"]) in credentials
        assert _contents(engine.state.sign_in.opened()) == before
        client.delete("/api/profiles/open")
        answers.append(True)
        assert _reset(client, "home", PASSWORD, windows_account=True).status_code == 200
        assert asked == ["home"]
        client.delete("/api/profiles/open")
        assert sign_in(client, "home", PASSWORD).status_code == 200
        client.delete("/api/profiles/open")

        # A secret that is this PC's but does not fit the file (the file was last
        # opened on another PC) is treated the same way.
        name = locks.credential_name(header["profile_id"])
        credentials[name] = format.to_text(bytes(32))
        assert _reset(client, "home", OTHER_PASSWORD, windows_account=True).status_code == 403
        assert sign_in(client, "home", PASSWORD).status_code == 200
        client.delete("/api/profiles/open")
        answers.append(True)
        assert _reset(client, "home", OTHER_PASSWORD, windows_account=True).status_code == 200
        client.delete("/api/profiles/open")

        # A profile made without a Windows lock stays without one, and says so.
        store.create("plain", PASSWORD, windows=False)[0].close()
        assert sign_in(client, "plain", PASSWORD).status_code == 200
        assert engine.state.sign_in.opened().header["locks"]["windows"] is None
        client.delete("/api/profiles/open")
        assert _reset(client, "plain", OTHER_PASSWORD, windows_account=True).status_code == 403
        assert _reset(client, "missing", PASSWORD, windows_account=True).status_code == 404
    finally:
        engine.state.sign_in.lock()


def test_opening_is_not_stopped_when_the_windows_lock_cannot_be_renewed(
    store, credentials, monkeypatch
):
    make_profile(store, "home", "Home Checking")
    credentials.clear()

    def unavailable(name, value):
        raise secrets.Unavailable("Credential Manager is not answering")

    monkeypatch.setattr(secrets, "set_secret", unavailable)
    home = store.open("home", PASSWORD)
    try:
        assert account_names(home) == ["Home Checking"]
        assert not locks.windows_lock_opens(home.header)
    finally:
        home.close()


# -- requirement 8.9 ------------------------------------------------------------


def test_recovery_key_can_be_replaced(app, client, store, data_dir, monkeypatch, capsys):
    earlier = make_profile(store, "home", "Home Checking")
    monkeypatch.setattr(launcher, "ProfileStore", lambda: store)
    typed = []

    def ask(prompt):
        typed.append(prompt)
        return PASSWORD

    monkeypatch.setattr(launcher.getpass, "getpass", ask)

    # The owner's command: it asks for the profile's password and prints the new key once.
    launcher.main(["profile", "new-recovery-key", "home"])
    printed = capsys.readouterr().out
    assert typed == ["Password for home: "]
    keys = [line.strip() for line in printed.splitlines() if KEY_FORM.fullmatch(line.strip())]
    assert len(keys) == 1
    replacement = keys[0]
    assert replacement != earlier
    assert PASSWORD not in printed

    # The earlier key is refused for the file as it now is; the new key sets a new password.
    assert _reset(client, "home", OTHER_PASSWORD, earlier).status_code == 403
    assert sign_in(client, "home", PASSWORD).status_code == 200, "the password was not changed"
    client.delete("/api/profiles/open")
    done = _reset(client, "home", OTHER_PASSWORD, replacement)
    assert done.status_code == 200
    assert account_names(app.state.sign_in.opened()) == ["Home Checking"]
    client.delete("/api/profiles/open")

    # The command needs the password: a wrong one changes nothing and earns the wait.
    before = store.path("home").read_bytes()
    with pytest.raises(SystemExit, match="does not open the home profile"):
        launcher.main(["profile", "new-recovery-key", "home"])
    assert store.path("home").read_bytes() == before
    assert store.attempts.count("home") == 1
    with pytest.raises(SystemExit, match="Wait 2 seconds"):
        launcher.main(["profile", "new-recovery-key", "home"])
    with pytest.raises(SystemExit, match="no profile named"):
        launcher.main(["profile", "new-recovery-key", "missing"])

    # The file holds its own id, its locks and nothing that opens them.
    header = format.read(before).header
    assert set(header) == {"profile_id", "locks"}
    assert set(header["locks"]) == {"password", "recovery", "windows"}
