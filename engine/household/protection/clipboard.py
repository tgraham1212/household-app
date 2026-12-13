"""Copying a recovery key to the Windows clipboard without leaving it behind
(requirement 8.7).

Windows can keep a history of what is copied (Windows+V) and can sync the
clipboard to the owner's other devices through Microsoft's servers. A web page
cannot opt out of either. A Windows program can, by marking what it copies,
which is why the engine does the copying and not the page. The three marks are
the ones password managers use:

    ExcludeClipboardContentFromMonitorProcessing   clipboard tools should ignore it
    CanIncludeInClipboardHistory = 0               keep it out of the history
    CanUploadToCloudClipboard = 0                  keep it off other devices
"""

from __future__ import annotations

import ctypes
import sys
import time

CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002
EXCLUDE = "ExcludeClipboardContentFromMonitorProcessing"
HISTORY = "CanIncludeInClipboardHistory"
CLOUD = "CanUploadToCloudClipboard"
MARKS = (EXCLUDE, HISTORY, CLOUD)


class ClipboardError(Exception):
    """Windows would not let the app use the clipboard."""


def libraries():
    """Windows' clipboard and memory functions, with the sizes of their values stated."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    pointer, number = ctypes.c_void_p, ctypes.c_uint
    user32.OpenClipboard.argtypes = [pointer]
    user32.OpenClipboard.restype = ctypes.c_int
    user32.CloseClipboard.restype = ctypes.c_int
    user32.EmptyClipboard.restype = ctypes.c_int
    user32.RegisterClipboardFormatW.argtypes = [ctypes.c_wchar_p]
    user32.RegisterClipboardFormatW.restype = number
    user32.SetClipboardData.argtypes = [number, pointer]
    user32.SetClipboardData.restype = pointer
    user32.GetClipboardData.argtypes = [number]
    user32.GetClipboardData.restype = pointer
    user32.EnumClipboardFormats.argtypes = [number]
    user32.EnumClipboardFormats.restype = number
    user32.IsClipboardFormatAvailable.argtypes = [number]
    user32.IsClipboardFormatAvailable.restype = ctypes.c_int
    kernel32.GlobalAlloc.argtypes = [number, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = pointer
    kernel32.GlobalLock.argtypes = [pointer]
    kernel32.GlobalLock.restype = pointer
    kernel32.GlobalUnlock.argtypes = [pointer]
    kernel32.GlobalUnlock.restype = ctypes.c_int
    kernel32.GlobalSize.argtypes = [pointer]
    kernel32.GlobalSize.restype = ctypes.c_size_t
    kernel32.GlobalFree.argtypes = [pointer]
    kernel32.GlobalFree.restype = pointer
    return user32, kernel32


def open_clipboard(user32, tries: int = 20, pause: float = 0.05) -> None:
    """Only one program can have the clipboard open at a time, so wait briefly for it."""
    for _ in range(tries):
        if user32.OpenClipboard(None):
            return
        time.sleep(pause)
    raise ClipboardError("Another program is using the clipboard. Try Copy again.")


def put(user32, kernel32, kind: int, data: bytes) -> None:
    """Hand Windows one piece of clipboard data. The clipboard must be open."""
    handle = kernel32.GlobalAlloc(_GMEM_MOVEABLE, max(len(data), 1))
    if not handle:
        raise ClipboardError("Windows had no memory for the clipboard.")
    target = kernel32.GlobalLock(handle)
    ctypes.memmove(target, data, len(data))
    kernel32.GlobalUnlock(handle)
    if not user32.SetClipboardData(kind, handle):
        kernel32.GlobalFree(handle)  # Windows did not take it, so it is still ours
        raise ClipboardError("Windows refused what was copied.")


def copy_secret(text: str) -> None:
    """Put `text` on the clipboard, marked to stay out of history and cloud sync."""
    if sys.platform != "win32":
        raise ClipboardError("Copying is available on Windows only.")
    user32, kernel32 = libraries()
    nothing = (0).to_bytes(4, "little")
    open_clipboard(user32)
    try:
        user32.EmptyClipboard()
        # The marks go on first, so the text is never on the clipboard without them.
        put(user32, kernel32, user32.RegisterClipboardFormatW(EXCLUDE), nothing)
        put(user32, kernel32, user32.RegisterClipboardFormatW(HISTORY), nothing)
        put(user32, kernel32, user32.RegisterClipboardFormatW(CLOUD), nothing)
        put(user32, kernel32, CF_UNICODETEXT, (text + "\0").encode("utf-16-le"))
    finally:
        user32.CloseClipboard()
