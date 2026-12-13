"""Hearing from Windows that the PC was locked or is going to sleep (requirement 8.12).

The engine closes the open profile on either notice. It listens itself, so
nothing has to be trusted to pass the message on, and the developer's browser
route is covered as well as the window.

How: a background thread makes a window that is never shown, registers it for
Windows' session notices, and runs a message loop. "This session was locked"
arrives as one message; "the PC is about to sleep" arrives as another, and
also through a callback that needs no window. A trial on the owner's PC showed
the lock notice reaching an engine started the way the window program starts
it (no console, inside a job, two programs deep) within a second.

Unlocking, waking and a remote-desktop disconnect are heard and ignored: the
profile stays closed until its password is typed, and a disconnect is
deliberately not a trigger. There is no idle timer.
"""

from __future__ import annotations

import ctypes
import sys
import threading
from collections.abc import Callable
from ctypes import wintypes

LOCKED = "locked"
ASLEEP = "asleep"

WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
WM_POWERBROADCAST = 0x0218
WM_WTSSESSION_CHANGE = 0x02B1
SESSION_LOCKED = 7  # WTS_SESSION_LOCK
ABOUT_TO_SLEEP = 4  # PBT_APMSUSPEND
_THIS_SESSION = 0
_BY_CALLBACK = 2
_WINDOW_CLASS = "HouseholdPcLock"


def notice_for(message: int, detail: int) -> str | None:
    """Which notice a window message is, or None for every message that is not one."""
    if message == WM_WTSSESSION_CHANGE and detail == SESSION_LOCKED:
        return LOCKED
    if message == WM_POWERBROADCAST and detail == ABOUT_TO_SLEEP:
        return ASLEEP
    return None


if sys.platform == "win32":
    _RESULT = ctypes.c_ssize_t
    _WINDOW_PROCEDURE = ctypes.WINFUNCTYPE(
        _RESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    )
    _POWER_CALLBACK = ctypes.WINFUNCTYPE(
        wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p
    )

    class _WindowClass(ctypes.Structure):
        _fields_ = [
            ("style", wintypes.UINT),
            ("lpfnWndProc", _WINDOW_PROCEDURE),
            ("cbClsExtra", ctypes.c_int),
            ("cbWndExtra", ctypes.c_int),
            ("hInstance", wintypes.HINSTANCE),
            ("hIcon", wintypes.HANDLE),
            ("hCursor", wintypes.HANDLE),
            ("hbrBackground", wintypes.HANDLE),
            ("lpszMenuName", wintypes.LPCWSTR),
            ("lpszClassName", wintypes.LPCWSTR),
        ]

    class _Subscription(ctypes.Structure):
        _fields_ = [("Callback", _POWER_CALLBACK), ("Context", ctypes.c_void_p)]

    def _libraries():
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        wtsapi32 = ctypes.WinDLL("wtsapi32", use_last_error=True)
        powrprof = ctypes.WinDLL("powrprof", use_last_error=True)
        message = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.DefWindowProcW.argtypes = message
        user32.DefWindowProcW.restype = _RESULT
        user32.PostMessageW.argtypes = message
        user32.DestroyWindow.argtypes = [wintypes.HWND]
        user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
        user32.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.HWND, wintypes.HANDLE, wintypes.HINSTANCE, wintypes.LPVOID,
        ]  # fmt: skip
        user32.CreateWindowExW.restype = wintypes.HWND
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wintypes.HINSTANCE
        wtsapi32.WTSRegisterSessionNotification.argtypes = [wintypes.HWND, wintypes.DWORD]
        wtsapi32.WTSUnRegisterSessionNotification.argtypes = [wintypes.HWND]
        powrprof.PowerUnregisterSuspendResumeNotification.argtypes = [ctypes.c_void_p]
        return user32, kernel32, wtsapi32, powrprof


class Listener:
    """Calls `on_notice(LOCKED)` or `on_notice(ASLEEP)` when Windows says so."""

    def __init__(self, on_notice: Callable[[str], None]) -> None:
        self._on_notice = on_notice
        self._ready = threading.Event()
        self._thread: threading.Thread | None = None
        self.window: int | None = None
        # Kept for as long as Windows may call them.
        self._procedure = None
        self._power_callback = None

    def start(self, seconds: float = 5) -> bool:
        """Begin listening. True once Windows has registered the hidden window."""
        if sys.platform != "win32" or self._thread is not None:
            return self.window is not None
        self._thread = threading.Thread(target=self._listen, name="pc-lock", daemon=True)
        self._thread.start()
        self._ready.wait(seconds)
        return self.window is not None

    def stop(self) -> None:
        """Stop listening and remove the hidden window."""
        thread, window = self._thread, self.window
        if thread is None:
            return
        if window is not None:
            _libraries()[0].PostMessageW(window, WM_CLOSE, 0, 0)
        thread.join(timeout=5)
        self._thread = None

    def _tell(self, notice: str | None) -> None:
        if notice is not None:
            try:
                self._on_notice(notice)
            except Exception:  # noqa: BLE001, S110 - a notice must never end the listener
                pass

    def _listen(self) -> None:
        user32, kernel32, wtsapi32, powrprof = _libraries()

        @_WINDOW_PROCEDURE
        def procedure(window, message, detail, more):
            self._tell(notice_for(message, detail))
            if message == WM_CLOSE:
                user32.DestroyWindow(window)
                return 0
            if message == WM_DESTROY:
                wtsapi32.WTSUnRegisterSessionNotification(window)
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(window, message, detail, more)

        @_POWER_CALLBACK
        def power_callback(context, kind, setting):
            self._tell(notice_for(WM_POWERBROADCAST, kind))
            return 0

        self._procedure, self._power_callback = procedure, power_callback
        program = kernel32.GetModuleHandleW(None)
        # A name of its own, so that two listeners never share one procedure.
        name = f"{_WINDOW_CLASS}-{id(self):x}"
        kind = _WindowClass()
        kind.lpfnWndProc = procedure
        kind.hInstance = program
        kind.lpszClassName = name
        user32.RegisterClassW(ctypes.byref(kind))
        window = user32.CreateWindowExW(
            0, name, "Household", 0, 0, 0, 0, 0, None, None, program, None
        )
        subscription = _Subscription(power_callback, None)
        power = ctypes.c_void_p()
        powrprof.PowerRegisterSuspendResumeNotification(
            _BY_CALLBACK, ctypes.byref(subscription), ctypes.byref(power)
        )
        if window and wtsapi32.WTSRegisterSessionNotification(window, _THIS_SESSION):
            self.window = window
        self._ready.set()
        if window:
            message = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                user32.DispatchMessageW(ctypes.byref(message))
        if power:
            powrprof.PowerUnregisterSuspendResumeNotification(power)
        user32.UnregisterClassW(name, program)
        self.window = None


def lock_with_the_pc(sign_in) -> Listener:
    """Start a listener that closes the engine's open profile on either notice."""
    listener = Listener(lambda notice: sign_in.lock())
    listener.start()
    return listener
