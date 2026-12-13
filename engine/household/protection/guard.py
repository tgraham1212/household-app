"""One running copy of the app holds a profile (requirement 9.3).

Every save rewrites the whole file, so two engines holding the same profile
would silently undo each other's changes. While a profile is open the engine
holds a named Windows mutex made from the file's path. A second engine that
asks for the same name is told it exists already and refuses to open the
profile.

Windows releases a mutex when the program holding it ends for any reason, so
an engine that was ended abruptly leaves nothing behind to tidy up.
"""

from __future__ import annotations

import ctypes
import hashlib
import os
import sys
import weakref
from pathlib import Path

from household.protection import InUse

_ALREADY_EXISTS = 183


def mutex_name(path: Path) -> str:
    """The same name for the same file, however its path was written."""
    full = os.path.normcase(os.path.abspath(path))
    return "Local\\HouseholdApp-profile-" + hashlib.sha256(full.encode("utf-8")).hexdigest()


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.restype = ctypes.c_int
    return kernel32


class Guard:
    """The hold on one profile. Let go with `release`, or by the program ending."""

    def __init__(self, handle: int | None) -> None:
        self._release = (
            weakref.finalize(self, _kernel32().CloseHandle, handle) if handle is not None else None
        )

    def release(self) -> None:
        if self._release is not None:
            self._release()  # runs once, however often it is asked


def hold(path: Path) -> Guard:
    """Take the hold on the profile at `path`, or refuse because it is held already."""
    if sys.platform != "win32":
        return Guard(None)  # the app targets Windows; elsewhere there is nothing to ask
    kernel32 = _kernel32()
    handle = kernel32.CreateMutexW(None, 0, mutex_name(path))
    error = ctypes.get_last_error()
    if not handle:
        raise OSError(error, "Windows would not make the hold on the profile.")
    if error == _ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        raise InUse(
            f"The profile {path.stem!r} is open in another copy of the app. "
            "Lock or close that copy first."
        )
    return Guard(handle)
