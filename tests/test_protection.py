"""Requirements 8.1, 8.2, 8.5, 8.16 and 9.10: the profile file and the locks on its key."""

import base64
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import uuid

import pytest
from household import demo, secrets
from household.profiles import ProfileStore
from household.protection import (
    DamagedFile,
    InvalidPassword,
    InvalidRecoveryKey,
    NotAvailable,
    UnknownFormat,
    WrongSecret,
    format,
    locks,
)
from protection_tools import (
    OTHER_PASSWORD,
    PASSWORD,
    TEST_COST,
    WRONG_PASSWORD,
    account_names,
    add_account,
    sign_in,
)

from tools.checks import ENGINE, ROOT, protection

DATABASE = b"SQLite format 3\x00" + bytes(range(256)) * 4  # stands in for a database


def _file(password=PASSWORD, cost=TEST_COST, database=DATABASE):
    header, data_key, recovery_key = locks.new_header(password, cost)
    return format.write(header, data_key, database), recovery_key


def _open(blob, password=PASSWORD):
    """What opening a profile does with its file: take apart, unlock, decrypt."""
    parsed = format.read(blob)
    return format.decrypt(parsed, locks.open_with_password(parsed.header, password))


def _flip(blob, position, bit=0):
    changed = bytearray(blob)
    changed[position] ^= 1 << bit
    return bytes(changed)


def _with_header(blob, edit):
    """The same file with its header edited and its check worked out again, as someone
    altering the file on purpose would do."""
    parsed = format.read(blob)
    header = json.loads(json.dumps(parsed.header))
    edit(header)
    body = json.dumps(header, sort_keys=True, separators=(",", ":")).encode()
    start = format.MAGIC + (1).to_bytes(2, "big") + len(body).to_bytes(4, "big") + body
    return start + hashlib.sha256(start).digest() + parsed.nonce + parsed.encrypted


# -- requirement 8.1 ------------------------------------------------------------


def _appears(text: str, blob: bytes) -> bool:
    """Whether a piece of text can be read in a file, in either way Windows stores text."""
    return text.encode("utf-8") in blob or text.encode("utf-16-le") in blob


def test_profile_file_holds_no_readable_data(store):
    demo.build(store)
    blob = store.path("demo").read_bytes()
    rows = demo.generate()
    accounts, transactions = rows["accounts"], rows["transactions"]
    names = [account[1] for account in accounts] + sorted({row[3] for row in transactions})
    assert "Everyday Checking" in names and len(names) > 20
    for name in names:
        assert not _appears(name, blob), f"{name!r} can be read in the demo profile's file"
    assert not _appears("SQLite format 3", blob), "nor does it hold a plain database"
    assert not _appears("CREATE TABLE", blob)
    assert not _appears(demo.DEMO_PASSWORD, blob)

    # The same search finds the names once the file is opened with its password.
    opened_profile = store.open("demo", demo.DEMO_PASSWORD)
    with opened_profile.read() as connection:
        image = connection.serialize()
    opened_profile.close()
    assert all(_appears(name, image) for name in names), "the search can find them"

    # An ordinary database tool is refused.
    for name in ("demo", "home"):
        if name == "home":
            profile, _ = store.create("home", PASSWORD)
            add_account(profile, "Joint Savings")
            profile.close()
            assert not _appears("Joint Savings", store.path("home").read_bytes())
        connection = sqlite3.connect(store.path(name))
        with pytest.raises(sqlite3.DatabaseError, match="not a database"):
            connection.execute("SELECT name FROM sqlite_master").fetchall()
        connection.close()

    # Nothing else was written beside the profiles.
    assert sorted(path.name for path in store.folder.iterdir()) == [
        "demo.household",
        "home.household",
    ]


# -- requirement 8.2 ------------------------------------------------------------


def test_changed_file_is_refused():
    blob, _ = _file()
    assert _open(blob) == DATABASE
    header_length = int.from_bytes(blob[10:14], "big")
    header_end = 14 + header_length
    data_start = header_end + format.CHECK_BYTES + format.NONCE_BYTES

    def refused_as_damaged(changed):
        with pytest.raises(DamagedFile, match="damaged"):
            _open(changed)

    # One bit of the encrypted data, at its start, its middle and its end.
    for position in (data_start, (data_start + len(blob)) // 2, len(blob) - 1):
        refused_as_damaged(_flip(blob, position))

    # One bit anywhere in the header, which holds the three locks and their settings:
    # every byte of it is tried, with the right password.
    for position in range(14, header_end):
        refused_as_damaged(_flip(blob, position, bit=position % 8))
    for kind in ("password", "recovery", "windows"):
        assert kind.encode() in blob[14:header_end], "the locks are in the part just tried"

    # One bit of the check, of the value used once, and of the header's length.
    for position in (header_end, header_end + format.CHECK_BYTES, data_start - 1, 13):
        refused_as_damaged(_flip(blob, position))

    # Cut short: by 100 bytes, to a stub, and in the middle of the header.
    for length in (len(blob) - 100, 5, 14, header_end - 3, data_start - 1):
        refused_as_damaged(blob[:length])
    refused_as_damaged(b"")

    # The first bytes are not a profile's: an ordinary database, for one.
    refused_as_damaged(DATABASE)
    refused_as_damaged(b"X" + blob[1:])

    # Written by a newer version: the number is named.
    newer = blob[:8] + (2).to_bytes(2, "big") + blob[10:]
    with pytest.raises(UnknownFormat, match="format 2"):
        _open(newer)

    # Altered on purpose, with the check worked out again, is still caught.
    def rename_setting(header):
        lock = header["locks"]["password"]
        lock["memory_kjb"] = lock.pop("memory_kib")  # one bit of a setting's name

    def swap_recovery_lock(header):
        other, _, _ = locks.new_header(PASSWORD, TEST_COST)
        header["locks"]["recovery"] = other["locks"]["recovery"]

    def drop_the_locks(header):
        del header["locks"]

    for edit in (rename_setting, swap_recovery_lock, drop_the_locks):
        refused_as_damaged(_with_header(blob, edit))

    # The original still opens: nothing above changed it.
    assert _open(blob) == DATABASE


# -- requirements 8.4 and 8.5: the password lock --------------------------------


def test_password_key_settings(data_dir, monkeypatch):
    def recorded(store, name):
        return format.read(store.path(name).read_bytes()).header["locks"]["password"]

    # A profile created by the app, with nothing handed in, records the full setting.
    ordinary = ProfileStore()
    ordinary.create("home", PASSWORD)[0].close()
    lock = recorded(ordinary, "home")
    assert lock["kdf"] == "argon2id"
    assert (lock["memory_kib"], lock["passes"], lock["lanes"]) == (262_144, 3, 4)
    ordinary.open("home", PASSWORD).close()

    # A reset keeps to it.
    ordinary.reset_password("home", OTHER_PASSWORD, windows_account=True).close()
    lock = recorded(ordinary, "home")
    assert (lock["memory_kib"], lock["passes"], lock["lanes"]) == (262_144, 3, 4)

    # The demo profile's setting is the light one, because its password is published.
    demo.build(ordinary)
    lock = recorded(ordinary, "demo")
    assert (lock["memory_kib"], lock["passes"], lock["lanes"]) == (19_456, 2, 1)

    # A file that asks for more than the limits is damaged, and no memory is set aside.
    blob, _ = _file()
    worked = []
    real = locks.hash_secret_raw

    def watched(**given):
        worked.append(given)
        return real(**given)

    monkeypatch.setattr(locks, "hash_secret_raw", watched)
    assert _open(blob) == DATABASE and len(worked) == 1, "the stand-in is the one used"

    for setting, value in (
        ("memory_kib", 1_048_577),
        ("memory_kib", 2**40),
        ("passes", 11),
        ("lanes", 17),
        ("memory_kib", 0),
        ("passes", 0),
        ("memory_kib", "262144"),
        ("memory_kib", True),
    ):

        def ask_for(header, setting=setting, value=value):
            header["locks"]["password"][setting] = value

        with pytest.raises(DamagedFile, match="damaged"):
            _open(_with_header(blob, ask_for))
    assert len(worked) == 1, "Argon2id was not started for any of them"

    def at_the_limit(header):
        header["locks"]["password"]["memory_kib"] = 1_048_576

    monkeypatch.setattr(locks, "hash_secret_raw", lambda **given: worked.append(given) or b"k" * 32)
    with pytest.raises(WrongSecret):  # allowed through; the stand-in key opens nothing
        _open(_with_header(blob, at_the_limit))
    assert worked[-1]["memory_cost"] == 1_048_576


def test_wrong_password_is_refused():
    blob, _ = _file()
    for wrong in ("correct horse batter", PASSWORD + " ", PASSWORD.upper(), "", "x" * 5000):
        with pytest.raises(WrongSecret, match="does not open"):
            _open(blob, wrong)
    assert _open(blob) == DATABASE


def test_password_length_is_the_only_rule():
    key = locks.new_data_key()
    for length in (0, 1, 11, 1025, 5000):
        with pytest.raises(InvalidPassword, match="12|1,024"):
            locks.password_lock("a" * length, key, TEST_COST)
    for accepted in ("a" * 12, "a" * 1024, "            ", "pässwörd mit ü", "🔑" * 12):
        lock = locks.password_lock(accepted, key, TEST_COST)
        header = {"locks": {"password": lock}}
        assert locks.open_with_password(header, accepted) == key
    # Counted as typed: nothing is trimmed.
    padded = locks.password_lock(" eleven chars ", key, TEST_COST)
    with pytest.raises(WrongSecret):
        locks.open_with_password({"locks": {"password": padded}}, "eleven chars")


# -- requirement 8.7: the recovery key ------------------------------------------

KEY_FORM = re.compile(r"([A-Z2-7]{4}-){7}[A-Z2-7]{4}")


def test_recovery_keys_read_back_as_written():
    seen = set()
    for _ in range(1000):
        key = locks.new_recovery_key()
        assert KEY_FORM.fullmatch(key)
        raw = locks.read_recovery_key(key)
        assert len(raw) * 8 == 160
        assert locks.write_recovery_key(raw) == key
        seen.add(key)
    assert len(seen) == 1000, "every key is different"


def test_recovery_key_is_read_loosely():
    # An invented key holding every letter that has a look-alike digit. Written as
    # groups so that the secret scan does not take it for a real key.
    key = "-".join(["OIBO", "IBOI", "K7QD", "2MXR", "AAAA", "ZZZZ", "2345", "67BI"])
    raw = locks.read_recovery_key(key)
    for typed in (
        key.lower(),
        key.replace("-", ""),
        key.replace("-", " "),
        "  " + key.lower().replace("-", "  ") + "\n",
        key.replace("O", "0").replace("I", "1").replace("B", "8"),
        "o1b0 1bo1 k7qd 2mxr aaaa zzzz 2345 6781",
    ):
        assert locks.read_recovery_key(typed) == raw, typed

    data_key = locks.new_data_key()
    header = {"locks": {"recovery": locks.recovery_lock(key, data_key)}}
    assert locks.open_with_recovery_key(header, key.lower().replace("-", " ")) == data_key
    with pytest.raises(WrongSecret, match="does not open"):
        locks.open_with_recovery_key(header, locks.new_recovery_key())


def test_malformed_recovery_keys_are_refused_with_a_message():
    key = locks.new_recovery_key()
    for typed, said in (
        ("", "has 0"),
        (key[:-1], "has 31"),
        (key + "A", "has 33"),
        (key[:-1] + "9", "holds 9"),
        (key[:-1] + "!", "holds !"),
        (key.replace("-", "_"), "holds _"),
        (None, "8 groups of 4"),
        (12345, "8 groups of 4"),
    ):
        with pytest.raises(InvalidRecoveryKey, match=re.escape(said)):
            locks.read_recovery_key(typed)


# -- requirement 8.10: the Windows lock -----------------------------------------


def _credential_manager_lists(text: str) -> bool:
    listed = subprocess.run(["cmdkey", "/list"], capture_output=True, text=True, check=True)
    return text in listed.stdout


@pytest.mark.real_credentials
@pytest.mark.skipif(sys.platform != "win32", reason="the app targets Windows")
def test_windows_lock_uses_credential_manager():
    profile = f"test-{uuid.uuid4().hex}"
    other = f"test-{uuid.uuid4().hex}"
    data_key = locks.new_data_key()
    try:
        header = {"locks": {"windows": locks.windows_lock(profile, data_key)}}
        assert header["locks"]["windows"]["credential"] == f"profile-lock:{profile}"
        assert _credential_manager_lists(profile), "the secret is kept by Windows"
        assert locks.open_with_windows_account(header) == data_key

        # A second lock for the same profile uses the same secret, so both open.
        kept = secrets.get_secret(locks.credential_name(profile))
        again = {"locks": {"windows": locks.windows_lock(profile, data_key)}}
        assert secrets.get_secret(locks.credential_name(profile)) == kept
        assert locks.open_with_windows_account(again) == data_key
        assert locks.open_with_windows_account(header) == data_key

        # A profile this PC holds no secret for: the lock does not open.
        moved = {**header["locks"]["windows"], "credential": f"profile-lock:{other}"}
        elsewhere = {"locks": {"windows": moved}}
        with pytest.raises(NotAvailable, match="Use the recovery key"):
            locks.open_with_windows_account(elsewhere)
        assert not locks.windows_lock_opens(elsewhere)

        # Removed with the profile.
        locks.forget_windows_secret(profile)
        with pytest.raises(NotAvailable):
            locks.open_with_windows_account(header)
        locks.forget_windows_secret(profile)  # a second removal is not an error
    finally:
        secrets.delete_secret(locks.credential_name(profile))
        secrets.delete_secret(locks.credential_name(other))
    assert not _credential_manager_lists("profile-lock:test-")


def test_windows_lock_reads_only_the_apps_own_entries(credentials):
    credentials["aggregator-token"] = format.to_text(b"s" * 32)
    data_key = locks.new_data_key()
    lock = locks.windows_lock("abc", data_key)
    doctored = {"locks": {"windows": {**lock, "credential": "aggregator-token"}}}
    with pytest.raises(DamagedFile):
        locks.open_with_windows_account(doctored)

    # A profile made without a Windows lock, as the demo is.
    assert not locks.has_windows_lock({"locks": {"windows": None}})
    with pytest.raises(NotAvailable):
        locks.open_with_windows_account({"locks": {"windows": None}})


# -- requirement 8.16 -----------------------------------------------------------


def _forms(secret: str) -> list[bytes]:
    """The ways a password or key could be written down: as typed, without its hyphens,
    in lower case, each in both of the ways Windows stores text."""
    written = {secret, secret.replace("-", ""), secret.lower(), secret.replace("-", "").lower()}
    return [text.encode(coding) for text in written for coding in ("utf-8", "utf-16-le")]


def _found(secrets_to_find, folder, *texts) -> list[str]:
    """Where any of the secrets can be read: files under the folder, or the texts given."""
    places = {str(path): path.read_bytes() for path in folder.rglob("*") if path.is_file()}
    places.update({f"text {n}": text.encode() for n, text in enumerate(texts)})
    return sorted(
        place
        for place, held in places.items()
        if any(form in held or form in held.lower() for s in secrets_to_find for form in _forms(s))
    )


def test_passwords_and_keys_reach_no_file(client, store, data_dir, credentials, capfd, caplog):
    caplog.set_level("DEBUG")
    reset = "/api/profiles/home/password"

    created = client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
    recovery_key = created.json()["recovery_key"]
    client.delete("/api/profiles/open/recovery-key")
    client.delete("/api/profiles/open")
    assert sign_in(client, "home", WRONG_PASSWORD).status_code == 403
    store.clock.advance(60)
    assert sign_in(client, "home", PASSWORD).status_code == 200
    client.delete("/api/profiles/open")
    # A request the engine does not understand is not repeated back or written down.
    assert client.post(reset, json={"new_password": [OTHER_PASSWORD]}).status_code == 400
    body = {"new_password": OTHER_PASSWORD, "recovery_key": recovery_key}
    assert client.post(reset, json=body).status_code == 200
    client.delete("/api/profiles/open")
    assert sign_in(client, "home", OTHER_PASSWORD).status_code == 200
    client.delete("/api/profiles/open")
    # A second key, issued by the command, is covered too.
    second_key = store.new_recovery_key("home", OTHER_PASSWORD)

    looked_for = [PASSWORD, OTHER_PASSWORD, WRONG_PASSWORD, recovery_key, second_key]
    output = capfd.readouterr()
    kept_by_windows = json.dumps(credentials)
    searched = [path.parent.name for path in data_dir.rglob("*.household")]
    assert sorted(searched) == ["home", "home", "profiles"], "the profile and its safety copies"
    assert _found(looked_for, data_dir, output.out, output.err, caplog.text, kept_by_windows) == []

    # The search finds a password or key that is there, however it was written.
    planted = data_dir / "planted.txt"
    for text, coding in (
        (f"password={OTHER_PASSWORD}", "utf-8"),
        (recovery_key.replace("-", "").lower(), "utf-16-le"),
    ):
        planted.write_bytes(b"\x00\x01" + text.encode(coding))
        assert _found(looked_for, data_dir) == [str(planted)]
    planted.unlink()
    assert _found(looked_for, data_dir, f"said {second_key} aloud") == ["text 0"]


# -- requirement 8.1, the project standard that keeps it true --------------------


def test_engine_code_opens_no_database_file():
    assert protection.scan_storage(ENGINE) == []


def test_storage_check_names_file_and_line(tmp_path):
    (tmp_path / "storage").mkdir()
    (tmp_path / "protection").mkdir()
    (tmp_path / "storage" / "__init__.py").write_text(
        "import sqlite3\n"
        "def open_profile(path):\n"
        "    return sqlite3.connect(path)\n"
        "def in_memory():\n"
        "    return sqlite3.connect(':memory:', check_same_thread=False)\n"
    )
    (tmp_path / "protection" / "saving.py").write_text(
        "import os\n"
        "def save(path, blob):\n"
        "    with open(path, 'wb') as file:\n"
        "        file.write(blob)\n"
        "    os.replace(path, path)\n"
    )
    (tmp_path / "reports.py").write_text(
        "import sqlite3 as db\n"
        "import shutil\n"
        "from os import replace\n"
        "def export(profile, folder, text):\n"
        "    connection = db.connect(':memory:')\n"
        "    connection.execute(\"ATTACH DATABASE 'copy.db' AS copy\")\n"
        "    (folder / 'accounts.csv').write_text(text.replace('a', 'b'))\n"
        "    with open(folder / 'notes.txt', 'a') as notes:\n"
        "        notes.write(text)\n"
        "    with (folder / 'raw.bin').open('wb') as raw:\n"
        "        raw.write(b'')\n"
        "    (folder / 'accounts.csv').replace(folder / 'old.csv')\n"
        "    replace(folder / 'a', folder / 'b')\n"
        "    return open(folder / 'accounts.csv').read()\n"
    )

    findings = protection.scan_storage(tmp_path)

    def found(place, words):
        return any(place in finding and words in finding for finding in findings)

    assert found("storage/__init__.py:3", "something other than ':memory:'")
    assert found("reports.py:2", "imports 'shutil'")
    assert found("reports.py:5", "connects to SQLite")
    assert found("reports.py:6", "ATTACH")
    assert found("reports.py:7", "'.write_text(...)'")
    assert found("reports.py:8", "opens a file for writing ('a')")
    assert found("reports.py:10", "opens a file for writing ('wb')")
    assert found("reports.py:12", "moves a file onto another")
    assert found("reports.py:13", "'os.replace'")
    # Only those: the saving file may write, memory is allowed, reading is allowed,
    # and replacing text is not moving a file.
    assert len(findings) == 9, findings


# -- requirement 9.10 -----------------------------------------------------------

FIXTURE = ROOT / "tests" / "fixtures" / "profile-format-1.txt"
# The file as tools/make_format_fixture.py wrote it, once. If this no longer matches,
# the file was regenerated, and the proof that format 1 stays readable is lost.
FIXTURE_SHA256 = "9e54a422631d8373a4fb60280cf5f0160bfe7b497ea6edd6721bd08880702732"


def _fixture() -> tuple[dict, bytes]:
    """The facts written at the top of the fixture, and the profile file itself."""
    said, _, encoded = FIXTURE.read_text(encoding="ascii").partition("\n---\n")
    # A fact ends where a note to the reader (two spaces and a #) begins.
    facts = dict(
        line.split("  #")[0].split(": ", 1)
        for line in said.splitlines()
        if not line.startswith("#")
    )
    return facts, base64.b64decode(encoded)


def test_profile_made_on_another_pc_opens(store, credentials):
    facts, blob = _fixture()
    assert hashlib.sha256(blob).hexdigest() == FIXTURE_SHA256
    parsed = format.read(blob)
    assert facts["format"] == "1" and blob[8:10] == (1).to_bytes(2, "big")
    # It was made as a real profile is: the full password setting and a Windows lock.
    # This machine has no entry in Credential Manager for it, as a PC it was moved to.
    assert locks.password_cost(parsed.header) == locks.FULL
    assert locks.has_windows_lock(parsed.header)
    assert credentials == {}

    store.folder.mkdir(parents=True)
    store.path("moved").write_bytes(blob)
    assert store.list() == ["moved"]

    # The Windows account of the first PC is not a way in here, and says so.
    with pytest.raises(NotAvailable):
        store.reset_password("moved", OTHER_PASSWORD, windows_account=True)
    assert store.path("moved").read_bytes() == blob

    # Its password opens it, and it holds the accounts it was made with.
    moved = store.open("moved", facts["password"])
    assert account_names(moved) == facts["accounts"].split("; ")
    with moved.read() as connection:
        count = connection.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    assert count == int(facts["transactions"])
    # Having been opened here, it is now locked for this PC's Windows account too.
    assert locks.windows_lock_opens(moved.header)
    moved.close()

    # Its recovery key sets a new password here, and the new password opens it.
    store.reset_password("moved", OTHER_PASSWORD, recovery_key=facts["recovery key"]).close()
    moved = store.open("moved", OTHER_PASSWORD)
    assert account_names(moved) == facts["accounts"].split("; ")
    moved.close()
    with pytest.raises(WrongSecret):
        store.open("moved", facts["password"])
