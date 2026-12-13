"""The `household` command: start the app, or manage profiles.

    uv run household                      start the engine and open the sign-in screen
    uv run household --demo               start with the demo profile already open
    uv run household --no-browser         start the engine and print the address to open
    uv run household demo                 rebuild the synthetic demo profile
    uv run household profile list
    uv run household profile create NAME            asks for a password, prints the recovery key
    uv run household profile new-recovery-key NAME  asks for the password, prints a new key
    uv run household backup folder PATH   set where backup copies are kept
    uv run household backup now NAME      make a backup copy without signing in
    uv run household backup list NAME     list the safety and backup copies
    uv run household restore NAME FILE    put a copy in the place of a profile
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn

from household import backup, demo
from household.api import create_app
from household.api.session import ENTER_PATH, SessionKeyError
from household.config import ConfigError
from household.profiles import ProfileError, ProfileStore
from household.protection import ProtectionError, pc_lock, windows_confirm

LOOPBACK = "127.0.0.1"
DEFAULT_PORT = 8321
# The window program hands the engine its start-up key through this setting.
START_KEY_SETTING = "HOUSEHOLD_START_KEY"

OPEN_WAS_REMOVED = (
    "The `profile open` command was removed. A profile is now chosen on the sign-in screen "
    "and opened there with its password."
)
KEEP_THE_KEY = (
    "This is the profile's recovery key. It is shown this once and kept nowhere by the app.\n"
    "Write it down or print it, and keep it somewhere safe, away from this PC:"
)


class LauncherError(Exception):
    """The app was asked to start in a way it refuses."""


def check_host(host: str) -> str:
    """The engine answers this PC only (requirement 5.1)."""
    if host != LOOPBACK:
        raise LauncherError(
            f"The engine only listens on {LOOPBACK} (this PC). It will not listen on {host!r}, "
            "because that could let other devices reach your financial data."
        )
    return host


def make_server(
    host: str = LOOPBACK, port: int = DEFAULT_PORT, start_key: str | None = None
) -> uvicorn.Server:
    settings = uvicorn.Config(
        # The real engine asks Windows itself to confirm the person (requirement 8.11).
        create_app(start_key=start_key, confirm_windows=windows_confirm.confirm),
        host=check_host(host),
        port=port,
        log_level="warning",
    )
    return uvicorn.Server(settings)


def entrance(port: int, start_key: str) -> str:
    """The address that exchanges the start-up key for a session (requirement 5.9)."""
    return f"http://{LOOPBACK}:{port}{ENTER_PATH}?key={start_key}"


def prepare_first_run(store: ProfileStore) -> None:
    """With no profiles yet, build the demo so there is something to sign in to.
    It is not opened: that takes its password, like any profile."""
    if not store.list():
        demo.build(store)


def open_demo(app) -> None:
    """The developer's `--demo` switch: the demo profile is open without its password
    being typed (requirement 8.15). The window program never asks for this."""
    sign_in = app.state.sign_in
    if not sign_in.store.exists(demo.DEMO_NAME):
        demo.build(sign_in.store)
    sign_in.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)


def start(host: str, port: int, open_screen: bool, with_demo: bool = False) -> None:
    # Taken out of the environment so that nothing the engine starts inherits it.
    supplied = os.environ.pop(START_KEY_SETTING, None)
    server = make_server(host, port, supplied)
    app = server.config.app
    prepare_first_run(app.state.sign_in.store)
    if with_demo:
        open_demo(app)
    way_in = entrance(port, app.state.session.start_key)
    if open_screen:
        said = f"Household is running at http://{LOOPBACK}:{port}/  (press Ctrl+C to stop)"
        threading.Timer(1.0, webbrowser.open, args=(way_in,)).start()
    elif supplied is None:
        said = f"Household is running. Open it once at {way_in}  (press Ctrl+C to stop)"
    else:
        # Whoever supplied the key already has it; it is not repeated here.
        said = f"Household is running on port {port} for the program that started it."
    print(said, flush=True)  # flushed, so it is seen at once when output goes to a file
    # The open profile closes when Windows is locked or the PC sleeps (requirement 8.12).
    listener = pc_lock.lock_with_the_pc(app.state.sign_in)
    try:
        server.run()
    finally:
        listener.stop()


def ask_new_password() -> str:
    """Ask for a new password twice, without showing it."""
    password = getpass.getpass("New password (at least 12 characters): ")
    if getpass.getpass("The same password again: ") != password:
        raise LauncherError("The two passwords are not the same. Nothing was changed.")
    return password


def _profile_command(arguments: argparse.Namespace) -> None:
    store = ProfileStore()
    if arguments.action == "list":
        last_used = store.last_used()
        for name in store.list():
            print(f"{name}  (last used)" if name == last_used else name)
        for leftover in store.leftovers():
            print(
                f"{leftover}  is an unprotected file from an earlier version of the app. "
                "It was not opened."
            )
    elif arguments.action == "create":
        profile, recovery_key = store.create(arguments.name, ask_new_password())
        profile.close()
        print(f"Created profile {arguments.name!r}.")
        print(KEEP_THE_KEY)
        print(f"    {recovery_key}")
    elif arguments.action == "new-recovery-key":
        name = store.stored_name(arguments.name)
        recovery_key = store.new_recovery_key(name, getpass.getpass(f"Password for {name}: "))
        print(f"The earlier recovery key no longer opens {name!r}. Copies made before now")
        print("still open with the key they had then.")
        print(KEEP_THE_KEY)
        print(f"    {recovery_key}")
    elif arguments.action == "open":
        raise LauncherError(OPEN_WAS_REMOVED)




def _local(made) -> str:
    """A copy's time as this PC's clock shows it."""
    return made.astimezone().strftime("%Y-%m-%d %H:%M:%S")


def _backup_command(arguments: argparse.Namespace) -> None:
    store = ProfileStore()
    if arguments.action == "folder":
        folder = backup.set_backup_folder(store, arguments.path)
        print(f"Backup copies will be kept in {folder}")
        print("A copy is made at each sign-in when the profile has changed.")
        return
    name = store.stored_name(arguments.name)
    if arguments.action == "now":
        before = {copy.path for copy in backup.copies(store, name)}
        copy = backup.backup_copy(store, name)
        made = "Made the backup copy" if copy.path not in before else "The newest backup copy"
        said = "" if copy.path not in before else "  (the profile has not changed since)"
        print(f"{made} {copy.path}{said}")
    elif arguments.action == "list":
        folder = backup.backup_folder(store)
        print(f"Backup folder: {folder}" if folder else backup.NO_FOLDER_SET)
        found = backup.copies(store, name)
        if not found:
            print(f"There are no copies of {name!r} yet.")
        for copy in reversed(found):  # newest first
            print(f"{_local(copy.made)}  {copy.kind:<6}  {copy.path}")


def _restore_command(arguments: argparse.Namespace) -> None:
    store = ProfileStore()
    password = getpass.getpass("Password of the copy (leave empty to use its recovery key): ")
    recovery_key = None if password else getpass.getpass("Recovery key of the copy: ")
    replaced = backup.restore(
        store,
        arguments.name,
        Path(arguments.file),
        password=password or None,
        recovery_key=recovery_key,
    )
    print(f"Restored {arguments.name!r} from {arguments.file}")
    if replaced is None:
        print("There was no profile of that name, so the restore created it.")
    else:
        print(f"The file it replaced was kept as {replaced.path}")
    print("It opens with the password and the recovery key the copy had when it was made.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="household", description="Household finance app.")
    parser.add_argument("--host", default=LOOPBACK, help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true", help="do not open the screen")
    parser.add_argument(
        "--demo", action="store_true", help="start with the demo profile already open"
    )
    commands = parser.add_subparsers(dest="command")

    demo_parser = commands.add_parser("demo", help="rebuild the synthetic demo profile")
    demo_parser.add_argument("--seed", type=int, default=demo.DEFAULT_SEED)

    profile = commands.add_parser("profile", help="list or create profiles")
    actions = profile.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="list the profiles")
    actions.add_parser("create", help="create a profile").add_argument("name")
    actions.add_parser("new-recovery-key", help="replace a profile's recovery key").add_argument(
        "name"
    )
    actions.add_parser("open").add_argument("name", nargs="?")  # removed; says why

    copies = commands.add_parser("backup", help="set the backup folder, make or list copies")
    kinds = copies.add_subparsers(dest="action", required=True)
    kinds.add_parser("folder", help="set where backup copies are kept").add_argument("path")
    kinds.add_parser("now", help="make a backup copy now").add_argument("name")
    kinds.add_parser("list", help="list a profile's copies").add_argument("name")

    restoring = commands.add_parser("restore", help="put a copy in the place of a profile")
    restoring.add_argument("name")
    restoring.add_argument("file")

    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "demo":
            store = ProfileStore()
            demo.build(store, arguments.seed)
            print(f"Built the demo profile at {store.path(demo.DEMO_NAME)}")
            print(f"Its password is {demo.DEMO_PASSWORD}")
        elif arguments.command == "backup":
            _backup_command(arguments)
        elif arguments.command == "restore":
            _restore_command(arguments)
        elif arguments.command == "profile":
            _profile_command(arguments)
        else:
            start(arguments.host, arguments.port, not arguments.no_browser, arguments.demo)
    except (
        LauncherError,
        ProfileError,
        ProtectionError,
        ConfigError,
        SessionKeyError,
        backup.BackupError,
    ) as error:
        said = f"Household: {error}"
        if getattr(error, "kind", None) == "wrong" and getattr(error, "wait_seconds", None):
            said += f" You can try again in {error.wait_seconds} seconds."
        sys.exit(said)


if __name__ == "__main__":
    main()
