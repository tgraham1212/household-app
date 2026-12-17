"""Tests of the real window: requirements 2.10, 2.12, 5.11, 5.13 to 5.18 and 10.13.

These start the built window program (window/src-tauri/target/release/Household.exe),
so windows open on the screen for a few seconds while they run. They are
skipped, with the reason, when the program has not been built or the app is
already open; with HOUSEHOLD_REQUIRE_WINDOW=1 (set on GitHub) they fail instead.

Build the program with:  npm --prefix window run build
"""

import contextlib
import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest
import window_tools as tools
from household import demo
from household.profiles import ProfileStore
from household.protection import locks
from protection_tools import TEST_COST

REQUIRE_WINDOW = "HOUSEHOLD_REQUIRE_WINDOW"
# The windows Windows reports for every start: two unseen 16-pixel helpers (the
# one-copy add-on's, and Tauri's own) and the app window.
EVERY_START_HAS = ["HouseholdApp-sic", "Tao Thread Event Target", tools.WINDOW_CLASS]

pytestmark = pytest.mark.skipif(
    sys.platform != "win32", reason="The window program is a Windows program."
)


@pytest.fixture(scope="module", autouse=True)
def ready(tmp_path_factory):
    """Run only with a built program and no copy of the app open; keep the owner's window place."""
    problem = None
    if not tools.EXE.is_file():
        problem = "The window program is not built. Build it with: npm --prefix window run build"
    elif tools.app_is_open():
        # A second copy hands over to the first, so a test's start would go to the open app.
        problem = "The Household app is open. Close it, then run the window tests again."
    if problem and os.environ.get(REQUIRE_WINDOW) == "1":
        pytest.fail(problem)
    if problem:
        pytest.skip(problem)
    with tools.owner_window_place_kept():
        if os.environ.get("CI") == "true":
            _warm_up(tmp_path_factory.mktemp("warm-up"))
        yield


def _warm_up(data_dir):
    """On CI only, start the program once, untimed, before the timed tests.

    On a fresh GitHub runner the first start of the browser part (WebView2) loads it from
    disk and took 30 seconds in December 2026; later starts took under 25. The owner's PC
    has WebView2 loaded already, as Edge uses it. So the timed tests measure a start like
    the owner's, and this one is not timed.
    """
    running = tools.start(tools.EXE, data_dir)
    try:
        with contextlib.suppress(AssertionError):
            tools.wait_until(running.windows, tools.LATE_SECONDS, "the warm-up showed no window.")
    finally:
        running.end()
        tools.STATE_FILE.unlink(missing_ok=True)


@pytest.fixture
def start(data_dir):
    """Start the window program on a throwaway data folder; end every start afterwards."""
    data_dir.mkdir(parents=True, exist_ok=True)
    tools.STATE_FILE.unlink(missing_ok=True)
    starts = []

    def start_program(exe=tools.EXE, **settings):
        starts.append(tools.start(exe, data_dir, **settings))
        return starts[-1]

    yield start_program
    for running in starts:
        running.end()


def _status_without_a_session(port: int) -> int:
    """What the engine answers to a request that carries no session key."""
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with direct.open(f"http://{tools.THIS_PC}:{port}/api/status", timeout=3) as answer:
            return answer.status
    except urllib.error.HTTPError as refused:
        return refused.code


def _nothing_left(family: dict[int, str], port: int):
    def check():
        return not tools.still_running(family) and not tools.accepts_connections(port)

    return check


# -- requirement 5.11 ----------------------------------------------------------


def test_window_opens_on_the_engine(start):
    began = time.monotonic()
    running = start()

    # Scenario: The window program is started
    window = running.window()
    port = running.engine_port()
    engine_address = f"http://{tools.THIS_PC}:{port}/"

    pages = running.shows(engine_address)
    limit = tools.OPEN_SECONDS  # 10 seconds on a PC; more on GitHub's slower runners
    took = time.monotonic() - began
    assert took <= limit, f"the window and its screen were up within {limit:g} seconds"
    assert tools.text_of(window) == "Household"
    assert len(running.windows()) == 1
    assert [(page["url"], page["title"]) for page in pages] == [(engine_address, "Household")]
    # It opens on the sign-in screen, with no profile open (requirement 8.3).
    screen = running.page()
    screen.wait_for_button("Sign in")
    assert not screen.has_button("Lock")
    screen.close()

    # Scenario: The engine's address is checked
    assert tools.listeners(running.engine()) == [(tools.THIS_PC, port)]
    assert port >= 1024
    # It is the keyed engine: nobody but the window gets an answer from it.
    assert _status_without_a_session(port) == 401


# -- requirement 5.13 ----------------------------------------------------------


@pytest.mark.parametrize("ending", ["closed normally", "ended by force"])
def test_engine_stops_however_the_window_ends(start, ending):
    running = start()
    window = running.window()
    port = running.engine_port()
    family = running.started()
    assert running.engine(), "an engine was started"
    assert any(name == "msedgewebview2.exe" for name in family.values())
    assert tools.accepts_connections(port)

    if ending == "closed normally":
        tools.ask_to_close(window)
    else:
        running.end_by_force()

    assert running.has_ended(seconds=5), "the window program ended"
    tools.wait_until(
        _nothing_left(family, port),
        5,
        f"still running: {tools.still_running(family)}; "
        f"port {port} answering: {tools.accepts_connections(port)}",
    )


# -- requirement 5.14 ----------------------------------------------------------


def test_second_start_hands_over_to_the_first(start):
    first = start()
    window = first.window()
    # A start is over once the screen is up; only then is there a window to bring forward.
    first.shows(f"http://{tools.THIS_PC}:{first.engine_port()}/")
    tools.minimize(window)
    tools.wait_until(lambda: tools.is_minimized(window), 5, "the window did not minimize.")

    second = start()

    assert second.has_ended(seconds=5), "the second copy ended"
    assert second.process.returncode == 0
    tools.wait_until(
        lambda: not tools.is_minimized(window), 5, "the open window did not come back up."
    )
    tools.wait_until(lambda: tools.in_front() == window, 5, "the open window is not in front.")

    def only_the_first_is_left():
        table = tools.programs()
        return [pid for pid, (_, name) in table.items() if name == tools.PROGRAM] == [first.pid]

    # Windows can go on listing a program for a moment after it has ended.
    tools.wait_until(
        only_the_first_is_left,
        5,
        f"a copy other than the first (id {first.pid}) is running; the second was id {second.pid}.",
    )
    assert len(first.windows()) == 1
    # One engine: the first copy's. (It shows as two programs, because the
    # Python in a virtual environment is a small starter for the real one.)
    assert len(tools.listeners(first.engine())) == 1
    assert second.started() == {}


# -- requirement 5.17 ----------------------------------------------------------


def test_window_reopens_where_it_was_left(start):
    # Scenario: The app is started for the first time
    assert not tools.STATE_FILE.exists()
    first = start()
    window = first.window()
    first.shows(f"http://{tools.THIS_PC}:{first.engine_port()}/")
    assert tools.content_size(window) == (1280, 800)

    # Scenario: The owner shrinks the window
    assert tools.smallest_content_size(window) == (1100, 700)

    # Scenario: The window is moved, closed and reopened
    tools.move(window, 180, 140, 1320, 840)
    assert tools.box(window) == (180, 140, 1320, 840)
    tools.ask_to_close(window)
    assert first.has_ended(seconds=5)

    again = start()  # the remembered place is cleared before each test, not each start
    # It is there from the moment it appears: the window does not open elsewhere and jump.
    assert tools.box(again.window()) == (180, 140, 1320, 840)


def test_window_opens_on_a_screen_when_its_remembered_place_is_gone(start):
    """A place remembered from a second screen that is no longer attached is not used."""
    tools.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    remembered = {
        "width": 1304, "height": 801, "x": 30000, "y": 30000, "prev_x": 30000, "prev_y": 30000,
        "maximized": False, "visible": True, "decorated": True, "fullscreen": False,
    }  # fmt: skip
    tools.STATE_FILE.write_text(json.dumps({"main": remembered}))

    window = start().window()

    assert tools.is_on_a_screen(window), f"the window opened at {tools.box(window)}"


# -- requirement 5.18 ----------------------------------------------------------


def _one_message(running, seconds, what):
    found = tools.wait_until(running.messages, seconds, what)
    assert len(found) == 1
    return found[0]


def test_failed_start_shows_a_message(start, stand_in_program):
    # Scenario: The engine does not start
    began = time.monotonic()
    running = start(stand_in_program, WINDOW_PROBE_MODE="silent")
    family = tools.wait_until(running.started, 10, "the stand-in engine was not started.")
    message = _one_message(running, 25, "no message appeared for an engine that never answers.")
    waited = time.monotonic() - began
    assert 15 <= waited <= 20, f"the message came after {waited:.1f} seconds"
    said = tools.message_text(message)
    assert "The Household engine did not start." in said
    assert "It had not answered after 15 seconds." in said
    assert "The stand-in engine is staying silent, as the test asked." in said, "its last words"
    assert tools.text_of(message) == "Household"
    assert running.windows() == [], "0 app windows are shown"

    tools.ask_to_close(message)

    assert running.has_ended(seconds=5)
    assert running.process.returncode == 1
    tools.wait_until(
        lambda: not tools.still_running(family), 5, f"left running: {tools.still_running(family)}"
    )

    # Scenario: The engine stops while the window is open
    running = start(stand_in_program)
    running.window()
    tools.wait_until(running.pages, tools.OPEN_SECONDS, "the window loaded no page.")
    for pid in running.engine():
        tools.end_program(pid)

    message = _one_message(running, 5, "no message appeared after the engine stopped.")
    assert "The Household engine has stopped" in tools.message_text(message)
    assert not running.has_ended(), "the window program waits for the message to be closed"

    tools.ask_to_close(message)

    assert running.has_ended(seconds=5)
    assert running.process.returncode == 1


# -- the stand-in engine: what a page in the window can do ---------------------


@pytest.fixture(scope="module")
def stand_in_program(tmp_path_factory):
    """A copy of the window program inside an app folder whose engine is the stand-in."""
    return tools.make_stand_in_app(tmp_path_factory.mktemp("stand-in-app"))


@pytest.fixture
def probe(start, stand_in_program, tmp_path):
    """Start the window on the stand-in engine and let its probe page run to the end."""
    report = tmp_path / "probe-report.jsonl"
    running = start(stand_in_program, WINDOW_PROBE_REPORT=str(report))
    running.window()

    def finished():
        return any(entry["step"] in ("done", "probe-failed") for entry in tools.read_report(report))

    try:
        tools.wait_until(finished, 40, "the probe page did not finish")
    except AssertionError:
        pass  # The tests say what is missing from the report.
    return running, tools.read_report(report)


def _steps(report, step):
    return [entry for entry in report if entry["step"] == step]


# -- requirement 5.15 ----------------------------------------------------------


def test_window_stays_on_the_engine_address(probe):
    running, report = probe
    port = _steps(report, "started")[0]["port"]
    engine_address = f"http://{tools.THIS_PC}:{port}/"
    assert _steps(report, "loaded")[0]["address"] == engine_address
    assert _steps(report, "done"), f"the probe page ran to its end; it got as far as {report[-1]}"

    # Scenario: A page asks to go to another address
    asked = [entry["to"] for entry in _steps(report, "leaving")]
    # Another port, another name for this PC, Tauri's own address, and an outside one.
    assert len(asked) == 4
    stayed = {entry["after"]: entry["address"] for entry in _steps(report, "still-here")}
    assert stayed == dict.fromkeys(asked, engine_address), "the page was still there each time"
    assert [page["url"] for page in running.pages()] == [engine_address]

    # Scenario: A page asks another address for a picture or for data
    wanted = _steps(report, "asked")
    assert [entry["to"] for entry in wanted] == asked
    # No picture came back. (The request for data is "answered", but by the window
    # program's own refusal: even the address that cannot exist gets that answer.)
    assert {entry["picture"] for entry in wanted} == {"failed"}

    # In both scenarios the request itself was never sent: the stand-in engine
    # listens on two of the addresses asked for, and heard nothing on either.
    assert _steps(report, "arrived") == [], "0 requests reached another address"

    # Scenario: A page asks for a new window
    assert [entry["how"] for entry in _steps(report, "open")] == ["script", "link"]
    assert len(running.windows()) == 1
    family = [running.pid, *running.started()]
    kinds = sorted(tools.class_of(window) for window in tools.visible_windows(family))
    assert kinds == EVERY_START_HAS, "0 new windows of any kind"
    assert len(running.pages()) == 1


# -- requirement 5.16 ----------------------------------------------------------


def test_page_calls_to_the_pc_are_refused(probe):
    running, report = probe
    assert _steps(report, "done"), f"the probe page ran to its end; it got as far as {report[-1]}"
    calls = {entry["command"]: entry for entry in _steps(report, "call")}

    # Scenario: A page calls a function of the PC
    for named in ("plugin:window|set_title", "plugin:fs|read_text_file", "plugin:shell|execute"):
        assert named in calls, f"the probe asked for {named}"
    assert len(calls) >= 10
    answered = {command: entry["outcome"] for command, entry in calls.items()}
    assert set(answered.values()) <= {"refused", "no-bridge"}, answered

    # Nothing on the PC changed: same title, same size, one window, no new program.
    window = running.window()
    assert tools.text_of(window) == "Household"
    assert tools.content_size(window) == (1280, 800)
    assert len(running.windows()) == 1
    assert set(running.started().values()) <= {
        *tools.ENGINE_PROGRAMS,
        "msedgewebview2.exe",
        "conhost.exe",
    }


# -- requirement 2.10 ----------------------------------------------------------

# The latest connection the browser part was found to make on its own came 61
# seconds after a start (docs/desktop-window.md), so each start is watched past that.
WATCHED_FOR = 75


def test_running_window_makes_no_outside_connection(start):
    """A first-ever start and then an everyday start, each watched from its beginning.

    The browser part behaves differently once the folder it keeps its files in
    exists, so both kinds of start are watched. This test takes two and a half
    minutes.
    """
    for kind in ("first-ever", "everyday"):
        # An ordinary start, without the debugging port the other tests open.
        running = start(WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="")
        seen = tools.watch(running, WATCHED_FOR)
        assert running.process.poll() is None, f"the {kind} start ended while it was watched"
        running.end()

        connections = [
            f"{seen['programs'].get(pid, '?')} to {address} port {port}, {when} s after the start"
            for (pid, address, port), when in seen["connections"].items()
        ]
        assert connections == [], f"the {kind} start connected to other computers: {connections}"
        assert "msedgewebview2.exe" in seen["programs"].values(), "the browser part was watched"


# -- requirement 2.12 ----------------------------------------------------------

# Invented values, each typed in one place only, so a copy found afterwards says where
# it was typed.
FIRST_PASSWORD = "first-password-zqxj-4410"
WRONG_PASSWORD = "wrong-password-zqxj-7731"
REFUSED_PASSWORD = "refused-password-zqxj-2958"
SECOND_PASSWORD = "second-password-zqxj-6603"


def _open_on_the_screen(start):
    running = start()
    window = running.window()
    running.shows(f"http://{tools.THIS_PC}:{running.engine_port()}/")
    return running, window, running.page()


def _close(running, window, page):
    # A moment for the browser part to write down whatever it means to keep.
    time.sleep(2)
    page.close()
    family = running.started()
    tools.ask_to_close(window)
    assert running.has_ended(seconds=10), "the window program ended"
    tools.wait_until(
        lambda: not tools.still_running(family), 10, "the browser part is still running."
    )


def _saved_passwords(browser_folder) -> int:
    """How many passwords the browser part has saved. It keeps them encrypted, so a
    search for their text would not see them; its own list of them is counted instead."""
    total = 0
    for file in browser_folder.rglob("Login Data*"):
        if file.name.endswith("-journal"):
            continue
        with contextlib.closing(sqlite3.connect(f"{file.as_uri()}?mode=ro", uri=True)) as saved:
            total += saved.execute("SELECT COUNT(*) FROM logins").fetchone()[0]
    return total


def _form_values_recorded(browser_folder) -> dict[str, int]:
    """The browser part's own records of values typed into forms, by table, where any.

    It records a password as a short fingerprint, not as text, so a search for
    the text would not see it; any record at all of a form value is counted.
    """
    recorded = {}
    for file in browser_folder.rglob("Web Data"):
        with contextlib.closing(sqlite3.connect(f"{file.as_uri()}?mode=ro", uri=True)) as kept:
            listed = kept.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            tables = [name for (name,) in listed]
            for table in tables:
                if "autofill" not in table:
                    continue
                columns = [row[1] for row in kept.execute(f'PRAGMA table_info("{table}")')]
                rows = kept.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]  # noqa: S608
                if "value" in columns and rows:
                    recorded[table] = rows
    return recorded


def test_typed_values_are_not_kept(start, data_dir):
    # A profile for the window's own engine to open. It is made without a Windows lock,
    # as the demo profile is, so the test leaves nothing in Credential Manager.
    home, recovery_key = ProfileStore(cost=TEST_COST).create("home", FIRST_PASSWORD, windows=False)
    home.close()
    refused_key = locks.new_recovery_key()
    browser_folder = data_dir / "window"
    typed = {
        "the wrong password typed on the sign-in screen": WRONG_PASSWORD,
        "the recovery key that was refused": refused_key,
        "the new password that was refused with it": REFUSED_PASSWORD,
        "the profile's recovery key": recovery_key,
        "the profile's recovery key without its hyphens": recovery_key.replace("-", ""),
        "the new password": SECOND_PASSWORD,
    }

    # Scenario: Values are typed and the window is closed
    running, window, page = _open_on_the_screen(start)
    page.wait_for_button("Sign in")
    tools.type_into(page, window, "Password", WRONG_PASSWORD)
    tools.press(window, "enter")
    page.wait_for("That password does not open the home profile.")

    page.choose("Forgot the password?")
    tools.type_into(page, window, "Recovery key", refused_key)
    tools.type_into(page, window, "New password", REFUSED_PASSWORD)
    tools.type_into(page, window, "New password again", REFUSED_PASSWORD)
    tools.press(window, "enter")
    page.wait_for("That recovery key does not open the profile.")

    # Once more with values that are accepted, which is when a browser records a form.
    page.choose("Back to sign in")
    page.choose("Forgot the password?")
    tools.type_into(page, window, "Recovery key", recovery_key)
    tools.type_into(page, window, "New password", SECOND_PASSWORD)
    tools.type_into(page, window, "New password again", SECOND_PASSWORD)
    tools.press(window, "enter")
    page.wait_for_button("Lock")  # the profile is open

    # And on the locked screen.
    page.choose("Lock")
    page.wait_for("home is locked")
    tools.type_into(page, window, "Password", SECOND_PASSWORD)
    tools.press(window, "enter")
    page.wait_for_button("Lock")
    _close(running, window, page)

    searched = [path for path in browser_folder.rglob("*") if path.is_file()]
    assert len(searched) > 20, f"the browser part's folder was searched ({len(searched)} files)"
    assert tools.copies_kept(browser_folder, typed) == {}
    assert _form_values_recorded(browser_folder) == {}

    # Scenario: A password is typed and the window is closed
    running, window, page = _open_on_the_screen(start)
    page.wait_for_button("Sign in")
    family = {running.pid, *running.started()}
    before = set(tools.visible_windows(family))
    tools.type_into(page, window, "Password", SECOND_PASSWORD)
    tools.press(window, "enter")
    page.wait_for_button("Lock")
    # An offer to save the password would be a window of the browser part's own.
    seen, end = set(), time.monotonic() + 3
    while time.monotonic() < end:
        seen.update(tools.visible_windows({running.pid, *running.started()}))
        time.sleep(0.1)
    assert seen - before == set(), "the window opened nothing new after the password was sent"
    _close(running, window, page)

    assert tools.copies_kept(browser_folder, typed) == {}
    assert _form_values_recorded(browser_folder) == {}
    assert _saved_passwords(browser_folder) == 0


# -- requirements 10.13, 7.19, 11.23, 12.29 and 13.8 -------------------------------


def _open(page, nav: str, name: str) -> None:
    """Click a section tab ("Sections") or a view ("Views") by its name."""
    page.evaluate(
        f'[...document.querySelectorAll("nav[aria-label={nav}] a")]'
        f'.find((link) => link.textContent === "{name}").click()'
    )


def test_demo_profile_opens_on_the_overview(start):
    """A real start and sign-in to the demo shows the Overview for the month to date, then
    its accounts, its investments, its net worth and debts and its real estate, and nothing
    leaves this PC."""
    demo.build(ProfileStore())
    shown = [name for _, name, *_ in demo.generate()["accounts"]]
    running = start()
    outside: dict[tuple[int, str, int], float] = {}
    began, done = time.monotonic(), threading.Event()

    def watch():
        names = {running.pid: tools.PROGRAM}
        while not done.is_set():
            names.update(running.started())
            for found in tools.outside_connections(names):
                outside.setdefault(found, round(time.monotonic() - began, 1))
            # Five looks a second leave the browser part room to start on a small machine;
            # the encrypted connections a browser makes stay open far longer than that.
            time.sleep(0.2)

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    try:
        window = running.window(seconds=30)
        # A first start of the browser part is slow on GitHub's machines.
        running.shows(f"http://{tools.THIS_PC}:{running.engine_port()}/", seconds=30)
        page = running.page()
        page.wait_for_button("Sign in")
        tools.type_into(page, window, "Password", demo.DEMO_PASSWORD)
        tools.press(window, "enter")

        # The app opens on the Overview with the month to date chosen (requirements 7.19, 11.23).
        page.wait_for("Coming up", seconds=30)
        for words in ("Net worth", "Spent so far", "Left at month end", "Spending by group"):
            assert page.says(words), f"the Overview shows {words!r}"
        pressed = page.evaluate(
            'document.querySelector(\'[aria-label="Month to date"]\').getAttribute("aria-pressed")'
        )
        assert pressed == "true", "the month to date is the period chosen"

        # Scenario: Accounts of several kinds (requirement 10.13), under Assets.
        _open(page, "Sections", "Assets")
        page.wait_for(shown[0])
        for name in shown:
            assert page.says(name), f"the accounts view lists {name!r}"
        for heading in ("Checking", "Savings", "Credit cards", "Investments", "Loans"):
            assert page.says(heading), f"the accounts view has the {heading!r} group"
        assert page.has_button("Refresh") is False, "the demo has no connection to refresh"
        assert page.has_button("Lock")

        # Investments has Holdings, Performance and Trades, worked out from the demo's own
        # activity and prices (requirement 12.29).
        _open(page, "Sections", "Investments")
        page.wait_for("rolled up across accounts", seconds=30)
        for words in ("Largest", "Total"):
            assert page.says(words), f"Holdings shows {words!r}"
        _open(page, "Views", "Performance")
        page.wait_for("S&P 500, for comparison", seconds=30)
        for words in ("Price changes", "By account"):
            assert page.says(words), f"Performance shows {words!r}"
        _open(page, "Views", "Trades")
        page.wait_for("Trades sold", seconds=30)
        for words in ("Taxes on trades", "Long term soon", "By group"):
            assert page.says(words), f"Trades shows {words!r}"

        # Assets has Net worth and Debts, and Settings has Real estate, all worked out on
        # this PC: opening them asks RentCast and Zillow nothing (requirement 13.8).
        _open(page, "Sections", "Assets")
        _open(page, "Views", "Net worth")
        page.wait_for("What moved it", seconds=30)
        for words in ("By kind", "Home values: Zillow"):
            assert page.says(words), f"Net worth shows {words!r}"
        _open(page, "Views", "Debts")
        page.wait_for("Paid off", seconds=30)
        assert page.says("Credit cards"), "Debts lists the cards"
        page.evaluate('document.querySelector("button[aria-label=Settings]").click()')
        _open(page, "Views", "Real estate")
        page.wait_for("Add a property", seconds=30)
        assert page.says("Grows, typical"), "Real estate shows each property's figures"
        time.sleep(5)  # a few seconds on the screen, still watched
        page.close()
    finally:
        done.set()
        watcher.join(timeout=5)
    assert outside == {}, f"the start and sign-in connected to other computers: {outside}"


# -- the tests' own tools ------------------------------------------------------


def test_the_tools_find_what_a_program_started():
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])  # noqa: S603
    try:
        tools.wait_until(lambda: len(tools.started_by(child.pid)) >= 1, 10, "no real Python yet.")
        family = tools.started_by(os.getpid())
        # The Python in a virtual environment is a small starter for the real one.
        assert family[child.pid] in tools.ENGINE_PROGRAMS
        assert set(tools.started_by(child.pid).values()) <= {*tools.ENGINE_PROGRAMS, "conhost.exe"}
        assert set(tools.started_by(child.pid)) <= set(family)
    finally:
        child.kill()
        child.wait(timeout=10)


def test_a_reused_program_number_is_not_taken_for_a_parent(monkeypatch):
    # Number 500 once belonged to a program that started 600 and then ended. Now
    # it belongs to something the window program (100) started. This is what a
    # GitHub machine showed: the whole machine listed under the window program.
    listing = {
        100: (1, "Household.exe", 1_000),
        500: (100, "python.exe", 1_010),
        600: (500, "wininit.exe", 5),
        700: (600, "services.exe", 6),
        800: (500, "python.exe", 1_020),
    }
    monkeypatch.setattr(tools, "_listing", lambda: listing)

    assert tools.started_by(100) == {500: "python.exe", 800: "python.exe"}
