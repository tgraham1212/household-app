"""Requirement 8.12: the open profile closes when Windows is locked or the PC sleeps.

A test cannot lock the PC or put it to sleep, so these deliver Windows' own
notices to the listener's hidden window, the way Windows does, and to its
sleep callback. The real thing is a demonstration with the owner
(docs/inspection-checklist.md, "App locks with the PC").
"""

import ctypes
import sys
import time
from ctypes import wintypes

import pytest
from household import launcher
from household.protection import pc_lock, windows_confirm
from protection_tools import PASSWORD, make_profile, sign_in

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the app targets Windows")

UNLOCKED, REMOTE_DISCONNECT = 8, 4
WOKEN = 7


def _deliver(listener, message, detail):
    """Hand the hidden window a message and wait until it has dealt with it."""
    user32 = ctypes.WinDLL("user32")
    user32.SendMessageW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    user32.SendMessageW(listener.window, message, detail, 0)


@pytest.fixture
def heard():
    notices = []
    listener = pc_lock.Listener(notices.append)
    assert listener.start(), "Windows registered the hidden window for session notices"
    yield listener, notices
    listener.stop()
    assert listener.window is None


def test_profile_closes_when_windows_says_locked_or_asleep(heard, store, app, client):
    listener, notices = heard

    # The listener tells the two notices apart from everything else Windows sends.
    _deliver(listener, pc_lock.WM_WTSSESSION_CHANGE, UNLOCKED)
    _deliver(listener, pc_lock.WM_WTSSESSION_CHANGE, REMOTE_DISCONNECT)
    _deliver(listener, pc_lock.WM_POWERBROADCAST, WOKEN)
    assert notices == []
    _deliver(listener, pc_lock.WM_WTSSESSION_CHANGE, pc_lock.SESSION_LOCKED)
    _deliver(listener, pc_lock.WM_POWERBROADCAST, pc_lock.ABOUT_TO_SLEEP)
    assert notices == [pc_lock.LOCKED, pc_lock.ASLEEP]
    # Sleep is also heard through the callback that needs no window.
    listener._power_callback(None, pc_lock.ABOUT_TO_SLEEP, None)
    listener._power_callback(None, WOKEN, None)
    assert notices == [pc_lock.LOCKED, pc_lock.ASLEEP, pc_lock.ASLEEP]

    # Connected to the engine as the launcher connects it, each notice closes the profile.
    make_profile(store, "home", "Home Checking")
    watching = pc_lock.lock_with_the_pc(app.state.sign_in)
    try:
        for message, detail in (
            (pc_lock.WM_WTSSESSION_CHANGE, pc_lock.SESSION_LOCKED),
            (pc_lock.WM_POWERBROADCAST, pc_lock.ABOUT_TO_SLEEP),
        ):
            assert sign_in(client, "home").status_code == 200
            home = app.state.sign_in.opened()
            _deliver(watching, message, detail)
            assert home.closed, "the engine holds no open profile"
            assert app.state.sign_in.open_name is None
        # A notice with nothing open changes nothing.
        _deliver(watching, pc_lock.WM_WTSSESSION_CHANGE, pc_lock.SESSION_LOCKED)
        assert app.state.sign_in.locked_name == "home"
    finally:
        watching.stop()


def test_status_reports_locked_within_5_seconds_of_a_notice(store, app, client):
    make_profile(store, "home")
    watching = pc_lock.lock_with_the_pc(app.state.sign_in)
    try:
        assert sign_in(client, "home").status_code == 200
        began = time.monotonic()
        _deliver(watching, pc_lock.WM_WTSSESSION_CHANGE, pc_lock.SESSION_LOCKED)
        status = client.get("/api/status").json()
        assert time.monotonic() - began < 5
        assert status["profile"] is None and status["locked"] == "home"
        # Unlocking Windows does not open it again: the password does.
        _deliver(watching, pc_lock.WM_WTSSESSION_CHANGE, UNLOCKED)
        assert client.get("/api/status").json()["locked"] == "home"
        assert sign_in(client, "home", PASSWORD).status_code == 200
    finally:
        watching.stop()


def test_an_hour_without_a_notice_leaves_the_profile_open(store, app, client, clock):
    make_profile(store, "home")
    watching = pc_lock.lock_with_the_pc(app.state.sign_in)
    try:
        assert sign_in(client, "home").status_code == 200
        clock.advance(60 * 60)  # 60 minutes on the engine's clock: there is no idle timer
        status = client.get("/api/status").json()
        assert status["profile"] == "home" and status["locked"] is None
    finally:
        watching.stop()


def test_a_failing_handler_does_not_end_the_listener():
    calls = []

    def handler(notice):
        calls.append(notice)
        raise RuntimeError("the handler failed")

    listener = pc_lock.Listener(handler)
    assert listener.start()
    try:
        _deliver(listener, pc_lock.WM_WTSSESSION_CHANGE, pc_lock.SESSION_LOCKED)
        _deliver(listener, pc_lock.WM_WTSSESSION_CHANGE, pc_lock.SESSION_LOCKED)
        assert calls == [pc_lock.LOCKED, pc_lock.LOCKED]
    finally:
        listener.stop()


def test_the_engine_starts_listening_and_asks_windows_itself(started, monkeypatch):
    seen = []
    real = pc_lock.lock_with_the_pc

    def watched(state):
        seen.append(state)
        return real(state)

    monkeypatch.setattr(pc_lock, "lock_with_the_pc", watched)
    launcher.start("127.0.0.1", 8321, open_screen=False)

    assert seen == [started["app"].state.sign_in]
    # The engine the launcher builds is handed Windows' own prompt; tests never are.
    assert started["app"].state.sign_in._confirm_windows is windows_confirm.confirm


def test_the_prompt_asks_for_the_result_windows_documents():
    # The id of "an operation ending in a verification result", worked out by Windows'
    # published rule; the rule itself is checked against a well-known id.
    assert str(windows_confirm.operation_id("b1")) == "cdb5efb3-5788-509d-9be1-71ccb8a3362a"
    assert str(windows_confirm._VERIFICATION) == "fd596ffd-2318-558f-9dbe-d21df43764a5"


def test_anything_but_verified_is_a_no(monkeypatch):
    for answer in (1, 2, 3, 4, 5, 6, None):  # every other answer, and none in time
        monkeypatch.setattr(windows_confirm, "_ask", lambda message, seconds, a=answer: a)
        assert windows_confirm.confirm("home") is False

    def refuses(message, seconds):
        raise OSError("Windows Hello is not available")

    monkeypatch.setattr(windows_confirm, "_ask", refuses)
    assert windows_confirm.confirm("home") is False
    said = []
    monkeypatch.setattr(windows_confirm, "_ask", lambda message, seconds: said.append(message) or 0)
    assert windows_confirm.confirm("home") is True
    assert "home" in said[0]
