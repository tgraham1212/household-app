"""Requirements 2.1, 2.2, 2.6 and 2.8: data stays outside the project and on this PC."""

import subprocess

import pytest
from fastapi.testclient import TestClient
from household import backup, config
from household.allowed_hosts import ALLOWED_HOSTS
from household.profiles import ProfileStore
from protection_tools import PASSWORD, WRONG_PASSWORD

from tools.checks import ENGINE, ROOT, read_only

DATA_FILE_NAMES = [
    "home.household",
    "home.household.tmp",
    "home.db",
    "home.db-journal",
    "home.sqlite",
    "home.sqlite3",
    "statement.csv",
    "export.ofx",
    "export.qfx",
    "export.qif",
    "budget.xlsx",
    "statement.pdf",
    ".env",
    ".env.local",
]


def _project_files() -> set[str]:
    listed = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return set(listed.stdout.splitlines())


def test_data_folder_is_outside_project(monkeypatch):
    monkeypatch.delenv(config.DATA_DIR_SETTING, raising=False)
    root = config.project_root()
    assert root == ROOT

    default = config.data_dir()
    assert default.name == "HouseholdApp"
    assert root not in default.parents

    monkeypatch.setenv(config.DATA_DIR_SETTING, str(root / "data"))
    with pytest.raises(config.ConfigError, match="inside the project folder"):
        config.data_dir()


def test_creating_a_profile_adds_no_project_files(store):
    before = _project_files()
    store.create("home", PASSWORD)[0].close()
    assert store.path("home").is_file()
    assert ROOT not in store.path("home").parents
    assert _project_files() == before


@pytest.mark.parametrize("name", DATA_FILE_NAMES)
def test_data_file_types_are_ignored(name):
    for location in (name, f"engine/{name}", f"docs/deep/folder/{name}"):
        result = subprocess.run(["git", "check-ignore", "--quiet", location], cwd=ROOT, check=False)
        assert result.returncode == 0, f"{location} is not ignored by version control"


def test_outbound_hosts_match_allow_list():
    assert set(ALLOWED_HOSTS) == {
        "production.plaid.com",
        "api.tiingo.com",
        "api.rentcast.io",
        "files.zillowstatic.com",
    }
    assert all(reason.strip() for reason in ALLOWED_HOSTS.values()), "each host has a reason"
    assert read_only.scan_hosts(ENGINE, set(ALLOWED_HOSTS)) == []


def test_host_check_names_an_unlisted_host(tmp_path):
    (tmp_path / "prices.py").write_text('URL = "https://api.example-bank.test/v1/prices"\n')
    findings = read_only.scan_hosts(tmp_path, allowed=set())
    assert len(findings) == 1
    assert "api.example-bank.test" in findings[0]
    assert read_only.scan_hosts(tmp_path, allowed={"api.example-bank.test"}) == []


def test_default_store_uses_the_data_folder(data_dir):
    assert ProfileStore().folder == data_dir.resolve() / "profiles"


def test_api_answers_are_marked_not_to_be_stored(app):
    """Requirement 2.8: a browser's disk cache gets no copy of an API answer."""
    window = TestClient(app, base_url="http://127.0.0.1", follow_redirects=False)
    stranger = TestClient(app, base_url="http://127.0.0.1", follow_redirects=False)
    home = {"name": "home", "password": PASSWORD}

    answers = [
        stranger.get("/api/status"),  # refused: no session key
        window.get("/enter", params={"key": app.state.session.start_key}),
        window.get("/api/status"),
        window.get("/api/profiles"),
        window.post("/api/profiles", json=home),  # answers with the recovery key
        window.post("/api/profiles", json=home),  # refused: exists
        window.delete("/api/profiles/open/recovery-key"),
        window.delete("/api/profiles/open"),
        window.put("/api/profiles/open", json={**home, "password": WRONG_PASSWORD}),
        window.put("/api/profiles/open", json=home),  # refused: a wait is in force
        window.put("/api/profiles/open", json={**home, "name": "missing"}),
        window.put("/api/profiles/open", json={"name": "home"}),  # refused: badly formed
        window.post("/api/profiles/open/recovery-key/copy"),  # refused: none open
        window.post("/api/profiles/home/password", json={"new_password": PASSWORD}),
        window.get("/api/no-such-request"),
    ]
    assert [a.status_code for a in answers] == [
        401, 303, 200, 200, 201, 409, 204, 200, 403, 429, 404, 400, 423, 400, 404,
    ]  # fmt: skip
    for answer in answers:
        assert answer.headers["cache-control"] == "no-store", answer.request.url


# -- requirement 2.11 -----------------------------------------------------------


def test_backup_folder_is_outside_project(store, tmp_path):
    outside = tmp_path / "second disk" / "Household backups"
    assert backup.set_backup_folder(store, str(outside)) == outside.resolve()
    assert backup.backup_folder(store) == outside.resolve()
    before = _project_files()

    # A folder inside the project is refused, however it is written, and nothing is made.
    inside = ROOT / "backups-refused-by-test"
    for written in (str(inside), str(ROOT), str(ROOT / "docs" / ".." / "copies-refused-by-test")):
        with pytest.raises(backup.BackupError, match="inside the project folder"):
            backup.set_backup_folder(store, written)
    assert not inside.exists()
    assert backup.backup_folder(store) == outside.resolve(), "the earlier setting stays"

    # A setting changed by hand to a place inside the project is not used either.
    store.set_setting(backup.BACKUP_FOLDER_SETTING, str(inside))
    store.create("home", PASSWORD)[0].close()
    outcome = backup.at_sign_in(store, "home")
    assert outcome.newest is None and "inside the project folder" in outcome.missed
    with pytest.raises(backup.BackupError):
        backup.backup_copy(store, "home")
    assert not inside.exists()
    assert _project_files() == before
