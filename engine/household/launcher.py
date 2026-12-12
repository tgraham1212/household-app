"""The `household` command: start the app, or manage profiles.

    uv run household                      start the engine and open the screen
    uv run household demo                 rebuild the synthetic demo profile
    uv run household profile list
    uv run household profile create NAME
    uv run household profile open NAME
"""

from __future__ import annotations

import argparse
import sys
import threading
import webbrowser

import uvicorn

from household import demo
from household.api import create_app
from household.config import ConfigError
from household.profiles import ProfileError, ProfileStore

LOOPBACK = "127.0.0.1"
DEFAULT_PORT = 8321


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


def make_server(host: str = LOOPBACK, port: int = DEFAULT_PORT) -> uvicorn.Server:
    settings = uvicorn.Config(
        create_app(), host=check_host(host), port=port, log_level="warning"
    )
    return uvicorn.Server(settings)


def prepare_first_run(store: ProfileStore) -> None:
    """With no profiles yet, build the demo so there is something to see."""
    if not store.list():
        demo.build(store)
    if store.open_name() is None:
        names = store.list()
        store.switch(demo.DEMO_NAME if demo.DEMO_NAME in names else names[0])


def start(host: str, port: int, open_screen: bool) -> None:
    server = make_server(host, port)
    prepare_first_run(ProfileStore())
    address = f"http://{LOOPBACK}:{port}/"
    print(f"Household is running at {address}  (press Ctrl+C to stop)")
    if open_screen:
        threading.Timer(1.0, webbrowser.open, args=(address,)).start()
    server.run()


def _profile_command(arguments: argparse.Namespace) -> None:
    store = ProfileStore()
    if arguments.action == "list":
        open_name = store.open_name()
        for name in store.list():
            print(f"{name}  (open)" if name == open_name else name)
    elif arguments.action == "create":
        store.create(arguments.name)
        print(f"Created profile {arguments.name!r}.")
    elif arguments.action == "open":
        print(f"The app will now open profile {store.switch(arguments.name)!r}.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="household", description="Household finance app.")
    parser.add_argument("--host", default=LOOPBACK, help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true", help="do not open the screen")
    commands = parser.add_subparsers(dest="command")

    demo_parser = commands.add_parser("demo", help="rebuild the synthetic demo profile")
    demo_parser.add_argument("--seed", type=int, default=demo.DEFAULT_SEED)

    profile = commands.add_parser("profile", help="list, create or open a profile")
    actions = profile.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    actions.add_parser("create").add_argument("name")
    actions.add_parser("open").add_argument("name")

    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "demo":
            store = ProfileStore()
            demo.build(store, arguments.seed)
            print(f"Built the demo profile at {store.path(demo.DEMO_NAME)}")
        elif arguments.command == "profile":
            _profile_command(arguments)
        else:
            start(arguments.host, arguments.port, not arguments.no_browser)
    except (LauncherError, ProfileError, ConfigError) as error:
        sys.exit(f"Household: {error}")


if __name__ == "__main__":
    main()
