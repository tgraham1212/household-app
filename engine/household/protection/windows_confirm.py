"""Asking Windows to confirm that the person at the PC is the owner (requirement 8.11).

Before a password is reset through the Windows account, Windows shows its own
"Making sure it's you" prompt (Windows Hello) and takes the PIN, fingerprint
or face the owner signs in to Windows with. The engine never sees what is
given: it is told only how the prompt ended. Anything but "verified" counts
as no: a wrong answer, Cancel, no answer in two minutes, Hello not being set
up, or Windows refusing to show the prompt.

This uses the part of Windows that apps use for the same prompt (the
UserConsentVerifier), reached through Python's own bridge to Windows, so no
extra package is needed. A trial on the owner's PC (task 8.1) is recorded in
the change's design, Decision 9.
"""

from __future__ import annotations

import ctypes
import sys
import time
import uuid
from ctypes import wintypes

WAIT_SECONDS = 120
VERIFIED = 0
_CLASS = "Windows.Security.Credentials.UI.UserConsentVerifier"
_RESULT = ctypes.c_long
_STARTED, _COMPLETED = 0, 1
# Positions of the functions used, in the order Windows defines them.
_QUERY, _RELEASE, _REQUEST, _STATUS, _GET_RESULT, _CANCEL = 0, 2, 6, 7, 8, 9


class _Guid(ctypes.Structure):
    _fields_ = [
        ("a", wintypes.DWORD),
        ("b", wintypes.WORD),
        ("c", wintypes.WORD),
        ("d", ctypes.c_ubyte * 8),
    ]


def _guid(value: uuid.UUID) -> _Guid:
    return _Guid.from_buffer_copy(value.bytes_le)


def operation_id(result: str) -> uuid.UUID:
    """The id Windows gives "an operation that ends in this kind of result"."""
    rule = uuid.UUID("11f47ad5-7b73-42c0-abae-878b1e16adee")
    return uuid.uuid5(rule, "pinterface({9fc2b0bb-e446-44e2-aa61-9cab8f636af2};" + result + ")")


_FOR_A_WINDOW = uuid.UUID("39e050c3-4e74-441a-8dc0-b81104df949c")
_PROGRESS = uuid.UUID("00000036-0000-0000-c000-000000000046")
_VERIFICATION = operation_id(
    "enum(Windows.Security.Credentials.UI.UserConsentVerificationResult;i4)"
)


def _call(target: ctypes.c_void_p, position: int, *typed: tuple) -> None:
    """Call one function of a Windows object. Arguments come as (type, value)."""
    table = ctypes.cast(target, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    function = ctypes.WINFUNCTYPE(_RESULT, ctypes.c_void_p, *[kind for kind, _ in typed])(
        table[position]
    )
    if function(target, *[value for _, value in typed]) < 0:
        raise OSError("Windows refused the request")


def _ask(message: str, seconds: float) -> int | None:
    """Show the prompt; return Windows' answer, or None when none came in time."""
    combase = ctypes.WinDLL("combase")
    user32 = ctypes.WinDLL("user32")
    user32.GetForegroundWindow.restype = wintypes.HWND
    combase.WindowsCreateString.argtypes = [
        wintypes.LPCWSTR,
        wintypes.UINT,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    combase.WindowsDeleteString.argtypes = [ctypes.c_void_p]
    combase.RoGetActivationFactory.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(_Guid),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    combase.RoGetActivationFactory.restype = _RESULT
    combase.RoInitialize(1)

    def text(value: str) -> ctypes.c_void_p:
        made = ctypes.c_void_p()
        combase.WindowsCreateString(value, len(value), ctypes.byref(made))
        return made

    name, verifier = text(_CLASS), ctypes.c_void_p()
    found = combase.RoGetActivationFactory(
        name, ctypes.byref(_guid(_FOR_A_WINDOW)), ctypes.byref(verifier)
    )
    combase.WindowsDeleteString(name)
    if found < 0:
        raise OSError("Windows Hello is not available")

    words, operation, progress = text(message), ctypes.c_void_p(), ctypes.c_void_p()
    try:
        # In front of whichever window the person is using: the app's own.
        _call(
            verifier,
            _REQUEST,
            (wintypes.HWND, user32.GetForegroundWindow()),
            (ctypes.c_void_p, words),
            (ctypes.POINTER(_Guid), ctypes.byref(_guid(_VERIFICATION))),
            (ctypes.POINTER(ctypes.c_void_p), ctypes.byref(operation)),
        )
        _call(
            operation,
            _QUERY,
            (ctypes.POINTER(_Guid), ctypes.byref(_guid(_PROGRESS))),
            (ctypes.POINTER(ctypes.c_void_p), ctypes.byref(progress)),
        )
        status, until = ctypes.c_int(_STARTED), time.monotonic() + seconds
        while True:
            _call(progress, _STATUS, (ctypes.POINTER(ctypes.c_int), ctypes.byref(status)))
            if status.value != _STARTED:
                break
            if time.monotonic() > until:
                _call(progress, _CANCEL)
                return None
            time.sleep(0.1)
        if status.value != _COMPLETED:
            return None
        answer = ctypes.c_int(-1)
        _call(operation, _GET_RESULT, (ctypes.POINTER(ctypes.c_int), ctypes.byref(answer)))
        return answer.value
    finally:
        combase.WindowsDeleteString(words)
        for held in (progress, operation, verifier):
            if held:
                _call(held, _RELEASE)


def confirm(profile: str, seconds: float = WAIT_SECONDS) -> bool:
    """True only when Windows says it has verified the person."""
    if sys.platform != "win32":
        return False
    message = f"Confirm it is you, to set a new password for the Household profile '{profile}'."
    try:
        return _ask(message, seconds) == VERIFIED
    except (OSError, AttributeError, ValueError):
        return False
