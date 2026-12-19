"""Requirements 5.1 to 5.10: the engine, its local API, its session key and the screen's one
data client."""

import base64
import re
import threading
import time
from datetime import date

import household
import household.api
import pytest
from fastapi.testclient import TestClient
from household import demo, launcher
from household.api import create_app, session
from protection_tools import PASSWORD, WRONG_PASSWORD, make_profile, sign_in

from tools.checks import DOCS, ui

LOCAL_RECORD_PATHS = (
    "/api/profiles",
    "/api/accounts",
    "/api/connections",
    "/api/categories",
    "/api/recurring",
    "/api/settings",
    "/api/properties",
    "/api/funds",
)
KEY_FORM = re.compile(r"([A-Z2-7]{4}-){7}[A-Z2-7]{4}")


def _client(app) -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1", follow_redirects=False)


def _enter(client: TestClient, key: str):
    return client.get("/enter", params={"key": key})


def test_status_reports_version_and_profile(client, store):
    # Before anyone has signed in: the version, and no profile named.
    assert client.get("/api/status").json() == {
        "app": "Household",
        "version": household.__version__,
        "profile": None,
        "locked": None,
        "recovery_key_waiting": False,
        "backup": None,
        "rentcast": {"this_month": 0, "free": 50, "stop_at": 10},
    }

    # With the demo profile open.
    demo.build(store)
    assert sign_in(client, "demo", demo.DEMO_PASSWORD).status_code == 200
    status = client.get("/api/status").json()
    assert status["profile"] == "demo"
    assert status["locked"] is None
    assert status["version"] == household.__version__

    # After `home` was open and has been locked: no open profile, and `home` named as locked.
    make_profile(store, "home")
    assert sign_in(client, "home").status_code == 200
    assert client.delete("/api/profiles/open").status_code == 200
    status = client.get("/api/status").json()
    assert status["version"] == household.__version__
    assert status["profile"] is None
    assert status["locked"] == "home"


def test_status_reports_the_rentcast_count(client, store):
    # Kept per PC in settings.json: shown while signed out, and only this month's.
    month = date.today().strftime("%Y-%m")
    store.set_setting("rentcast_requests", {month: 3})
    assert client.get("/api/status").json()["rentcast"] == {
        "this_month": 3,
        "free": 50,
        "stop_at": 10,
    }
    store.set_setting("rentcast_requests", {"2001-01": 9})
    assert client.get("/api/status").json()["rentcast"]["this_month"] == 0


def test_profiles_can_be_listed_created_and_opened(client):
    hint = {"name": "demo", "password": "household-demo"}
    assert client.get("/api/profiles").json() == {"profiles": [], "last_used": None, "demo": hint}

    created = client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
    assert created.status_code == 201
    assert created.json()["name"] == "home"
    assert KEY_FORM.fullmatch(created.json()["recovery_key"])
    assert client.get("/api/status").json()["profile"] == "home", "a new profile is open"
    assert client.get("/api/profiles").json() == {
        "profiles": ["home"],
        "last_used": "home",
        "demo": hint,
    }

    assert client.delete("/api/profiles/open").json()["locked"] == "home"
    assert sign_in(client, "home").json()["profile"] == "home"

    taken = client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
    assert taken.status_code == 409
    bad_name = client.post("/api/profiles", json={"name": "..\\other", "password": PASSWORD})
    assert bad_name.status_code == 400
    assert sign_in(client, "missing").status_code == 404
    assert client.get("/api/status").json()["profile"] == "home"

    # Each refusal is a short message in plain words, with its code.
    assert taken.json() == {"detail": "A profile named 'home' already exists."}
    assert sign_in(client, "home", WRONG_PASSWORD).status_code == 403
    assert client.get("/api/status").json()["locked"] == "home"


def test_requests_for_another_host_name_are_refused(data_dir):
    app = create_app()
    outsider = TestClient(app, base_url="http://evil.example", follow_redirects=False)
    assert outsider.get("/api/status").status_code == 400
    # The name is checked before the key: even the true key gets nowhere.
    assert outsider.get("/enter", params={"key": app.state.session.start_key}).status_code == 400
    assert _enter(_client(app), app.state.session.start_key).status_code == 303


# -- requirements 5.8 and 5.9: the session key ----------------------------------


def test_requests_without_the_session_key_are_refused(data_dir, store, tmp_path, monkeypatch):
    screen = tmp_path / "screen"
    screen.mkdir()
    (screen / "index.html").write_text("<title>Household</title>the screen")
    monkeypatch.setattr(household.api, "_built_screen", lambda: screen)
    app = create_app()

    # Without the key: no API answer, no screen file, and nothing is changed.
    stranger = _client(app)
    for method, path in [
        ("GET", "/api/status"),
        ("GET", "/api/profiles"),
        ("POST", "/api/profiles"),
        ("PUT", "/api/profiles/open"),
        ("DELETE", "/api/profiles/open"),
        ("POST", "/api/profiles/open/recovery-key/copy"),
        ("DELETE", "/api/profiles/open/recovery-key"),
        ("POST", "/api/profiles/home/password"),
        ("GET", "/"),
        ("GET", "/index.html"),
    ]:
        body = {"name": "home", "password": PASSWORD, "new_password": PASSWORD}
        refused = stranger.request(method, path, json=body)
        assert refused.status_code == 401, f"{method} {path}"
        assert refused.text == session.REFUSAL
        assert household.__version__ not in refused.text
        assert "the screen" not in refused.text
    assert store.list() == []

    # With the key: answered as the local API describes.
    window = _client(app)
    assert _enter(window, app.state.session.start_key).status_code == 303
    assert window.get("/api/status").json()["version"] == household.__version__
    assert "the screen" in window.get("/").text

    # A made-up key, and the key of an earlier start, are refused.
    forged = _client(app)
    forged.cookies.set(session.COOKIE, session.new_key())
    assert forged.get("/api/status").status_code == 401

    later_start = create_app()
    assert _enter(_client(later_start), later_start.state.session.start_key).status_code == 303
    stale = _client(later_start)
    stale.cookies.set(session.COOKIE, window.cookies.get(session.COOKIE))
    assert stale.get("/api/status").status_code == 401


def test_start_up_key_works_once(data_dir):
    app = create_app()
    start_key = app.state.session.start_key

    # A wrong or missing key is refused, and does not use up the true one.
    for wrong in (session.new_key(), start_key[:-1], ""):
        refused = _enter(_client(app), wrong)
        assert refused.status_code == 401
        assert "set-cookie" not in refused.headers

    window = _client(app)
    entered = _enter(window, start_key)
    assert entered.status_code == 303
    assert entered.headers["location"] == "/"
    cookie = entered.headers["set-cookie"]
    name, value = cookie.split(";")[0].split("=", 1)
    assert name == session.COOKIE
    assert value != start_key, "the session key is a new value, not the key from the address"
    attributes = {part.strip().lower() for part in cookie.split(";")[1:]}
    assert "httponly" in attributes, "page scripts cannot read the session key"
    assert "samesite=strict" in attributes, "it goes only with requests from the engine's pages"
    assert "path=/" in attributes
    assert not any(a.startswith(("expires", "max-age")) for a in attributes)

    # The second presentation is refused, even from the window that used it.
    for again in (_client(app), window):
        refused = _enter(again, start_key)
        assert refused.status_code == 401
        assert "set-cookie" not in refused.headers
    assert window.get("/api/status").status_code == 200

    # Each start has its own key, made from at least 32 random bytes.
    other = create_app().state.session.start_key
    assert other != start_key
    for key in (start_key, other):
        assert len(base64.urlsafe_b64decode(key + "=" * (-len(key) % 4))) >= 32

    # A key supplied by whoever starts the engine is used, if it is long enough.
    supplied = "0123456789abcdef" * 4
    chosen = create_app(start_key=supplied)
    assert _enter(_client(chosen), supplied).status_code == 303
    for weak in ("short", "a" * 42, "a" * 42 + "/", "a b" * 20):
        with pytest.raises(session.SessionKeyError, match="32 random bytes"):
            create_app(start_key=weak)


# -- requirement 5.10: the page rules -------------------------------------------


def _policy(response) -> dict[str, list[str]]:
    directives = {}
    for part in response.headers["content-security-policy"].split(";"):
        name, *sources = part.split()
        directives[name] = sources
    return directives


def test_pages_carry_a_content_security_policy(client, tmp_path, monkeypatch):
    screen = tmp_path / "screen"
    screen.mkdir()
    (screen / "index.html").write_text("<title>Household</title>")
    monkeypatch.setattr(household.api, "_built_screen", lambda: screen)
    app = create_app()
    window = _client(app)
    assert _enter(window, app.state.session.start_key).status_code == 303

    page = window.get("/")
    assert page.status_code == 200
    policy = _policy(page)
    assert policy["default-src"] == ["'self'"], "everything comes from the engine itself"
    assert policy["script-src"] == ["'self'"], "no inline scripts"
    assert policy["connect-src"] == ["'self'"], "the page talks to the engine only"
    assert policy["object-src"] == ["'none'"]
    assert policy["frame-ancestors"] == ["'none'"]

    # The policy names no address at all: only "the engine itself", "nothing",
    # inline style attributes, and data: for small images and fonts.
    allowed = {"'self'", "'none'", "'unsafe-inline'", "data:"}
    for name, sources in policy.items():
        assert set(sources) <= allowed, f"{name} names {sources}"
    assert "'unsafe-inline'" not in policy["style-src"]
    assert [n for n, sources in policy.items() if "'unsafe-inline'" in sources] == [
        "style-src-attr"
    ]

    # Every answer carries it, refusals included.
    for response in (client.get("/api/status"), _client(app).get("/")):
        assert _policy(response) == policy


# -- requirement 5.9, the launcher's side ---------------------------------------


def test_launcher_opens_the_browser_with_a_key_it_made(started, capsys):
    launcher.main(["--port", "8399"])
    key = started["start_key"]
    assert started["opened"] == [f"http://127.0.0.1:8399/enter?key={key}"]
    assert key not in capsys.readouterr().out, "the key is not left in the terminal"


def test_launcher_prints_the_way_in_when_no_browser_is_opened(started, capsys):
    launcher.main(["--port", "8399", "--no-browser"])
    assert started["opened"] == []
    assert f"http://127.0.0.1:8399/enter?key={started['start_key']}" in capsys.readouterr().out


def test_launcher_uses_a_supplied_key_and_keeps_it_quiet(started, capsys, monkeypatch):
    supplied = "0123456789abcdef" * 4
    monkeypatch.setenv(launcher.START_KEY_SETTING, supplied)
    launcher.main(["--port", "8399", "--no-browser"])
    assert started["start_key"] == supplied
    assert supplied not in capsys.readouterr().out
    assert launcher.START_KEY_SETTING not in launcher.os.environ


def test_launcher_refuses_a_short_supplied_key(started, monkeypatch):
    monkeypatch.setenv(launcher.START_KEY_SETTING, "too-short")
    with pytest.raises(SystemExit, match="32 random bytes"):
        launcher.main(["--no-browser"])
    assert "start_key" not in started, "the engine did not start"


def test_engine_binds_loopback_only(data_dir):
    for address in ("0.0.0.0", "::", "192.168.1.20", "localhost"):  # noqa: S104
        with pytest.raises(launcher.LauncherError, match="127.0.0.1"):
            launcher.make_server(host=address, port=0)

    server = launcher.make_server(port=0)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not server.started and time.monotonic() < deadline:
            time.sleep(0.05)
        assert server.started, "the engine did not start within 10 seconds"
        addresses = {
            sock.getsockname()[0] for listener in server.servers for sock in listener.sockets
        }
        assert addresses == {"127.0.0.1"}
    finally:
        server.should_exit = True
        thread.join(timeout=10)


def _documented_requests():
    text = (DOCS / "local-api.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (GET|POST|PUT|PATCH|DELETE) \| `([^`]+)` \| (yes|no) \|", text, re.M)
    return {(method, path): changes == "yes" for method, path, changes in rows}


def test_changing_routes_are_local_only(data_dir):
    documented = _documented_requests()
    actual = {
        (method.upper(), path)
        for path, methods in create_app().openapi()["paths"].items()
        for method in methods
    }
    assert actual == set(documented), "docs/local-api.md lists exactly the engine's requests"

    for (method, path), changes in documented.items():
        assert changes == (method != "GET"), f"{method} {path} is marked wrongly"
        if changes:
            assert path.startswith(LOCAL_RECORD_PATHS), (
                f"{method} {path} changes something other than a local record"
            )


def test_ui_has_single_data_client():
    assert ui.single_client_findings() == []


def test_ui_check_names_a_stray_request(tmp_path):
    (tmp_path / "api").mkdir()
    (tmp_path / "api" / "client.ts").write_text("export const get = () => fetch(`/api/status`);\n")
    (tmp_path / "Chart.tsx").write_text('const data = await fetch("https://cdn.test/x.json");\n')
    findings = ui.single_client_findings(tmp_path)
    assert len(findings) == 1
    assert "Chart.tsx:1" in findings[0]


def test_ui_loads_no_outside_resources():
    assert ui.outside_resource_findings() == []


def test_ui_check_names_an_outside_font(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / ".storybook").mkdir()
    (tmp_path / "src" / "ok.css").write_text(
        "@font-face { src: url(./files/zilla.woff2); }\n.a { background: url('/tile.svg'); }\n"
    )
    (tmp_path / "src" / "fonts.css").write_text(
        '@import url("https://fonts.googleapis.com/css2?family=Zilla+Slab");\n'
        "@font-face { src: url(//fonts.gstatic.com/zilla.woff2); }\n"
    )
    (tmp_path / "index.html").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"></svg>\n'
        '<link rel="icon" href="/favicon.svg" />\n'
        '<script src="https://cdn.test/app.js"></script>\n'
    )
    (tmp_path / ".storybook" / "preview.ts").write_text('const cdn = "https://cdn.test/x.css";\n')

    findings = ui.outside_resource_findings(tmp_path)

    assert [finding.split(": ")[0].split("/")[-1] for finding in findings] == [
        "fonts.css:1",
        "fonts.css:2",
        "index.html:3",
        "preview.ts:1",
    ]
