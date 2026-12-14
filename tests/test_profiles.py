"""Requirements 3.1 to 3.4: separate profiles, one encrypted file each."""

import pytest
from household import storage
from household.profiles import ProfileError
from household.protection import InvalidPassword, format
from household.protection.signin import SignIn
from protection_tools import OTHER_PASSWORD, PASSWORD, account_names, add_account


def _create(store, name, *accounts, password=PASSWORD):
    profile, _ = store.create(name, password)
    for account in accounts:
        add_account(profile, account)
    profile.close()


def _accounts(store, name, password=PASSWORD):
    profile = store.open(name, password)
    try:
        return account_names(profile)
    finally:
        profile.close()


def test_new_profile_has_the_current_layout(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        tables = {
            row["name"]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        assert {"accounts", "transactions"} <= tables
        assert storage.schema_version(connection) == storage.latest_version()
    profile.close()


def test_list_profiles(store):
    assert store.list() == []
    _create(store, "home")
    _create(store, "demo")
    assert store.list() == ["demo", "home"]


def test_create_profile(store):
    _create(store, "home")
    assert store.list() == ["home"]
    assert _accounts(store, "home") == []

    profile = store.open("home", PASSWORD)
    add_account(profile, "Checking")
    profile.close()
    before = store.path("home").read_bytes()
    for taken in ("home", "HOME"):
        with pytest.raises(ProfileError) as refused:
            store.create(taken, OTHER_PASSWORD)
        assert refused.value.kind == "exists"
    assert store.path("home").read_bytes() == before, "the existing profile is unchanged"
    assert _accounts(store, "home") == ["Checking"]

    for bad in (
        "..\\other",
        "../other",
        "",
        "a" * 41,
        "my profile",
        "home.household",
        "home.db",
        "nul",
        "c:x",
    ):
        with pytest.raises(ProfileError) as refused:
            store.create(bad, PASSWORD)
        assert refused.value.kind == "invalid"
    with pytest.raises(InvalidPassword):
        store.create("short", "only eleven")
    assert [path.name for path in store.data_dir.rglob("*.household*")] == ["home.household"]

    _create(store, "a" * 40)
    _create(store, "My_Profile-2")


def test_switch_profile_isolates_data(store):
    _create(store, "demo", "Demo Checking")
    _create(store, "home", "Home Checking", password=OTHER_PASSWORD)
    sign_in = SignIn(store)

    assert sign_in.open_name is None
    sign_in.open("demo", PASSWORD)
    assert sign_in.open_name == "demo"
    first = sign_in.opened()
    assert account_names(first) == ["Demo Checking"]

    sign_in.open("home", OTHER_PASSWORD)
    assert sign_in.open_name == "home"
    assert account_names(sign_in.opened()) == ["Home Checking"]
    assert first.closed, "demo was closed: one profile is open at a time"

    with pytest.raises(ProfileError) as refused:
        sign_in.open("missing", PASSWORD)
    assert refused.value.kind == "missing"
    assert sign_in.open_name == "home", "the open profile stays the same"
    assert account_names(sign_in.opened()) == ["Home Checking"]
    sign_in.lock()


def test_profile_is_single_file(store):
    profile, _ = store.create("home", PASSWORD)
    add_account(profile, "Checking")
    profile.close()
    assert sorted(path.name for path in store.folder.iterdir()) == ["home.household"]

    # A file from before profiles were encrypted is left alone and left out.
    old = store.folder / "old.db"
    old.write_bytes(b"SQLite format 3\x00 an earlier version's file")
    assert store.list() == ["home"]
    assert store.leftovers() == ["old.db"]
    assert not store.exists("old")
    with pytest.raises(ProfileError) as refused:
        store.open("old", PASSWORD)
    assert refused.value.kind == "missing"
    assert old.read_bytes().startswith(b"SQLite format 3"), "it was not touched"


def test_last_used_profile_is_remembered(store):
    assert store.last_used() is None
    _create(store, "demo")
    _create(store, "home")
    assert store.last_used() is None, "creating a profile through the store opens nothing"
    store.open("home", PASSWORD).close()
    assert store.last_used() == "home"
    store.open("DEMO", PASSWORD).close()
    assert store.last_used() == "demo", "the name is kept as the file carries it"

    store.delete("demo")
    assert store.last_used() is None
    assert store.list() == ["home"]


def test_deleting_a_profile_removes_its_file_and_its_windows_secret(store, credentials):
    _create(store, "home")
    profile_id = format.read(store.path("home").read_bytes()).header["profile_id"]
    assert list(credentials) == [f"profile-lock:{profile_id}"]

    # Refused while it is open somewhere.
    held = store.open("home", PASSWORD)
    with pytest.raises(Exception, match="open in another copy"):
        store.delete("home")
    assert store.list() == ["home"]
    held.close()

    store.delete("home")
    assert store.list() == []
    assert credentials == {}
    assert not any(store.folder.iterdir())
    with pytest.raises(ProfileError):
        store.delete("home")
