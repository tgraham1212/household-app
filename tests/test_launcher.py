"""The `household` command: starting the app and managing profiles (design Decision 13;
requirements 3.4, 8.7 and 8.15)."""

import re

import pytest
from household import demo, launcher
from protection_tools import OTHER_PASSWORD, PASSWORD, account_names, make_profile

KEY_FORM = re.compile(r"([A-Z2-7]{4}-){7}[A-Z2-7]{4}")


@pytest.fixture
def typed(monkeypatch, store):
    """Stand in for the keyboard: the passwords to be typed, and the prompts that asked."""
    answers, prompts = [], []

    def ask(prompt):
        prompts.append(prompt)
        return answers.pop(0)

    monkeypatch.setattr(launcher.getpass, "getpass", ask)
    monkeypatch.setattr(launcher, "ProfileStore", lambda: store)
    return answers, prompts


def test_first_start_builds_the_demo_without_opening_it(started, store):
    launcher.main(["--no-browser", "--port", "8399"])
    sign_in = started["app"].state.sign_in
    assert store.list() == ["demo"]
    assert sign_in.open_name is None, "opening it takes its password, like any profile"
    assert sign_in.locked_name is None


def test_a_later_start_builds_nothing(started, store):
    make_profile(store, "home")
    launcher.main(["--no-browser", "--port", "8399"])
    assert store.list() == ["home"]
    assert started["app"].state.sign_in.open_name is None


def test_demo_switch_opens_the_demo_profile(started, store, capsys):
    launcher.main(["--demo", "--no-browser", "--port", "8399"])
    sign_in = started["app"].state.sign_in
    assert sign_in.open_name == "demo"
    assert len(account_names(sign_in.opened())) == 3
    assert demo.DEMO_PASSWORD not in capsys.readouterr().out
    sign_in.lock()

    # With other profiles present and no demo yet, the switch builds it first.
    store.delete("demo")
    make_profile(store, "home")
    launcher.main(["--demo", "--no-browser", "--port", "8399"])
    assert started["app"].state.sign_in.open_name == "demo"
    assert store.list() == ["demo", "home"]


def test_profile_create_asks_twice_and_prints_the_key_once(typed, store, capsys):
    answers, prompts = typed
    answers += [PASSWORD, PASSWORD]
    launcher.main(["profile", "create", "home"])
    printed = capsys.readouterr().out
    assert len(prompts) == 2 and "again" in prompts[1]
    assert "Created profile 'home'." in printed
    keys = KEY_FORM.findall(printed)
    assert len(keys) == 1, "the recovery key is printed once"
    assert "shown this once" in printed
    assert PASSWORD not in printed

    # The profile is closed, opens with the password typed, and the key printed is its key.
    key = next(line.strip() for line in printed.splitlines() if KEY_FORM.fullmatch(line.strip()))
    store.open("home", PASSWORD).close()
    store.reset_password("home", OTHER_PASSWORD, recovery_key=key).close()

    # Two different passwords, and a short one: nothing is created.
    answers += [PASSWORD, PASSWORD + "x"]
    with pytest.raises(SystemExit, match="not the same"):
        launcher.main(["profile", "create", "second"])
    answers += ["only eleven", "only eleven"]
    with pytest.raises(SystemExit, match="at least 12 characters"):
        launcher.main(["profile", "create", "second"])
    answers += [PASSWORD, PASSWORD]
    with pytest.raises(SystemExit, match="already exists"):
        launcher.main(["profile", "create", "HOME"])
    assert store.list() == ["home"]


def test_profile_list_names_leftover_files(typed, store, capsys):
    make_profile(store, "demo")
    make_profile(store, "home")
    store.open("home", PASSWORD).close()
    (store.folder / "old.db").write_bytes(b"SQLite format 3\x00 an earlier version's file")

    launcher.main(["profile", "list"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == ["demo", "home  (last used)"]
    assert len(lines) == 3
    assert lines[2].startswith("old.db  is an unprotected file")
    assert "It was not opened" in lines[2]


def test_profile_open_was_removed_and_says_why(typed, store):
    make_profile(store, "home")
    for command in (["profile", "open", "home"], ["profile", "open"]):
        with pytest.raises(SystemExit, match="removed.*sign-in screen"):
            launcher.main(command)
    assert store.last_used() is None


def test_demo_command_states_the_password(typed, store, capsys):
    launcher.main(["demo"])
    printed = capsys.readouterr().out
    assert "demo.household" in printed
    assert "Its password is household-demo" in printed
    store.open("demo", "household-demo").close()


def test_commands_meet_the_wait_after_a_wrong_password(typed, store, capsys):
    answers, _ = typed
    old_key = make_profile(store, "home")
    answers.append(OTHER_PASSWORD)
    with pytest.raises(SystemExit, match="does not open the home profile. You can try again in 2"):
        launcher.main(["profile", "new-recovery-key", "home"])
    answers.append(PASSWORD)
    with pytest.raises(SystemExit, match="Wait 2 seconds"):
        launcher.main(["profile", "new-recovery-key", "home"])

    store.clock.advance(2)
    answers.append(PASSWORD)
    launcher.main(["profile", "new-recovery-key", "home"])
    printed = capsys.readouterr().out
    new_key = KEY_FORM.search(printed).group(0)
    assert new_key != old_key and "no longer opens 'home'" in printed
    store.reset_password("home", OTHER_PASSWORD, recovery_key=new_key).close()
