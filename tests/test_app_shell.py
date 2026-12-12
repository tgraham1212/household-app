"""Requirements 5.1 to 5.5: the engine, its local API and the screen's one data client."""

import re
import threading
import time

import household
import pytest
from fastapi.testclient import TestClient
from household import demo, launcher
from household.api import create_app

from tools.checks import DOCS, ui

LOCAL_RECORD_PATHS = ("/api/profiles", "/api/categories", "/api/settings")


@pytest.fixture
def client(data_dir):
    return TestClient(create_app(), base_url="http://127.0.0.1")


def test_status_reports_version_and_profile(client, store):
    assert client.get("/api/status").json() == {
        "app": "Household",
        "version": household.__version__,
        "profile": None,
    }

    demo.build(store)
    store.switch("demo")
    status = client.get("/api/status").json()
    assert status["profile"] == "demo"
    assert status["version"] == household.__version__


def test_profiles_can_be_listed_created_and_opened(client):
    assert client.get("/api/profiles").json() == {"profiles": [], "open": None}

    created = client.post("/api/profiles", json={"name": "home"})
    assert created.status_code == 201
    assert created.json() == {"profiles": ["home"], "open": None}

    assert client.put("/api/profiles/open", json={"name": "home"}).json()["open"] == "home"
    assert client.get("/api/status").json()["profile"] == "home"

    assert client.post("/api/profiles", json={"name": "home"}).status_code == 409
    assert client.post("/api/profiles", json={"name": "..\\other"}).status_code == 400
    assert client.put("/api/profiles/open", json={"name": "missing"}).status_code == 404
    assert client.get("/api/status").json()["profile"] == "home"


def test_requests_for_another_host_name_are_refused(data_dir):
    outsider = TestClient(create_app(), base_url="http://evil.example")
    assert outsider.get("/api/status").status_code == 400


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
