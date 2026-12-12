"""Requirements 3.1 to 3.4: separate, switchable profiles."""

import pytest
from household import storage
from household.profiles import ProfileError


def _add_account(store, profile, name):
    connection = storage.open_profile(store.path(profile))
    connection.execute(
        "INSERT INTO accounts (name, kind, currency) VALUES (?, 'checking', 'USD')", (name,)
    )
    connection.commit()
    connection.close()


def _account_names(store):
    connection = store.connect()
    try:
        return [row["name"] for row in connection.execute("SELECT name FROM accounts")]
    finally:
        connection.close()


def test_new_profile_has_the_current_layout(store):
    store.create("home")
    connection = storage.open_profile(store.path("home"))
    tables = {
        row["name"]
        for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    assert {"accounts", "transactions"} <= tables
    assert storage.schema_version(connection) == 1
    connection.close()


def test_list_profiles(store):
    assert store.list() == []
    store.create("home")
    store.create("demo")
    assert store.list() == ["demo", "home"]


def test_create_profile(store):
    store.create("home")
    store.switch("home")
    assert store.list() == ["home"]
    assert _account_names(store) == []

    _add_account(store, "home", "Checking")
    for taken in ("home", "HOME"):
        with pytest.raises(ProfileError) as refused:
            store.create(taken)
        assert refused.value.kind == "exists"
    assert _account_names(store) == ["Checking"], "the existing profile is unchanged"

    for bad in ("..\\other", "../other", "", "a" * 41, "my profile", "home.db", "nul", "c:x"):
        with pytest.raises(ProfileError) as refused:
            store.create(bad)
        assert refused.value.kind == "invalid"
    assert [path.name for path in store.data_dir.rglob("*.db")] == ["home.db"]

    store.create("a" * 40)
    store.create("My_Profile-2")


def test_switch_profile_isolates_data(store):
    store.create("demo")
    store.create("home")
    _add_account(store, "demo", "Demo Checking")
    _add_account(store, "home", "Home Checking")

    assert store.open_name() is None
    store.switch("demo")
    assert store.open_name() == "demo"
    assert _account_names(store) == ["Demo Checking"]

    store.switch("home")
    assert store.open_name() == "home"
    assert _account_names(store) == ["Home Checking"]

    with pytest.raises(ProfileError) as refused:
        store.switch("missing")
    assert refused.value.kind == "missing"
    assert store.open_name() == "home", "the open profile stays the same"


def test_profile_is_single_file(store):
    store.create("home")
    store.switch("home")
    _add_account(store, "home", "Checking")
    assert sorted(path.name for path in store.folder.iterdir()) == ["home.db"]
