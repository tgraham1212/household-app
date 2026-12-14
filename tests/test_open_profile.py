"""The open profile: a database in memory, saved whole after each change (design
Decisions 4 and 5; requirements 8.1, 9.1 and 9.2)."""

import sqlite3
import threading

import pytest
from household import storage
from household.protection import NotOpen, SaveFailed, format, guard, locks, opened, saving
from protection_tools import PASSWORD, TEST_COST, account_names, add_account


@pytest.fixture
def path(tmp_path):
    return tmp_path / "profiles" / "home.household"


def _open(path, **options):
    return opened.open_file("home", path, password=PASSWORD, **options)


def test_a_change_survives_closing_and_reopening(path):
    profile, recovery_key = opened.create("home", path, PASSWORD, TEST_COST)
    with profile.read() as connection:
        assert storage.schema_version(connection) == storage.latest_version()
    add_account(profile, "Checking")
    add_account(profile, "Savings")
    profile.close()

    reopened = _open(path)
    assert account_names(reopened) == ["Checking", "Savings"]
    reopened.close()

    # The recovery key opens the same data.
    by_key = opened.open_file("home", path, recovery_key=recovery_key)
    assert account_names(by_key) == ["Checking", "Savings"]
    by_key.close()


def test_the_database_exists_in_memory_only(path):
    profile, _ = opened.create("home", path, PASSWORD, TEST_COST)
    add_account(profile, "Checking")
    with profile.read() as connection:
        files = [row["file"] for row in connection.execute("PRAGMA database_list")]
        # Layout 2 rebuilds two tables, after which SQLite lists its scratch database too.
        # Neither has a file, and the next line shows that scratch space is memory.
        assert set(files) == {""}, "the connection is to memory, not to a file"
        assert connection.execute("PRAGMA temp_store").fetchone()[0] == 2, "scratch in memory"
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert sorted(found.name for found in path.parent.iterdir()) == ["home.household"]
    assert path.read_bytes().startswith(b"HOUSEHLD")
    profile.close()


def test_a_failed_block_changes_nothing(path):
    profile, _ = opened.create("home", path, PASSWORD, TEST_COST)
    add_account(profile, "Checking")
    before = path.read_bytes()

    with pytest.raises(sqlite3.IntegrityError), profile.change() as connection:
        connection.execute(
            "INSERT INTO accounts (name, kind, currency) VALUES ('Half', 'checking', 'USD')"
        )
        connection.execute(
            "INSERT INTO accounts (name, kind, currency) VALUES ('Bad', 'no-such-kind', 'USD')"
        )
    assert account_names(profile) == ["Checking"], "the first row of the block is gone too"
    assert path.read_bytes() == before, "nothing was saved"
    profile.close()


def test_a_failed_save_leaves_memory_matching_disk(path, monkeypatch):
    profile, _ = opened.create("home", path, PASSWORD, TEST_COST, sleep=lambda seconds: None)
    add_account(profile, "Checking")
    before = path.read_bytes()

    def refuse(source, target):
        raise PermissionError(5, "Access is denied")

    with monkeypatch.context() as patch:
        patch.setattr(saving.os, "replace", refuse)
        with pytest.raises(SaveFailed):
            add_account(profile, "Refused")
        with pytest.raises(SaveFailed):
            profile.replace_locks(recovery=locks.recovery_lock(locks.new_recovery_key(), b"k" * 32))
    assert account_names(profile) == ["Checking"]
    assert profile.header == format.read(before).header, "the earlier locks are back in memory"
    assert path.read_bytes() == before
    assert not saving.beside(path).exists()

    add_account(profile, "Saved")
    profile.close()
    reopened = _open(path)
    assert account_names(reopened) == ["Checking", "Saved"]
    reopened.close()


def test_closing_leaves_nothing_held(path):
    profile, _ = opened.create("home", path, PASSWORD, TEST_COST)
    add_account(profile, "Checking")
    assert not profile.closed
    profile.close()
    assert profile.closed

    for use in (
        lambda: account_names(profile),
        lambda: add_account(profile, "After closing"),
        lambda: profile.header,
        lambda: profile.unlocked_copy_of_key(),
        lambda: profile.save(),
    ):
        with pytest.raises(NotOpen, match="closed"):
            use()
    assert profile._data_key is None and profile._header is None and profile._connection is None
    profile.close()  # closing twice is not an error

    # The hold is released: the profile opens again, and holds what was saved.
    guard.hold(path).release()
    reopened = _open(path)
    assert account_names(reopened) == ["Checking"]
    reopened.close()


def test_requests_on_several_threads_share_the_one_connection(path):
    profile, _ = opened.create("home", path, PASSWORD, TEST_COST)
    failures = []

    def work(number):
        try:
            for step in range(5):
                add_account(profile, f"Account {number}-{step}")
                account_names(profile)
        except Exception as error:  # noqa: BLE001 - any failure fails the test
            failures.append(error)

    threads = [threading.Thread(target=work, args=(number,)) for number in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert failures == []
    assert len(account_names(profile)) == 20
    profile.close()
    reopened = _open(path)
    assert len(account_names(reopened)) == 20
    reopened.close()


def test_an_older_layout_is_upgraded_at_opening(path):
    # A file whose database was made before the first layout existed.
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    empty = storage.open_profile()
    empty.execute("CREATE TABLE placeholder (x)")
    empty.commit()
    saving.save(path, format.write(header, data_key, empty.serialize()))
    empty.close()

    asked = []
    profile = _open(path, before_upgrade=lambda: asked.append(path.read_bytes()))
    assert len(asked) == 1, "the caller is told before the layout is changed"
    with profile.read() as connection:
        assert storage.schema_version(connection) == storage.latest_version()
    assert path.read_bytes() != asked[0], "the upgraded profile was saved"
    add_account(profile, "Checking")
    profile.close()

    again = _open(path, before_upgrade=lambda: asked.append("again"))
    assert len(asked) == 1, "nothing is due the second time"
    assert account_names(again) == ["Checking"]
    again.close()
