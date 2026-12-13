"""The `household` command: start the app, or manage profiles.

    uv run household                      start the engine and open the sign-in screen
    uv run household --demo               start with the demo profile already open
    uv run household --no-browser         start the engine and print the address to open
    uv run household demo                 rebuild the synthetic demo profile
    uv run household profile list
    uv run household profile create NAME            asks for a password, prints the recovery key
    uv run household profile new-recovery-key NAME  asks for the password, prints a new key
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
import threading
import webbrowser

import uvicorn

from household import demo
from household.api import create_app
from household.api.session import ENTER_PATH, SessionKeyError
from household.config import ConfigError
from household.profiles import ProfileError, ProfileStore
from household.protection import ProtectionError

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
        create_app(start_key=start_key), host=check_host(host), port=port, log_level="warning"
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
    server.run()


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

    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "demo":
            store = ProfileStore()
            demo.build(store, arguments.seed)
            print(f"Built the demo profile at {store.path(demo.DEMO_NAME)}")
            print(f"Its password is {demo.DEMO_PASSWORD}")
        elif arguments.command == "profile":
            _profile_command(arguments)
        else:
            start(arguments.host, arguments.port, not arguments.no_browser, arguments.demo)
    except (LauncherError, ProfileError, ProtectionError, ConfigError, SessionKeyError) as error:
        said = f"Household: {error}"
        if getattr(error, "kind", None) == "wrong" and getattr(error, "wait_seconds", None):
            said += f" You can try again in {error.wait_seconds} seconds."
        sys.exit(said)


if __name__ == "__main__":
    main()
