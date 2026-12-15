from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient
from household import config, net, secrets
from household.api import create_app
from household.profiles import ProfileStore
from plaid_double import CLIENT_ID, SECRET, PlaidDouble
from protection_tools import TEST_COST, Clock
from rentcast_double import HOST as RENTCAST_HOST
from rentcast_double import KEY as RENTCAST_KEY
from rentcast_double import RentCastDouble
from tiingo_double import HOST as TIINGO_HOST
from tiingo_double import KEY as TIINGO_KEY
from tiingo_double import TiingoDouble
from zillow_double import HOST as ZILLOW_HOST
from zillow_double import ZillowDouble


@pytest.fixture(autouse=True)
def credentials(request, monkeypatch):
    """Keep tests out of Windows Credential Manager, unless marked `real_credentials`.

    Secrets set during a test are held in a dictionary and gone when it ends.
    """
    if request.node.get_closest_marker("real_credentials"):
        yield None
        return
    held: dict[str, str] = {}
    monkeypatch.setattr(secrets, "set_secret", held.__setitem__)
    monkeypatch.setattr(secrets, "get_secret", held.get)
    monkeypatch.setattr(secrets, "delete_secret", lambda name: held.pop(name, None))
    yield held


@pytest.fixture(autouse=True)
def no_outside_network(monkeypatch):
    """No test reaches an outside service: the real sender is swapped for one that fails.

    A test that needs answers hands in a stand-in (tests/plaid_double.py).
    """

    def refuse(request, timeout):
        raise AssertionError(
            f"A test tried to contact {request.full_url}. Tests never reach an outside "
            "service; use the stand-in in tests/plaid_double.py."
        )

    monkeypatch.setattr(net, "send", refuse)
    monkeypatch.setattr(net, "open_stream", refuse)


@pytest.fixture
def double(monkeypatch, credentials):
    """The stand-in for Plaid, in place of the real sender, with the app's keys in place."""
    stand_in = PlaidDouble()
    monkeypatch.setattr(net, "send", stand_in.send)
    credentials["plaid-client-id"] = CLIENT_ID
    credentials["plaid-secret"] = SECRET
    return stand_in


@pytest.fixture
def tiingo(monkeypatch, credentials, double):
    """The stand-in for Tiingo beside the one for Plaid, each answering its own host, with
    the app's Tiingo key in place."""
    stand_in = TiingoDouble()
    plaid_send = double.send

    def send(request, timeout):
        if urlsplit(request.full_url).hostname == TIINGO_HOST:
            return stand_in.send(request, timeout)
        return plaid_send(request, timeout)

    monkeypatch.setattr(net, "send", send)
    credentials["tiingo-key"] = TIINGO_KEY
    return stand_in


@pytest.fixture
def rentcast(monkeypatch, credentials, tiingo):
    """The stand-in for RentCast beside those for Plaid and Tiingo, each answering its own
    host, with the app's RentCast key in place."""
    stand_in = RentCastDouble()
    others = net.send

    def send(request, timeout):
        if urlsplit(request.full_url).hostname == RENTCAST_HOST:
            return stand_in.send(request, timeout)
        return others(request, timeout)

    monkeypatch.setattr(net, "send", send)
    credentials["rentcast-key"] = RENTCAST_KEY
    return stand_in


@pytest.fixture
def zillow(monkeypatch):
    """The stand-in for Zillow's files, read a line at a time; any other long read is
    still refused."""
    stand_in = ZillowDouble()
    others = net.open_stream

    def open_stream(request, timeout):
        if urlsplit(request.full_url).hostname == ZILLOW_HOST:
            return stand_in.open_stream(request, timeout)
        return others(request, timeout)

    monkeypatch.setattr(net, "open_stream", open_stream)
    return stand_in


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """A throwaway data folder, so tests never touch real profiles."""
    folder = tmp_path / "data"
    monkeypatch.setenv(config.DATA_DIR_SETTING, str(folder))
    return folder


@pytest.fixture
def clock():
    """The time, as the engine is told it. A test moves it forward by hand."""
    return Clock()


@pytest.fixture
def store(data_dir, clock):
    """A profile store in the throwaway data folder, with the quick password setting."""
    return ProfileStore(cost=TEST_COST, clock=clock)


@pytest.fixture
def app(store):
    """The engine's app on the throwaway store. Its sign-in state is `app.state.sign_in`."""
    engine = create_app(store=store)
    yield engine
    engine.state.sign_in.lock()  # let go of any profile a test left open


def enter(engine) -> TestClient:
    """A client that has come in through /enter, as the window does."""
    client = TestClient(engine, base_url="http://127.0.0.1", follow_redirects=False)
    entered = client.get("/enter", params={"key": engine.state.session.start_key})
    assert entered.status_code == 303
    return client


@pytest.fixture
def client(app):
    return enter(app)


@pytest.fixture
def started(data_dir, monkeypatch):
    """Run launcher.start without serving: record the app, the browser and the timer."""
    from household import launcher

    seen = {"opened": []}

    def run(server):
        seen["app"] = server.config.app
        seen["start_key"] = server.config.app.state.session.start_key

    class Timer:
        def __init__(self, delay, function, args=()):
            self.function, self.args = function, args

        def start(self):
            self.function(*self.args)

    monkeypatch.setattr(launcher.uvicorn.Server, "run", run)
    monkeypatch.setattr(launcher.threading, "Timer", Timer)
    monkeypatch.setattr(launcher.webbrowser, "open", seen["opened"].append)
    monkeypatch.delenv(launcher.START_KEY_SETTING, raising=False)
    yield seen
    if "app" in seen:
        seen["app"].state.sign_in.lock()  # let go of any profile the start opened
