"""Requirements 9.1 to 9.9: a profile stays recoverable."""

import os
import signal
import subprocess
import sys
import textwrap
import time
from datetime import date

import pytest
from household import backup, storage
from household.connections.refresh import refresh
from household.profiles import ProfileError
from household.protection import (
    DamagedFile,
    InUse,
    SaveFailed,
    WrongSecret,
    format,
    guard,
    locks,
    opened,
    saving,
)
from plaid_double import bank, connected
from protection_tools import (
    OTHER_PASSWORD,
    PASSWORD,
    TEST_COST,
    account_names,
    add_account,
    make_profile,
    sign_in,
)


@pytest.fixture
def home(tmp_path):
    """The path of a profile file holding one account, closed."""
    path = tmp_path / "profiles" / "home.household"
    profile, _ = opened.create("home", path, PASSWORD, TEST_COST)
    add_account(profile, "Earlier")
    profile.close()
    return path


def _open(path, **options):
    return opened.open_file("home", path, password=PASSWORD, **options)


# -- requirement 9.1 ------------------------------------------------------------


class Stopped(BaseException):
    """Stands in for the app being ended in the middle of a save."""


def test_interrupted_save_leaves_the_earlier_file(home, monkeypatch):
    before = home.read_bytes()
    profile = _open(home)

    def stopped(path, waits, sleep):
        raise Stopped

    # The new version is written beside the file; the app ends before the swap.
    with monkeypatch.context() as patch:
        patch.setattr(saving, "swap_in", stopped)
        with pytest.raises(Stopped):
            add_account(profile, "Never saved")
    profile.close()  # Windows lets go of the hold when a program ends

    unfinished = saving.beside(home)
    assert unfinished.is_file() and unfinished.name == "home.household.tmp"
    assert unfinished.read_bytes() != before, "the unfinished file held the new version"
    assert home.read_bytes() == before, "the real file is the complete earlier version"

    # The next sign-in: the earlier version opens, and the unfinished file is removed.
    reopened = _open(home)
    assert account_names(reopened) == ["Earlier"]
    assert not unfinished.exists()
    assert sorted(path.name for path in home.parent.iterdir()) == ["home.household"]
    reopened.close()


# -- requirement 9.2 ------------------------------------------------------------


def test_blocked_save_is_retried_then_refused(home):
    assert sum(saving.RETRY_WAITS) == 3.0, "a save is tried for 3 seconds in all"

    # Another program holds the file open for 1 second, then lets go.
    slept = []
    holder = open(home, "rb")  # noqa: SIM115 - held open on purpose

    def wait_and_release(seconds):
        slept.append(seconds)
        if sum(slept) >= 1.0:
            holder.close()

    profile = _open(home, sleep=wait_and_release)
    add_account(profile, "Saved after a wait")
    assert slept == [0.1, 0.2, 0.4, 0.8], "tried again until the file was released"
    assert not saving.beside(home).exists()
    profile.close()
    reopened = _open(home)
    assert account_names(reopened) == ["Earlier", "Saved after a wait"], "the change is on disk"
    reopened.close()

    # Another program holds the file for longer than 3 seconds.
    before = home.read_bytes()
    slept.clear()
    holder = open(home, "rb")  # noqa: SIM115
    try:
        profile = _open(home, sleep=slept.append)
        with pytest.raises(SaveFailed, match="could not be saved") as refused:
            add_account(profile, "Refused")
        assert "3 seconds" in str(refused.value)
        assert slept == list(saving.RETRY_WAITS)
        assert home.read_bytes() == before, "the file on disk is the earlier version"
        assert not saving.beside(home).exists(), "nothing is left beside it"
        # The open profile matches the file again: the refused change is gone from memory.
        assert account_names(profile) == ["Earlier", "Saved after a wait"]
    finally:
        holder.close()

    # Once the file is released, the same open profile saves as usual.
    add_account(profile, "Saved later")
    profile.close()
    reopened = _open(home)
    assert account_names(reopened) == ["Earlier", "Saved after a wait", "Saved later"]
    reopened.close()


# -- requirement 9.3 ------------------------------------------------------------

SECOND_ENGINE = """
    import sys
    from pathlib import Path
    from household.protection import opened

    profile = opened.open_file("home", Path(sys.argv[1]), password=sys.argv[2])
    print("open", os.getpid(), flush=True)
    sys.stdin.read()  # hold the profile until the program is ended
"""


def _end_by_force(process_id: int) -> None:
    """End a program the way Task Manager does: at once, with no chance to tidy up."""
    os.kill(process_id, signal.SIGTERM)  # on Windows this is TerminateProcess


def _wait_until_released(path) -> None:
    """Windows lets go of an ended program's holds a moment after it ends."""
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            guard.hold(path).release()
            return
        except InUse:
            time.sleep(0.05)
    raise AssertionError("the hold outlived the program that took it by 10 seconds")


def test_second_engine_is_refused(home, tmp_path):
    script = tmp_path / "second_engine.py"
    script.write_text("import os\n" + textwrap.dedent(SECOND_ENGINE))
    first = subprocess.Popen(
        [sys.executable, str(script), str(home), PASSWORD],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    # The program started above may be a launcher for the real Python, so the engine
    # reports its own process number and that is the one ended.
    engine = None
    try:
        said, number = first.stdout.readline().split()
        engine = int(number)
        assert said == "open", "the first engine holds the profile"

        # A second engine, given the right password, is refused.
        with pytest.raises(InUse, match="open in another copy of the app"):
            _open(home)
        # However the path is written, it is the same profile.
        with pytest.raises(InUse):
            _open(home.parent / "." / "HOME.household")

        # The first engine is ended by force, with no chance to tidy up.
        _end_by_force(engine)
        first.wait(timeout=10)
        _wait_until_released(home)
        second = _open(home)
        assert account_names(second) == ["Earlier"]

        # Within one engine too: a profile is held once.
        with pytest.raises(InUse):
            _open(home)
        second.close()
        _open(home).close()
    finally:
        first.stdin.close()  # the engine's read ends, so it ends even if the test failed
        if first.poll() is None and engine is not None:
            try:
                _end_by_force(engine)
            except OSError:
                pass  # it has ended already
        first.wait(timeout=10)


# -- copies: requirements 9.4 to 9.9 --------------------------------------------


def _opens_with(path, password):
    """The account names in a copy, read in memory with the password given."""
    parsed = format.read(path.read_bytes())
    image = format.decrypt(parsed, locks.open_with_password(parsed.header, password))
    connection = storage.open_profile(image)
    try:
        return [row["name"] for row in connection.execute("SELECT name FROM accounts ORDER BY id")]
    finally:
        connection.close()


def _safety(store, name="home"):
    return [copy.path for copy in backup.copies(store, name) if copy.kind == "safety"]


def _backups(store, name="home"):
    return [copy.path for copy in backup.copies(store, name) if copy.kind == "backup"]


def _change(store, name, account, password=PASSWORD):
    profile = store.open(name, password)
    add_account(profile, account)
    profile.close()


@pytest.fixture
def backups(store, tmp_path):
    """A backup folder that has been set. Stands in for the owner's second disk."""
    return backup.set_backup_folder(store, str(tmp_path / "second disk" / "Household backups"))


# -- requirement 9.4 --


def test_safety_copy_before_a_bulk_rewrite(store, clock, double):
    recovery_key = make_profile(store, "home", "Checking")
    assert _safety(store) == []

    # A password reset: the copy is the file as it was, earlier password and all.
    before = store.path("home").read_bytes()
    store.reset_password("home", OTHER_PASSWORD, recovery_key=recovery_key).close()
    (first,) = _safety(store)
    assert first.parent == store.data_dir / "safety-copies" / "home"
    assert first.read_bytes() == before
    assert _opens_with(first, PASSWORD) == ["Checking"]
    with pytest.raises(WrongSecret):
        _opens_with(first, OTHER_PASSWORD)

    # A new recovery key.
    clock.advance(5)
    before = store.path("home").read_bytes()
    store.new_recovery_key("home", OTHER_PASSWORD)
    assert len(_safety(store)) == 2
    assert _safety(store)[-1].read_bytes() == before

    # An upgrade of the layout: a file whose database was made before the first layout.
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    older = storage.open_profile()
    older.execute("CREATE TABLE placeholder (x)")
    older.commit()
    saving.save(store.path("older"), format.write(header, data_key, older.serialize()))
    older.close()
    before = store.path("older").read_bytes()
    store.open("older", PASSWORD).close()
    (copy,) = _safety(store, "older")
    assert copy.read_bytes() == before
    assert store.path("older").read_bytes() != before, "the upgraded profile was saved"

    # An ordinary change makes no safety copy: it is not a bulk rewrite.
    _change(store, "home", "Savings", OTHER_PASSWORD)
    assert len(_safety(store)) == 2

    # A refresh that stores new data: one copy, of the profile as it was before it.
    clock.advance(5)
    profile = store.open("home", OTHER_PASSWORD)
    (login,) = connected(profile, double, bank())
    before = store.path("home").read_bytes()
    result = refresh(profile, store, date(2027, 1, 10), "2027-01-10T15:00:00Z")
    assert result["stored"] is True
    assert len(_safety(store)) == 3
    assert _safety(store)[-1].read_bytes() == before
    assert store.path("home").read_bytes() != before

    # A refresh that finds nothing new: no copy, and only the time of the refresh changes.
    clock.advance(5)

    def held():
        with profile.read() as connection:
            return list(connection.iterdump())

    earlier = held()
    result = refresh(profile, store, date(2027, 1, 10), "2027-01-10T19:30:00Z")
    assert result["stored"] is False and result["message"] == "Everything is up to date."
    assert len(_safety(store)) == 3
    now = held()
    differing = [(old, new) for old, new in zip(earlier, now, strict=True) if old != new]
    assert len(differing) == 1
    old, new = differing[0]
    assert "INSERT INTO \"connections\"" in old
    assert old.replace("2027-01-10T15:00:00Z", "2027-01-10T19:30:00Z") == new

    # One changed balance is "at least 1 changed record": a copy is made again.
    clock.advance(5)
    login.accounts[0]["balances"]["current"] = 1.0
    assert refresh(profile, store, date(2027, 1, 10), "2027-01-10T20:00:00Z")["stored"] is True
    assert len(_safety(store)) == 4
    profile.close()


def test_operation_is_refused_when_the_safety_copy_cannot_be_made(store, double):
    recovery_key = make_profile(store, "home", "Checking")
    profile = store.open("home", PASSWORD)
    connected(profile, double, bank())
    profile.close()
    # Something that is not a folder stands where the safety folder would be.
    blocked = store.data_dir / "safety-copies"
    blocked.write_text("in the way")
    before = store.path("home").read_bytes()

    with pytest.raises(SaveFailed, match="safety copy of home could not be made"):
        store.reset_password("home", OTHER_PASSWORD, recovery_key=recovery_key)
    with pytest.raises(SaveFailed, match="nothing was changed"):
        store.new_recovery_key("home", PASSWORD)

    assert store.path("home").read_bytes() == before

    # A refresh with something to store is refused the same way, and stores nothing.
    profile = store.open("home", PASSWORD)  # the earlier password, and the file is not held
    with pytest.raises(SaveFailed, match="safety copy of home could not be made"):
        refresh(profile, store, date(2027, 1, 10), "2027-01-10T15:00:00Z")
    assert store.path("home").read_bytes() == before
    with profile.read() as connection:
        assert connection.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 1
    profile.close()


# -- requirement 9.5 --


def test_ten_safety_copies_are_kept(store, clock):
    make_profile(store, "home")
    made = []
    for _ in range(10):
        clock.advance(60)
        made.append(backup.safety_copy(store, "home").path)
    assert _safety(store) == made
    assert made[0].name == "home-20270115-080100.household", "named by the time, in UTC"

    clock.advance(60)
    eleventh = backup.safety_copy(store, "home").path
    assert _safety(store) == [*made[1:], eleventh]
    assert not made[0].exists()

    # Copies made within one second keep their order, and none replaces another.
    more = [backup.safety_copy(store, "home").path for _ in range(3)]
    assert len(set(more)) == 3 and eleventh not in more
    assert _safety(store)[-4:] == [eleventh, *more]
    assert len(_safety(store)) == 10
    # A file of some other kind in the folder is not counted and not removed.
    note = made[1].parent / "read me.txt"
    note.write_text("not a copy")
    clock.advance(60)
    backup.safety_copy(store, "home")
    assert len(_safety(store)) == 10 and note.exists()


# -- requirement 9.6 --


def test_backup_copy_at_sign_in(app, client, store, clock, backups):
    created = client.post("/api/profiles", json={"name": "home", "password": PASSWORD})
    assert created.status_code == 201
    (first,) = _backups(store)
    assert first.parent == backups / "home"
    assert first.read_bytes() == store.path("home").read_bytes()

    # Signed in again with nothing changed: no further copy.
    client.delete("/api/profiles/open")
    clock.advance(3600)
    assert sign_in(client, "home").status_code == 200
    assert _backups(store) == [first]

    # Changed, then signed in again the next day: one more copy, identical to the file. (On
    # the same day it would replace the first: one a day is kept, requirement 9.7.)
    add_account(app.state.sign_in.opened(), "Checking")
    client.delete("/api/profiles/open")
    clock.advance(86_400)
    assert sign_in(client, "home").status_code == 200
    assert len(_backups(store)) == 2
    newest = _backups(store)[-1]
    assert newest.read_bytes() == store.path("home").read_bytes()
    assert _opens_with(newest, PASSWORD) == ["Checking"]
    assert _opens_with(first, PASSWORD) == []
    assert not list(backups.rglob("*.tmp")), "nothing half-written is left in the folder"


# -- requirement 9.7 --


def test_one_backup_copy_a_day_is_kept(store, clock, backups):
    make_profile(store, "home")
    # Two copies on one day, hours apart: the later replaces the earlier.
    clock.advance(3_600)
    _change(store, "home", "Morning")
    morning = backup.backup_copy(store, "home").path
    clock.advance(4 * 3_600)
    _change(store, "home", "Afternoon")
    afternoon = backup.backup_copy(store, "home").path
    assert _backups(store) == [afternoon] and not morning.exists()

    # 29 more days, one copy each: 30 days, 30 copies.
    made = [afternoon]
    for number in range(29):
        clock.advance(86_400)
        _change(store, "home", f"Account {number}")
        made.append(backup.backup_copy(store, "home").path)
    assert _backups(store) == made

    # A thirty-first day: the oldest day's copy goes.
    clock.advance(86_400)
    _change(store, "home", "One more")
    newest = backup.backup_copy(store, "home").path
    assert _backups(store) == [*made[1:], newest]
    assert not made[0].exists()
    # Asked again with nothing changed, the newest copy stands and none is dropped.
    assert backup.backup_copy(store, "home").path == newest
    assert len(_backups(store)) == 30


def test_a_folder_of_many_copies_a_day_keeps_one_a_day(store, clock, backups):
    # A backup folder from before: three copies on each of 2 days.
    make_profile(store, "home")
    days = []
    for day in range(2):
        clock.advance(86_400)
        for hour in range(3):
            clock.advance(3_600)
            _change(store, "home", f"Day {day} hour {hour}")
            path = backup.backup_folder(store) / "home" / f"home-{_stamp(clock())}.household"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(store.path("home").read_bytes())
        days.append(path)
    assert len(_backups(store)) == 6

    # The next copy keeps the newest of each earlier day, and itself.
    clock.advance(86_400)
    _change(store, "home", "Today")
    today = backup.backup_copy(store, "home").path
    assert _backups(store) == [*days, today]


def _stamp(now: float) -> str:
    from datetime import UTC, datetime

    return datetime.fromtimestamp(now, UTC).strftime("%Y%m%d-%H%M%S")


# -- requirement 9.8 --


def _backup_status(client):
    return client.get("/api/status").json()["backup"]


def test_missed_backup_is_reported(app, client, store, clock, tmp_path):
    make_profile(store, "home", "Checking")
    assert _backup_status(client) is None, "nothing is said before a profile is open"

    # No backup folder has been set.
    assert sign_in(client, "home").status_code == 200
    assert _backup_status(client) == {"newest": None, "missed": "No backup folder is set."}
    client.delete("/api/profiles/open")
    assert _backup_status(client) is None

    # The folder's drive is absent: the profile opens all the same.
    drive = tmp_path / "second disk"
    folder = backup.set_backup_folder(store, str(drive / "Household backups"))
    drive.rename(tmp_path / "unplugged")
    opened_anyway = sign_in(client, "home")
    assert opened_anyway.status_code == 200 and opened_anyway.json()["profile"] == "home"
    missed = _backup_status(client)
    assert missed["newest"] is None
    assert "not made" in missed["missed"] and str(folder) in missed["missed"]
    assert not drive.exists(), "a folder is not made where the drive should be"
    client.delete("/api/profiles/open")

    # The drive is back: the copy is made and its time is reported.
    (tmp_path / "unplugged").rename(drive)
    clock.advance(600)
    assert sign_in(client, "home").status_code == 200
    made = _backup_status(client)
    assert made == {"newest": "2027-01-15T08:10:00Z", "missed": None}
    (copy,) = _backups(store)
    assert copy.name == "home-20270115-081000.household"

    # Already current at the next sign-in: the same copy's time is reported.
    client.delete("/api/profiles/open")
    clock.advance(600)
    assert sign_in(client, "home").status_code == 200
    assert _backup_status(client) == made


# -- requirement 9.9 --


def test_restore_from_a_copy(store, clock, backups):
    recovery_key = make_profile(store, "home", "Earlier")
    copy = backup.backup_copy(store, "home").path
    clock.advance(3600)
    _change(store, "home", "Later")
    store.reset_password("home", OTHER_PASSWORD, recovery_key=recovery_key).close()
    current = store.path("home").read_bytes()
    safety_before = _safety(store)

    # A copy that does not open: damaged, or the wrong password. Nothing changes.
    damaged = copy.with_name("damaged.household")
    blob = bytearray(copy.read_bytes())
    blob[-20] ^= 1
    damaged.write_bytes(bytes(blob))
    with pytest.raises(DamagedFile):
        backup.restore(store, "home", damaged, password=PASSWORD)
    with pytest.raises(WrongSecret):
        backup.restore(store, "home", copy, password=OTHER_PASSWORD)
    with pytest.raises(backup.BackupError, match="could not be read"):
        backup.restore(store, "home", copy.with_name("missing.household"), password=PASSWORD)
    assert store.path("home").read_bytes() == current
    assert _safety(store) == safety_before

    # The profile is open in a running copy of the app.
    held = store.open("home", OTHER_PASSWORD)
    with pytest.raises(InUse, match="Lock or close"):
        backup.restore(store, "home", copy, password=PASSWORD)
    held.close()
    assert store.path("home").read_bytes() == current
    assert _safety(store) == safety_before

    # A good copy, with the password it had when it was made.
    clock.advance(60)
    replaced = backup.restore(store, "HOME", copy, password=PASSWORD)
    assert store.list() == ["home"]
    assert store.path("home").read_bytes() == copy.read_bytes()
    restored = store.open("home", PASSWORD)
    assert account_names(restored) == ["Earlier"]
    restored.close()
    # The file it replaced is in the safety folder, as it was.
    assert _safety(store) == [*safety_before, replaced.path]
    assert replaced.path.read_bytes() == current
    assert _opens_with(replaced.path, OTHER_PASSWORD) == ["Earlier", "Later"]

    # Under a name that does not exist, with the copy's recovery key: the profile is made.
    assert backup.restore(store, "moved", copy, recovery_key=recovery_key) is None
    assert store.list() == ["home", "moved"]
    moved = store.open("moved", PASSWORD)
    assert account_names(moved) == ["Earlier"]
    moved.close()
    with pytest.raises(ProfileError):
        backup.restore(store, "not a name!", copy, password=PASSWORD)

