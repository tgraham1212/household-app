"""A stand-in for the engine, for tests of what a page in the window can do.

The window program starts it exactly as it starts the real engine:

    python -I -m household.launcher --no-browser --port P      (key in HOUSEHOLD_START_KEY)

The tests copy this file into a throwaway app folder under that name
(tests/test_window_e2e.py). It serves one page, probe.html, which tries the
things a page must not be able to do and reports what happened. Each report is
written as one line of JSON to the file named by WINDOW_PROBE_REPORT.

It uses only Python's standard library and listens on this PC only.

WINDOW_PROBE_MODE chooses what it does:
    serve   (default) follow the start-up contract and serve the probe page
    silent  say one line and never answer, like an engine that hangs at start-up
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

THIS_PC = "127.0.0.1"
PAGE = Path(__file__).with_name("probe.html")
MODE = os.environ.get("WINDOW_PROBE_MODE", "serve")
REPORT = os.environ.get("WINDOW_PROBE_REPORT")
START_KEY = os.environ.get("HOUSEHOLD_START_KEY", "")
SILENT_WORDS = "The stand-in engine is staying silent, as the test asked."

_writing = threading.Lock()
_key_used = threading.Event()


def record(entry: dict) -> None:
    if not REPORT:
        return
    with _writing, open(REPORT, "a", encoding="utf-8") as report:
        report.write(json.dumps(entry) + "\n")


class Quiet(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def answer(self, code: int, body: str = "", kind: str = "text/plain", headers=()) -> None:
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def arrived(self, where: str) -> None:
        """A request reached somewhere the window must never ask: write down what it was."""
        record(
            {
                "step": "arrived",
                "where": where,
                "asked_as": self.headers.get("Host", ""),
                "kind": self.headers.get("Sec-Fetch-Dest", ""),
                "carried_the_session": "household_session" in self.headers.get("Cookie", ""),
            }
        )


class Engine(Quiet):
    """The stand-in's own address: the one the window is allowed to show."""

    elsewhere_port = 0

    def do_GET(self):
        address = urlsplit(self.path)
        if address.path == "/enter":
            offered = parse_qs(address.query).get("key", [""])[0]
            if not START_KEY or offered != START_KEY or _key_used.is_set():
                record({"step": "enter", "outcome": "refused"})
                return self.answer(401, "The stand-in engine refused the start-up key.")
            _key_used.set()
            record({"step": "enter", "outcome": "accepted", "key_length": len(offered)})
            cookie = "household_session=stand-in; HttpOnly; SameSite=Strict; Path=/"
            return self.answer(303, headers=[("Location", "/"), ("Set-Cookie", cookie)])
        if address.path == "/":
            page = PAGE.read_text(encoding="utf-8")
            page = page.replace("__ELSEWHERE_PORT__", str(self.elsewhere_port))
            return self.answer(200, page, "text/html")
        if address.path == "/favicon.ico":
            return self.answer(404)
        # Any other page of this address being loaded means the window was sent there.
        self.arrived(address.path)
        return self.answer(200, "<!doctype html><title>Arrived</title>arrived", "text/html")

    def do_POST(self):
        if urlsplit(self.path).path != "/report":
            return self.answer(404)
        length = int(self.headers.get("Content-Length", "0"))
        record(json.loads(self.rfile.read(length) or b"{}"))
        return self.answer(204)


class Elsewhere(Quiet):
    """A second address on this PC that the window must never show."""

    def do_GET(self):
        self.arrived("elsewhere" + urlsplit(self.path).path)
        return self.answer(200, "<!doctype html><title>Elsewhere</title>elsewhere", "text/html")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--no-browser", action="store_true")
    port = parser.parse_args().port

    if MODE == "silent":
        print(SILENT_WORDS, file=sys.stderr, flush=True)
        time.sleep(120)
        return

    elsewhere = ThreadingHTTPServer((THIS_PC, 0), Elsewhere)
    threading.Thread(target=elsewhere.serve_forever, daemon=True).start()
    Engine.elsewhere_port = elsewhere.server_address[1]
    record({"step": "started", "port": port, "elsewhere_port": Engine.elsewhere_port})
    ThreadingHTTPServer((THIS_PC, port), Engine).serve_forever()


if __name__ == "__main__":
    main()
