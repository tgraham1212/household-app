"""Watch the window program for connections to other computers (requirement 2.10).

    uv run python -m tools.window_watch                      5 starts, 60 seconds each
    uv run python -m tools.window_watch --starts 1 --seconds 30

It starts the built window program on the synthetic demo profile, in a
throwaway data folder, and lists every connection that the window program, or
anything it starts, opens to an address other than this PC. It ends with a
non-zero code when it saw one. Close the app first: a second copy would hand
over to the open one. See docs/desktop-window.md.

Every start uses the same throwaway folder, so the first start is a first-ever
start and the rest are everyday starts, where the browser part finds the files
it left the time before.

Options for looking into what it finds:
    --fresh-folder              a new throwaway folder for every start
    --browser-arguments="..."   extra switches for the browser part (WebView2); mind the =
    --net-log FILE              have the browser part write its own network log to FILE
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from tests import window_tools as tools


def browser_programs() -> dict[int, str]:
    """What each WebView2 program is for, read from how it was started."""
    listed = subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            "Get-CimInstance Win32_Process -Filter \"Name='msedgewebview2.exe'\" | "
            "Select-Object ProcessId, CommandLine | ConvertTo-Json -Compress",
        ],  # fmt: skip
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    if not listed:
        return {}
    rows = json.loads(listed)
    roles = {}
    for row in rows if isinstance(rows, list) else [rows]:
        words = (row.get("CommandLine") or "").split()
        kind = next((w.split("=", 1)[1] for w in words if w.startswith("--type=")), "browser")
        part = next((w.split("=", 1)[1] for w in words if w.startswith("--utility-sub-type=")), "")
        roles[row["ProcessId"]] = f"{kind} {part}".strip()
    return roles


def throwaway_folder() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory(prefix="household-watch-", ignore_cleanup_errors=True)


def watch_one_start(seconds: float, settings: dict[str, str], data: Path) -> dict:
    """Start the window program with its files in `data`, watch it, and end it."""
    running = tools.start(tools.EXE, data, **settings)
    roles: dict[int, str] = {}
    reader = threading.Timer(4, lambda: roles.update(browser_programs()))
    reader.start()
    try:
        seen = tools.watch(running, seconds)
    finally:
        reader.cancel()
        running.end()
    seen["roles"] = roles
    return seen


def watch_starts(starts: int, seconds: float, settings: dict[str, str], fresh: bool = False):
    """Watch several starts one after another; gives what each one showed."""
    with throwaway_folder() as shared:
        for _ in range(starts):
            if fresh:
                with throwaway_folder() as data:
                    yield watch_one_start(seconds, settings, Path(data))
            else:
                yield watch_one_start(seconds, settings, Path(shared))


def report(seen: dict) -> list[str]:
    def who(pid: int) -> str:
        role = seen["roles"].get(pid)
        return f"{seen['programs'].get(pid, '?')} ({role + ', ' if role else ''}id {pid})"

    lines = [f"  outside connections: {len(seen['connections'])}"]
    for (pid, address, port), when in sorted(seen["connections"].items(), key=lambda x: x[1]):
        lines.append(f"    {who(pid)} -> {address} port {port}, {when} s after the start")
    if seen["message_sockets"]:
        lines.append("  sockets for single messages (UDP; Windows does not record where they go):")
        for pid, address, port in sorted(seen["message_sockets"]):
            lines.append(f"    {who(pid)} on {address} port {port}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--starts", type=int, default=5)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--browser-arguments", default="")
    parser.add_argument("--net-log", type=Path)
    parser.add_argument("--fresh-folder", action="store_true")
    options = parser.parse_args()

    if not tools.EXE.is_file():
        print("The window program is not built. Build it with: npm --prefix window run build")
        return 2
    if tools.app_is_open():
        print("The Household app is open. Close it, then run the watch again.")
        return 2

    extra = options.browser_arguments
    if options.net_log:
        extra += f' --log-net-log="{options.net_log.resolve()}"'
    # The tests' own debugging port is not opened here: the watch starts the
    # browser part the way an ordinary start does, plus `extra`.
    settings = {"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": extra.strip()}
    total = 0
    with tools.owner_window_place_kept():
        print(f"{options.starts} starts, each watched for {options.seconds:g} s", flush=True)
        watched = watch_starts(options.starts, options.seconds, settings, options.fresh_folder)
        for number, seen in enumerate(watched, start=1):
            print(f"Start {number} of {options.starts}")
            print("\n".join(report(seen)), flush=True)
            total += len(seen["connections"])
    print(f"Outside connections over {options.starts} starts: {total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
