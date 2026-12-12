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
