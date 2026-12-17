"""Helpers for the tests of the real window (tests/test_window_e2e.py). Windows only.

They start the built window program, find its window and the programs it
started, look at what is listening, and end it. Everything is asked of Windows
directly, so the tests need no extra package.

Two things to know:

- The window is found by its window class, "Tauri Window". The "main window"
  Windows reports for the program is a hidden helper of the one-copy add-on.
- The page the window has loaded is read through the browser part's own
  debugging port, which the tests switch on for their starts only (the setting
  WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS). See docs/desktop-window.md.
- Typing is done with real keystrokes, which Windows gives to whichever window
  is in front. `type_text` and `press` therefore refuse to type unless the
  app's window is the one in front.
"""

from __future__ import annotations

import base64
import contextlib
import ctypes
import ipaddress
import json
import os
import socket
import struct
import subprocess
import sys
import time
import urllib.request
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from tools.checks import ROOT

EXE = ROOT / "window" / "src-tauri" / "target" / "release" / "Household.exe"
PROGRAM = "Household.exe"
WINDOW_CLASS = "Tauri Window"
MESSAGE_CLASS = "#32770"  # a standard Windows message box
ENGINE_PROGRAMS = ("python.exe", "pythonw.exe")
THIS_PC = "127.0.0.1"
# Where the window's size and position are remembered. Its place cannot be
# redirected, so the tests keep the owner's copy safe (owner_window_place_kept).
STATE_FILE = Path(os.environ.get("APPDATA", "")) / "HouseholdApp" / ".window-state.json"
# How long the window and its first page may take to appear. Requirement 5.11 asks for
# 10 seconds, and that is what a run on a PC checks. GitHub's Windows runners (CI=true) are
# about 2.5 times slower and took just over 10 seconds in December 2026, so they allow 25.
OPEN_SECONDS = 25.0 if os.environ.get("CI") == "true" else 10.0
# Some CI runs showed no window even after 25 seconds. To tell a slow start from one that
# never finishes, a failed wait on CI goes on watching up to this many seconds, and says
# which it was. The test fails either way.
LATE_SECONDS = 120.0 if os.environ.get("CI") == "true" else 0.0

_WM_CLOSE = 0x0010
_WM_GETTEXT = 0x000D
_WM_GETTEXTLENGTH = 0x000E

if sys.platform == "win32":
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _iphlpapi = ctypes.WinDLL("iphlpapi")
    _ntdll = ctypes.WinDLL("ntdll")
    _ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    _user32.EnumWindows.argtypes = [_ENUM, wintypes.LPARAM]
    _user32.EnumChildWindows.argtypes = [wintypes.HWND, _ENUM, wintypes.LPARAM]
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.IsWindowVisible.argtypes = [wintypes.HWND]
    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _user32.GetDpiForWindow.argtypes = [wintypes.HWND]
    _user32.MoveWindow.argtypes = [wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.BOOL]
    _user32.PostMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    ]  # fmt: skip
    _user32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]  # fmt: skip
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.SendInput.argtypes = [wintypes.UINT, ctypes.c_void_p, ctypes.c_int]
    _user32.SendInput.restype = wintypes.UINT
    _kernel32.OpenProcess.restype = wintypes.HANDLE
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    # Report real pixels, not ones scaled for a high-resolution screen.
    _user32.SetProcessDPIAware()


# -- waiting -------------------------------------------------------------------


def wait_until(check, seconds: float, what: str):
    """Call `check` until it returns something true; fail with `what` after `seconds`."""
    end = time.monotonic() + seconds
    while True:
        found = check()
        if found:
            return found
        if time.monotonic() >= end:
            raise AssertionError(f"After {seconds:g} seconds: {what}")
        time.sleep(0.1)


def engine_answer(address: str) -> str:
    """How the engine answers a request of its own to `address`, and how fast. Only for the
    message of a failed test: it tells a slow engine from a browser part that is stuck."""
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    began = time.monotonic()
    try:
        with direct.open(address, timeout=10) as answer:
            status = answer.status
    except urllib.error.HTTPError as refused:
        status = refused.code
    except OSError as error:
        took = time.monotonic() - began
        return f"[asked directly, the engine gave no answer in {took:.1f} s: {error}]"
    took = time.monotonic() - began
    return f"[asked directly, the engine answered {status} in {took:.2f} s]"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind((THIS_PC, 0))
        return probe.getsockname()[1]


def accepts_connections(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.3)
        return probe.connect_ex((THIS_PC, port)) == 0


# -- programs ------------------------------------------------------------------


class _Name(ctypes.Structure):
    _fields_ = [
        ("length", wintypes.USHORT),
        ("room", wintypes.USHORT),
        ("text", ctypes.c_void_p),
    ]


class _ProgramRecord(ctypes.Structure):
    """The start of one entry in Windows' own list of running programs."""

    _fields_ = [
        ("next_entry", wintypes.ULONG),
        ("threads", wintypes.ULONG),
        ("working_set", ctypes.c_longlong),
        ("hard_faults", wintypes.ULONG),
        ("most_threads", wintypes.ULONG),
        ("cycle_time", ctypes.c_ulonglong),
        ("began", ctypes.c_longlong),
        ("user_time", ctypes.c_longlong),
        ("kernel_time", ctypes.c_longlong),
        ("name", _Name),
        ("priority", wintypes.LONG),
        ("pid", ctypes.c_void_p),
        ("parent", ctypes.c_void_p),
    ]


def _listing() -> dict[int, tuple[int, str, int]]:
    """Every running program: its id, mapped to its parent's id, its name and when it began.

    One question to Windows answers for all of them at once, system programs
    included. The time is Windows' own count; only earlier and later matter here.
    """
    size = wintypes.ULONG(1 << 20)
    while True:
        block = ctypes.create_string_buffer(size.value)
        status = _ntdll.NtQuerySystemInformation(5, block, size, ctypes.byref(size))
        if status == 0:
            break
        code = status & 0xFFFFFFFF
        if code != 0xC0000004:  # anything but "the block is too small"
            raise OSError(f"Windows would not list the running programs ({code:#x}).")
        size = wintypes.ULONG(size.value + (1 << 16))
    found = {}
    offset = 0
    while True:
        record = _ProgramRecord.from_buffer(block, offset)
        text, length = record.name.text, record.name.length // 2
        name = ctypes.wstring_at(text, length) if text else ""
        found[record.pid or 0] = (record.parent or 0, name, record.began)
        if not record.next_entry:
            return found
        offset += record.next_entry


def _began(pid: int) -> int | None:
    """When one program began, asked of the program itself. It still answers for a
    program that has ended while this one holds it open; None if it cannot be asked."""
    handle = _kernel32.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    times = [wintypes.FILETIME() for _ in range(4)]
    try:
        if not _kernel32.GetProcessTimes(wintypes.HANDLE(handle), *map(ctypes.byref, times)):
            return None
    finally:
        _kernel32.CloseHandle(handle)
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime


def programs() -> dict[int, tuple[int, str]]:
    """Every running program: its id, mapped to its parent's id and its name."""
    return {pid: (parent, name) for pid, (parent, name, _) in _listing().items()}


def started_by(pid: int) -> dict[int, str]:
    """The programs started by one program, and by those, and so on: id mapped to name.

    Windows hands the number of a finished program to a new one, and goes on
    showing the old number as the parent of whatever the finished program had
    started. So a program counts only if it began after the one it is listed
    under; otherwise it belongs to an earlier holder of that number.
    """
    table = _listing()
    found: dict[int, str] = {}
    queue = [(pid, table[pid][2] if pid in table else _began(pid))]
    while queue:
        parent, parent_began = queue.pop()
        for child, (its_parent, name, began) in table.items():
            if its_parent != parent or child in found or child == pid:
                continue
            if parent_began is not None and began < parent_began:
                continue
            found[child] = name
            queue.append((child, began))
    return found


def still_running(family: dict[int, str]) -> dict[int, str]:
    """Those of `family` (id mapped to name) that are running now."""
    table = programs()
    return {pid: name for pid, name in family.items() if table.get(pid, (0, ""))[1] == name}


def app_is_open() -> bool:
    return any(name == PROGRAM for _, name in programs().values())


# -- what is listening ---------------------------------------------------------


class _Tcp4(ctypes.Structure):
    _fields_ = [
        ("state", wintypes.DWORD),
        ("local_address", ctypes.c_ubyte * 4),
        ("local_port", wintypes.DWORD),
        ("remote_address", ctypes.c_ubyte * 4),
        ("remote_port", wintypes.DWORD),
        ("pid", wintypes.DWORD),
    ]


class _Tcp6(ctypes.Structure):
    _fields_ = [
        ("local_address", ctypes.c_ubyte * 16),
        ("local_scope", wintypes.DWORD),
        ("local_port", wintypes.DWORD),
        ("remote_address", ctypes.c_ubyte * 16),
        ("remote_scope", wintypes.DWORD),
        ("remote_port", wintypes.DWORD),
        ("state", wintypes.DWORD),
        ("pid", wintypes.DWORD),
    ]


class _Udp4(ctypes.Structure):
    _fields_ = [
        ("local_address", ctypes.c_ubyte * 4),
        ("local_port", wintypes.DWORD),
        ("pid", wintypes.DWORD),
    ]


class _Udp6(ctypes.Structure):
    _fields_ = [
        ("local_address", ctypes.c_ubyte * 16),
        ("local_scope", wintypes.DWORD),
        ("local_port", wintypes.DWORD),
        ("pid", wintypes.DWORD),
    ]


_LISTENING, _EVERY_CONNECTION, _UDP_BY_PROGRAM = 3, 5, 1


def _rows(read, kind: int, row_types):
    """Rows of one of Windows' network tables, as (address family, row) pairs."""
    for family, row_type in zip((socket.AF_INET, socket.AF_INET6), row_types, strict=True):
        size = wintypes.DWORD(0)
        read(None, ctypes.byref(size), False, family, kind, 0)
        table = ctypes.create_string_buffer(size.value + 8192)
        size = wintypes.DWORD(len(table))
        failed = read(table, ctypes.byref(size), False, family, kind, 0)
        assert not failed, f"Windows would not list its network table (code {failed})"
        count = struct.unpack_from("<L", table)[0]
        for row in (row_type * count).from_buffer(table, 4):
            yield family, row


def _port(raw: int) -> int:
    return socket.ntohs(raw & 0xFFFF)


def listeners(pids) -> list[tuple[str, int]]:
    """The (address, port) pairs that the given programs are listening on."""
    wanted, found = set(pids), []
    for family, row in _rows(_iphlpapi.GetExtendedTcpTable, _LISTENING, (_Tcp4, _Tcp6)):
        if row.pid in wanted:
            address = socket.inet_ntop(family, bytes(row.local_address))
            found.append((address, _port(row.local_port)))
    return sorted(found)


def is_outside(address: str) -> bool:
    """True for an address that is not this PC itself."""
    parsed = ipaddress.ip_address(address)
    inner = getattr(parsed, "ipv4_mapped", None) or parsed
    return not (inner.is_loopback or inner.is_unspecified)


def outside_connections(pids) -> set[tuple[int, str, int]]:
    """Connections the given programs have to other computers: (program id, address, port)."""
    wanted, found = set(pids), set()
    for family, row in _rows(_iphlpapi.GetExtendedTcpTable, _EVERY_CONNECTION, (_Tcp4, _Tcp6)):
        if row.pid in wanted:
            address = socket.inet_ntop(family, bytes(row.remote_address))
            if is_outside(address):
                found.add((row.pid, address, _port(row.remote_port)))
    return found


def message_sockets(pids) -> set[tuple[int, str, int]]:
    """Sockets the given programs hold for single messages (UDP): (program id, address, port).

    Windows does not record where such messages go, so these are listed as
    they are: the address and port on this PC that the program opened.
    """
    wanted, found = set(pids), set()
    for family, row in _rows(_iphlpapi.GetExtendedUdpTable, _UDP_BY_PROGRAM, (_Udp4, _Udp6)):
        if row.pid in wanted:
            address = socket.inet_ntop(family, bytes(row.local_address))
            found.add((row.pid, address, _port(row.local_port)))
    return found


def watch(running: Running, seconds: float) -> dict:
    """Watch one start of the window program for connections to other computers.

    Looks about 20 times a second at every program the window program has
    started. A connection that opens and closes between two looks is missed;
    the encrypted connections a browser makes last far longer than that.
    """
    began = time.monotonic()
    names: dict[int, str] = {running.pid: PROGRAM}
    connections: dict[tuple[int, str, int], float] = {}
    sockets: set[tuple[int, str, int]] = set()
    while time.monotonic() - began < seconds and running.process.poll() is None:
        names.update(running.started())
        for found in outside_connections(names):
            connections.setdefault(found, round(time.monotonic() - began, 1))
        sockets |= message_sockets(names)
        time.sleep(0.05)
    return {"programs": names, "connections": connections, "message_sockets": sockets}


# -- windows -------------------------------------------------------------------


def _pid_of(window: int) -> int:
    pid = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    return pid.value


def class_of(window: int) -> str:
    name = ctypes.create_unicode_buffer(256)
    _user32.GetClassNameW(window, name, 256)
    return name.value


def visible_windows(pids) -> list[int]:
    """The visible top-level windows that belong to the given programs."""
    wanted, found = set(pids), []

    @_ENUM
    def each(window, _):
        if _pid_of(window) in wanted and _user32.IsWindowVisible(window):
            found.append(window)
        return True

    _user32.EnumWindows(each, 0)
    return found


def hidden_windows(pid: int) -> list[int]:
    """The top-level windows of one program that are not shown."""
    found = []

    @_ENUM
    def each(window, _):
        if _pid_of(window) == pid and not _user32.IsWindowVisible(window):
            found.append(window)
        return True

    _user32.EnumWindows(each, 0)
    return found


def windows_of(pid: int, class_name: str) -> list[int]:
    return [window for window in visible_windows([pid]) if class_of(window) == class_name]


def text_of(window: int) -> str:
    """A window's own text (its title, or the words on a label)."""
    answer = ctypes.c_size_t()
    _user32.SendMessageTimeoutW(window, _WM_GETTEXTLENGTH, 0, None, 0x2, 2000, ctypes.byref(answer))
    words = ctypes.create_unicode_buffer(answer.value + 1)
    _user32.SendMessageTimeoutW(
        window, _WM_GETTEXT, len(words), ctypes.addressof(words), 0x2, 2000, ctypes.byref(answer)
    )
    return words.value


def message_text(message_box: int) -> str:
    """Everything a message box says."""
    parts = []

    @_ENUM
    def each(child, _):
        parts.append(text_of(child))
        return True

    _user32.EnumChildWindows(message_box, each, 0)
    return "\n".join(part for part in parts if part)


def box(window: int) -> tuple[int, int, int, int]:
    """Where a window is and how big: x, y, width, height, in screen pixels."""
    rect = wintypes.RECT()
    _user32.GetWindowRect(window, ctypes.byref(rect))
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def content_size(window: int) -> tuple[int, int]:
    """The size of a window's content area, in the pixels the app is designed in.

    On a screen set to 150%, Windows draws each design pixel as 1.5 screen pixels.
    """
    rect = wintypes.RECT()
    _user32.GetClientRect(window, ctypes.byref(rect))
    scale = _user32.GetDpiForWindow(window) / 96
    return round(rect.right / scale), round(rect.bottom / scale)


class _SizeLimits(ctypes.Structure):
    _fields_ = [
        ("reserved", wintypes.POINT),
        ("maximized_size", wintypes.POINT),
        ("maximized_position", wintypes.POINT),
        ("smallest", wintypes.POINT),
        ("largest", wintypes.POINT),
    ]


def smallest_content_size(window: int) -> tuple[int, int]:
    """How small the content area gets when the window's edge is dragged inward as far as it goes.

    Windows asks a window for its limits at the start of every drag (the message
    WM_GETMINMAXINFO) and stops the drag there. This asks the same question.
    Resizing from a program is not held to the limit, so it cannot show it.
    """
    limits, answer = _SizeLimits(), ctypes.c_size_t()
    _user32.SendMessageTimeoutW(
        window, 0x0024, 0, ctypes.addressof(limits), 0x2, 2000, ctypes.byref(answer)
    )
    _, _, width, height = box(window)
    inside = wintypes.RECT()
    _user32.GetClientRect(window, ctypes.byref(inside))
    scale = _user32.GetDpiForWindow(window) / 96
    return (
        round((limits.smallest.x - (width - inside.right)) / scale),
        round((limits.smallest.y - (height - inside.bottom)) / scale),
    )


def is_on_a_screen(window: int) -> bool:
    """True when the whole window lies within the screens attached to this PC."""
    left, top, width, height = (_user32.GetSystemMetrics(index) for index in (76, 77, 78, 79))
    x, y, wide, high = box(window)
    return left <= x and top <= y and x + wide <= left + width and y + high <= top + height


def move(window: int, x: int, y: int, width: int, height: int) -> None:
    _user32.MoveWindow(window, x, y, width, height, True)


def ask_to_close(window: int) -> None:
    """What clicking a window's X does, and what OK does on a message box."""
    _user32.PostMessageW(window, _WM_CLOSE, 0, 0)


def in_front() -> int:
    return _user32.GetForegroundWindow()


def bring_to_front(window: int) -> None:
    _user32.SetForegroundWindow(wintypes.HWND(window))


# -- typing with the keyboard ----------------------------------------------------

KEYS = {"enter": 0x0D, "tab": 0x09}
_KEY_UP = 0x0002
_KEY_IS_A_CHARACTER = 0x0004


class _KeyStroke(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class _MouseMove(ctypes.Structure):
    # Never sent. It is here because Windows sizes every input record by its largest kind.
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class _InputKinds(ctypes.Union):
    _fields_ = [("key", _KeyStroke), ("mouse", _MouseMove)]


class _Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("kinds", _InputKinds)]


def _send_keys(window: int, strokes: list[tuple[int, int, int]]) -> None:
    if in_front() != window:
        bring_to_front(window)
        wait_until(
            lambda: in_front() == window,
            3,
            "the app's window is not in front, so nothing was typed "
            "(the keys would have gone to another window).",
        )
    records = (_Input * len(strokes))()
    for record, (key, character, flags) in zip(records, strokes, strict=True):
        record.type = 1  # a keyboard record
        record.kinds.key = _KeyStroke(key, character, flags, 0, 0)
    sent = _user32.SendInput(len(strokes), records, ctypes.sizeof(_Input))
    assert sent == len(strokes), f"Windows took {sent} of {len(strokes)} keystrokes"


def type_text(window: int, text: str) -> None:
    """Type `text` on the keyboard, one key down and up for each character."""
    for character in text:
        code = ord(character)
        _send_keys(
            window,
            [(0, code, _KEY_IS_A_CHARACTER), (0, code, _KEY_IS_A_CHARACTER | _KEY_UP)],
        )
        time.sleep(0.01)


def press(window: int, key: str) -> None:
    """Press and let go of a named key: "enter" or "tab"."""
    _send_keys(window, [(KEYS[key], 0, 0), (KEYS[key], 0, _KEY_UP)])
    time.sleep(0.05)


# -- the page inside the window --------------------------------------------------


class Page:
    """The page the window shows, asked through the browser part's debugging port.

    It is used to find a field, put the cursor in it, press a button and read what
    the screen says. It types nothing: typing is done with the keyboard.
    """

    def __init__(self, address: str) -> None:
        # address: ws://127.0.0.1:<port>/devtools/page/<id>
        place, _, path = address.removeprefix("ws://").partition("/")
        host, _, port = place.partition(":")
        self._socket = socket.create_connection((host, int(port)), timeout=10)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        self._socket.sendall(
            (
                f"GET /{path} HTTP/1.1\r\nHost: {place}\r\nUpgrade: websocket\r\n"
                f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                "Sec-WebSocket-Version: 13\r\n\r\n"
            ).encode("ascii")
        )
        answer = b""
        while b"\r\n\r\n" not in answer:
            answer += self._socket.recv(1)
        assert b" 101 " in answer.split(b"\r\n", 1)[0], f"the debugging port said {answer!r}"
        self._asked = 0

    def close(self) -> None:
        self._socket.close()

    def _exactly(self, count: int) -> bytes:
        data = b""
        while len(data) < count:
            more = self._socket.recv(count - len(data))
            if not more:
                raise ConnectionError("the browser part closed the debugging connection")
            data += more
        return data

    def _send(self, text: str) -> None:
        data, mask = text.encode("utf-8"), os.urandom(4)
        if len(data) < 126:
            head = bytes([0x81, 0x80 | len(data)])
        elif len(data) < 65536:
            head = bytes([0x81, 0x80 | 126]) + struct.pack(">H", len(data))
        else:
            head = bytes([0x81, 0x80 | 127]) + struct.pack(">Q", len(data))
        self._socket.sendall(
            head + mask + bytes(byte ^ mask[at % 4] for at, byte in enumerate(data))
        )

    def _receive(self) -> str:
        parts = []
        while True:
            first, second = self._exactly(2)
            length = second & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._exactly(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._exactly(8))[0]
            data = self._exactly(length)
            kind = first & 0x0F
            if kind == 0x8:
                raise ConnectionError("the browser part closed the debugging connection")
            if kind in (0x0, 0x1):
                parts.append(data)
                if first & 0x80:
                    return b"".join(parts).decode("utf-8")

    def evaluate(self, script: str):
        """Run a line of JavaScript in the page and return its value."""
        self._asked += 1
        self._send(
            json.dumps(
                {
                    "id": self._asked,
                    "method": "Runtime.evaluate",
                    "params": {"expression": script, "returnByValue": True},
                }
            )
        )
        while True:
            answer = json.loads(self._receive())
            if answer.get("id") == self._asked:
                result = answer["result"]
                assert "exceptionDetails" not in result, f"the page refused {script!r}: {result}"
                return result["result"].get("value")

    _FIELD = (
        "[...document.querySelectorAll('label')]"
        ".find((label) => label.textContent.trim() === %s)?.control"
    )
    _BUTTON = (
        "[...document.querySelectorAll('button')]"
        ".find((button) => (button.getAttribute('aria-label') ?? button.textContent.trim()) === %s)"
    )

    def says(self, words: str) -> bool:
        return bool(self.evaluate(f"document.body.innerText.includes({json.dumps(words)})"))

    def wait_for(self, words: str, seconds: float = 15) -> None:
        wait_until(lambda: self.says(words), seconds, f"the screen does not say {words!r}.")

    def has_button(self, name: str) -> bool:
        return bool(self.evaluate(f"Boolean({self._BUTTON % json.dumps(name)})"))

    def wait_for_button(self, name: str, seconds: float = 15) -> None:
        wait_until(lambda: self.has_button(name), seconds, f"the screen has no {name!r} button.")

    def choose(self, name: str) -> None:
        """Press a button or link by its name: its words, or what an icon button reads out."""
        self.wait_for_button(name)
        self.evaluate(f"{self._BUTTON % json.dumps(name)}.click()")

    def put_cursor_in(self, label: str) -> None:
        wait_until(
            lambda: self.evaluate(f"Boolean({self._FIELD % json.dumps(label)})"),
            15,
            f"the screen has no {label!r} field.",
        )
        self.evaluate(f"{self._FIELD % json.dumps(label)}.focus()")

    def value_of(self, label: str) -> str:
        return self.evaluate(f"{self._FIELD % json.dumps(label)}.value")


def type_into(page: Page, window: int, label: str, text: str) -> None:
    """Put the cursor in a field and type on the keyboard; check the field took every key."""
    page.put_cursor_in(label)
    type_text(window, text)
    wait_until(
        lambda: page.value_of(label) == text,
        5,
        f"the {label!r} field did not take what was typed on the keyboard.",
    )


def copies_kept(folder: Path, values: dict[str, str]) -> dict[str, list[str]]:
    """Which files under `folder` hold which of `values`, named by the keys of `values`.

    Each value is looked for as plain text in the two ways Windows programs write
    text (UTF-8 and UTF-16). A file that cannot be read is reported too, since
    it was not searched.
    """
    found: dict[str, list[str]] = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        try:
            data = path.read_bytes()
        except OSError as error:
            found.setdefault("could not be read", []).append(f"{path.name}: {error}")
            continue
        for what, value in values.items():
            if value.encode("utf-8") in data or value.encode("utf-16-le") in data:
                found.setdefault(what, []).append(str(path.relative_to(folder)))
    return found


def minimize(window: int) -> None:
    """Send a window down to the taskbar."""
    _user32.ShowWindow(wintypes.HWND(window), 6)


def is_minimized(window: int) -> bool:
    return bool(_user32.IsIconic(wintypes.HWND(window)))


def end_program(pid: int) -> None:
    """End one program abruptly, by its id."""
    handle = _kernel32.OpenProcess(0x0001, False, pid)
    if handle:
        _kernel32.TerminateProcess(wintypes.HANDLE(handle), 1)
        _kernel32.CloseHandle(handle)


# -- the window program --------------------------------------------------------


@dataclass
class Running:
    """One start of the window program."""

    process: subprocess.Popen
    debug_port: int

    @property
    def pid(self) -> int:
        return self.process.pid

    def windows(self) -> list[int]:
        return windows_of(self.pid, WINDOW_CLASS)

    def window(self, seconds: float = OPEN_SECONDS) -> int:
        """The one app window, once it is open."""
        began = time.monotonic()
        try:
            found = wait_until(self.windows, seconds, "the window program has opened no window.")
        except AssertionError as error:
            raise AssertionError(f"{error} {self.state()} {self.late(began)}") from None
        assert len(found) == 1, f"expected 1 app window, found {len(found)}"
        return found[0]

    def state(self) -> str:
        """What the program is doing, for a test that fails while waiting on it."""
        code = self.process.poll()
        if code is not None:
            return f"It has ended, with exit code {code}."
        shown = [class_of(window) for window in visible_windows([self.pid])]
        hidden = [class_of(window) for window in hidden_windows(self.pid)]
        boxes = [message_text(box) for box in self.messages()]
        names = list(self.started().values())
        programs = [f"{name} x{names.count(name)}" for name in sorted(set(names))]
        return (
            f"It is still running. Shown windows: {shown or 'none'}. Hidden windows: "
            f"{hidden or 'none'}. Message boxes: {boxes or 'none'}. Programs it started: "
            f"{programs or 'none'}."
        )

    def late(self, began: float) -> str:
        """After a failed wait on CI: whether the window came later, and when (LATE_SECONDS)."""
        if not LATE_SECONDS:
            return ""
        while time.monotonic() - began < LATE_SECONDS:
            if self.windows():
                took = time.monotonic() - began
                return f"Watched on: it showed its window {took:.0f} seconds after it was asked."
            if self.process.poll() is not None:
                return f"Watched on: it ended, with exit code {self.process.poll()}."
            time.sleep(0.5)
        return (
            f"Watched on: still no window after {LATE_SECONDS:.0f} seconds. {self.state()}"
        )

    def messages(self) -> list[int]:
        return windows_of(self.pid, MESSAGE_CLASS)

    def started(self) -> dict[int, str]:
        return started_by(self.pid)

    def engine(self) -> dict[int, str]:
        return {pid: name for pid, name in self.started().items() if name in ENGINE_PROGRAMS}

    def engine_port(self, seconds: float = 10) -> int:
        """The port the engine started by this program is listening on."""

        def listening():
            return listeners(self.engine())

        found = wait_until(listening, seconds, "the engine is listening on nothing.")
        assert len(found) == 1, f"the engine listens in more than one place: {found}"
        return found[0][1]

    def pages(self) -> list[dict]:
        """The pages the browser part has open: each has a `url` and a `title`."""
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with direct.open(f"http://{THIS_PC}:{self.debug_port}/json/list", timeout=2) as answer:
                listed = json.load(answer)
        except OSError:
            return []
        return [entry for entry in listed if entry.get("type") == "page"]

    def page(self) -> Page:
        """The one page the window shows, to look at and to press its buttons."""
        pages = wait_until(self.pages, OPEN_SECONDS, "the window shows no page.")
        assert len(pages) == 1, f"expected 1 page, found {len(pages)}"
        return Page(pages[0]["webSocketDebuggerUrl"])

    def shows(self, address: str, seconds: float = OPEN_SECONDS) -> list[dict]:
        """Wait until the window has loaded `address`, and nothing else, and the page has set
        its own title; return its pages.

        Until a page sets its title, the browser part reports the address as its title. A
        fast start on CI once checked the title in that moment.
        """

        def loaded():
            pages = self.pages()
            if [page["url"] for page in pages] != [address]:
                return None
            titled = all(page["title"] and page["title"] not in address for page in pages)
            return pages if titled else None

        try:
            return wait_until(loaded, seconds, f"the window has not loaded {address}")
        except AssertionError as failed:
            raise AssertionError(
                f"{failed} {engine_answer(address)} {self.debugging_port_report()}"
            ) from None

    def debugging_port_report(self) -> str:
        """Why `pages` may be empty: what the debugging port answers, and how the browser
        part was started. Only for the message of a failed test."""
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        found = []
        for what in ("json/list", "json/version"):
            try:
                with direct.open(f"http://{THIS_PC}:{self.debug_port}/{what}", timeout=2) as answer:
                    found.append(f"/{what} answered {answer.read(500)!r}")
            except OSError as error:
                found.append(f"/{what} gave {error!r}")
        asked = (
            "Get-CimInstance Win32_Process -Filter "
            f"\"Name='msedgewebview2.exe' AND ParentProcessId={self.pid}\" | "
            "ForEach-Object { $_.CommandLine }"
        )
        lines = subprocess.run(  # noqa: S603 - a fixed program and a fixed question
            ["powershell", "-NoProfile", "-Command", asked],  # noqa: S607
            capture_output=True,
            text=True,
            check=False,
        ).stdout.splitlines()
        for line in lines:
            program = line.split('"')[1] if line.count('"') >= 2 else line[:120]
            switches = [word for word in line.split() if word.startswith("--remote-debugging")]
            found.append(f"browser part {program} started with {switches or 'no debugging switch'}")
            folder = line.split('--user-data-dir="', 1)[-1].split('"', 1)[0]
            port_file = Path(folder) / "DevToolsActivePort"
            note = port_file.read_text(errors="replace").split() if port_file.is_file() else "none"
            found.append(f"its DevToolsActivePort file: {note}")
        if not lines:
            found.append("no browser part was found under the window program")
        return "[debugging port " + str(self.debug_port) + ": " + "; ".join(found) + "]"

    def has_ended(self, seconds: float = 0) -> bool:
        try:
            self.process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            return False
        return True

    def end_by_force(self) -> None:
        """End the program abruptly, as a crash or Task Manager would."""
        self.process.kill()

    def end(self) -> None:
        """Make sure this start is over. Windows ends everything it started with it."""
        family = self.started()
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait(timeout=10)
        # Give Windows a moment to end what the program started, so that the
        # files they held open can be removed.
        end = time.monotonic() + 5
        while still_running(family) and time.monotonic() < end:
            time.sleep(0.05)


# WebView2 ignores switches given through the environment when the program that starts
# it has administrator rights, as every program has on GitHub's machines. There the
# debugging port is fixed for the whole machine by a Windows setting made in the CI
# workflow, and this setting tells the tests which port that is.
FIXED_DEBUGGING_PORT = "HOUSEHOLD_FIXED_DEBUGGING_PORT"


def start(exe: Path, data_dir: Path, **settings: str) -> Running:
    """Start the window program with its data, and the browser part's files, in `data_dir`."""
    environment = {k: v for k, v in os.environ.items() if k != "HOUSEHOLD_START_KEY"}
    fixed = os.environ.get(FIXED_DEBUGGING_PORT)
    debug_port = int(fixed) if fixed else free_port()
    environment["HOUSEHOLD_DATA_DIR"] = str(data_dir)
    environment["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = f"--remote-debugging-port={debug_port}"
    environment.update(settings)
    process = subprocess.Popen([str(exe)], env=environment, cwd=exe.parent)
    return Running(process, debug_port)


@contextlib.contextmanager
def owner_window_place_kept():
    """Put the owner's remembered window size and position back when the tests are done."""
    kept = STATE_FILE.read_bytes() if STATE_FILE.is_file() else None
    folder_was_there = STATE_FILE.parent.is_dir()
    try:
        yield
    finally:
        if kept is not None:
            STATE_FILE.write_bytes(kept)
        else:
            STATE_FILE.unlink(missing_ok=True)
            if not folder_was_there and STATE_FILE.parent.is_dir():
                with contextlib.suppress(OSError):
                    STATE_FILE.parent.rmdir()


# -- the stand-in engine -------------------------------------------------------

PROBE = Path(__file__).with_name("window_probe")


def make_stand_in_app(folder: Path) -> Path:
    """Build a throwaway app folder whose "engine" is the stand-in; return its window program.

    The window program finds its app folder by walking up from where it sits
    to the first folder holding `pyproject.toml` and `openspec/`. A copy of
    the program placed inside this folder therefore starts the stand-in
    (tests/window_probe/standin.py) in place of the engine, with no test-only
    switch in the program itself.
    """
    (folder / "pyproject.toml").write_text("# Marks a stand-in app folder for the window tests.\n")
    (folder / "openspec").mkdir()
    (folder / "ui" / "dist").mkdir(parents=True)
    (folder / "ui" / "dist" / "index.html").write_text("<!doctype html><title>Stand-in</title>")
    environment = folder / ".venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(environment)], check=True)
    package = environment / "Lib" / "site-packages" / "household"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "launcher.py").write_bytes((PROBE / "standin.py").read_bytes())
    (package / "probe.html").write_bytes((PROBE / "probe.html").read_bytes())
    (folder / "window").mkdir()
    program = folder / "window" / PROGRAM
    program.write_bytes(EXE.read_bytes())
    return program


def read_report(path: Path) -> list[dict]:
    """What the stand-in engine and its probe page have reported so far."""
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]
