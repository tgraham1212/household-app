"""Tests of the real window: requirements 5.11 and 5.13 to 5.18.

These start the built window program (window/src-tauri/target/release/Household.exe),
so windows open on the screen for a few seconds while they run. They are
skipped, with the reason, when the program has not been built or the app is
already open; with HOUSEHOLD_REQUIRE_WINDOW=1 (set on GitHub) they fail instead.

Build the program with:  npm --prefix window run build
"""

import os
import sys
import time
import urllib.error
import urllib.request

import pytest
import window_tools as tools

REQUIRE_WINDOW = "HOUSEHOLD_REQUIRE_WINDOW"
# The windows Windows reports for every start: two unseen 16-pixel helpers (the
# one-copy add-on's, and Tauri's own) and the app window.
EVERY_START_HAS = ["HouseholdApp-sic", "Tao Thread Event Target", tools.WINDOW_CLASS]

pytestmark = pytest.mark.skipif(
    sys.platform != "win32", reason="The window program is a Windows program."
)


@pytest.fixture(scope="module", autouse=True)
def ready():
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
        yield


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
    window = running.window(seconds=10)
    port = running.engine_port()
    engine_address = f"http://{tools.THIS_PC}:{port}/"

    def loaded():
        pages = running.pages()
        return pages if pages and pages[0]["url"] == engine_address else None

    pages = tools.wait_until(loaded, 10, f"the window has not loaded {engine_address}")
    assert time.monotonic() - began <= 10, "the window and its screen were up within 10 seconds"
    assert tools.text_of(window) == "Household"
    assert len(running.windows()) == 1
    assert [(page["url"], page["title"]) for page in pages] == [(engine_address, "Household")]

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
