"""The `household` command: starting the app and managing profiles (design Decision 13;
requirements 3.4, 8.7 and 8.15)."""

import re
from datetime import datetime

import pytest
from household import backup, config, demo, launcher
from protection_tools import OTHER_PASSWORD, PASSWORD, account_names, add_account, make_profile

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

# -- the backup and restore commands (design Decision 12) -------------------------

def test_backup_commands(typed, store, clock, tmp_path, capsys):
    make_profile(store, "home", "Checking")
    with pytest.raises(SystemExit, match="No backup folder is set"):
        launcher.main(["backup", "now", "home"])
    launcher.main(["backup", "list", "home"])
    assert capsys.readouterr().out.splitlines() == [
        "No backup folder is set.",
        "There are no copies of 'home' yet.",
    ]

    folder = tmp_path / "second disk" / "Household backups"
    launcher.main(["backup", "folder", str(folder)])
    assert f"Backup copies will be kept in {folder}" in capsys.readouterr().out
    assert backup.backup_folder(store) == folder
    with pytest.raises(SystemExit, match="inside the project folder"):
        launcher.main(["backup", "folder", str(config.project_root() / "backups")])
    assert backup.backup_folder(store) == folder

    launcher.main(["backup", "now", "home"])
    (copy,) = [found.path for found in backup.copies(store, "home")]
    assert capsys.readouterr().out.strip() == f"Made the backup copy {copy}"
    launcher.main(["backup", "now", "home"])
    assert "has not changed since" in capsys.readouterr().out
    assert len(backup.copies(store, "home")) == 1

    clock.advance(90)
    safety = backup.safety_copy(store, "home").path
    launcher.main(["backup", "list", "home"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"Backup folder: {folder}"
    assert lines[1].endswith(f"safety  {safety}"), "newest first"
    assert lines[2].endswith(f"backup  {copy}")
    local = datetime.fromtimestamp(clock.now - 90).strftime("%Y-%m-%d %H:%M:%S")
    assert lines[2].startswith(local), "dates are this PC's local time"
    with pytest.raises(SystemExit, match="no profile named 'other'"):
        launcher.main(["backup", "list", "other"])

def test_restore_command(typed, store, clock, tmp_path, capsys):
    answers, prompts = typed
    recovery_key = make_profile(store, "home", "Earlier")
    backup.set_backup_folder(store, str(tmp_path / "backups"))
    copy = backup.backup_copy(store, "home").path
    profile = store.open("home", PASSWORD)
    add_account(profile, "Later")
    profile.close()
    changed = store.path("home").read_bytes()

    # The wrong password for the copy: refused, nothing replaced.
    answers.append(OTHER_PASSWORD)
    with pytest.raises(SystemExit, match="password does not open the copy"):
        launcher.main(["restore", "home", str(copy)])
    assert store.path("home").read_bytes() == changed

    # The copy's password.
    clock.advance(60)
    answers.append(PASSWORD)
    launcher.main(["restore", "home", str(copy)])
    printed = capsys.readouterr().out
    (kept,) = [found.path for found in backup.copies(store, "home") if found.kind == "safety"]
    assert f"The file it replaced was kept as {kept}" in printed
    assert kept.read_bytes() == changed
    assert store.path("home").read_bytes() == copy.read_bytes()
    assert PASSWORD not in printed

    # No password typed: the recovery key is asked for. A new name creates the profile.
    answers += ["", recovery_key]
    launcher.main(["restore", "arrived", str(copy)])
    assert "Recovery key" in prompts[-1]
    assert "the restore created it" in capsys.readouterr().out
    assert store.list() == ["arrived", "home"]
    arrived = store.open("arrived", PASSWORD)
    assert account_names(arrived) == ["Earlier"]
    arrived.close()

# -- the connections commands (connected-accounts, design Decision 10) --------------

def test_connections_commands(typed, store, double, capsys):
    from plaid_double import bank, broker, count, hold

    answers, prompts = typed
    make_profile(store, "home")
    hold(double, bank(), broker())

    answers.append(PASSWORD)
    launcher.main(["connections", "list", "Home"])
    assert prompts == ["Password for home: "], "the password is asked for, not given as text"
    assert capsys.readouterr().out.splitlines() == [
        "'home' has no connections.",
        "2 logins on this PC are not in 'home' yet. "
        "Attach them with: household connections take-over home",
    ]
    assert double.requests == []

    answers.append(PASSWORD)
    launcher.main(["connections", "take-over", "home"])
    assert capsys.readouterr().out.splitlines() == [
        "Taken over: First Example Bank",
        "Taken over: Example Brokerage",
    ]
    answers.append(PASSWORD)
    with pytest.raises(SystemExit, match="Household: There is nothing to take over."):
        launcher.main(["connections", "take-over", "home"])

    answers.append(PASSWORD)
    launcher.main(["connections", "refresh", "home"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "Reading from Plaid. This can take a minute."
    assert lines[1:3] == ["  Example Brokerage", "  First Example Bank"]
    assert lines[3].startswith("Example Brokerage: 2 accounts, 5 positions")
    assert lines[4].startswith("First Example Bank: 2 accounts, 3 new or changed transactions")
    assert lines[5:] == [
        "All connections were read.",
        "A safety copy of the profile was made first.",
    ]

    answers.append(PASSWORD)
    launcher.main(["connections", "list", "home"])
    listed = capsys.readouterr().out.splitlines()
    assert len(listed) == 2 and listed[0].startswith("Example Brokerage  (last refreshed: 20")

    # The profile was closed each time, and holds what was read.
    profile = store.open("home", PASSWORD)
    assert count(profile, "accounts") == 4 and count(profile, "transactions") == 3
    profile.close()

    # A wrong password and an unknown profile are refused as for any command.
    answers.append(OTHER_PASSWORD)
    with pytest.raises(SystemExit, match="does not open the home profile"):
        launcher.main(["connections", "refresh", "home"])
    with pytest.raises(SystemExit, match="no profile named 'other'"):
        launcher.main(["connections", "list", "other"])
