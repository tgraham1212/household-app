"""Reading the Windows clipboard in tests, and putting it back as it was found.

The engine only ever writes to the clipboard (household/protection/clipboard.py).
Tests need to read it, so the reading lives here, outside the app.
"""

import ctypes

from household.protection import clipboard

# Kinds of clipboard data that are drawing objects, not plain memory. They cannot be
# copied out and put back as bytes, so a snapshot leaves them out.
_NOT_PLAIN_MEMORY = {2, 3, 9, 14, 0x80, 0x82, 0x83, 0x8E}


def _is_plain_memory(kind: int) -> bool:
    return kind not in _NOT_PLAIN_MEMORY and not 0x0200 <= kind <= 0x03FF


def _contents(user32, kernel32, kind: int) -> bytes | None:
    handle = user32.GetClipboardData(kind)
    if not handle:
        return None
    size = kernel32.GlobalSize(handle)
    address = kernel32.GlobalLock(handle)
    if not address:
        return None
    try:
        return ctypes.string_at(address, size)
    finally:
        kernel32.GlobalUnlock(handle)


def snapshot() -> list[tuple[int, bytes]]:
    """Everything on the clipboard that is plain memory, by kind."""
    user32, kernel32 = clipboard.libraries()
    clipboard.open_clipboard(user32)
    try:
        held, kind = [], user32.EnumClipboardFormats(0)
        while kind:
            if _is_plain_memory(kind):
                data = _contents(user32, kernel32, kind)
                if data is not None:
                    held.append((kind, data))
            kind = user32.EnumClipboardFormats(kind)
        return held
    finally:
        user32.CloseClipboard()


def restore(held: list[tuple[int, bytes]]) -> None:
    """Replace what is on the clipboard with a snapshot."""
    user32, kernel32 = clipboard.libraries()
    clipboard.open_clipboard(user32)
    try:
        user32.EmptyClipboard()
        for kind, data in held:
            clipboard.put(user32, kernel32, kind, data)
    finally:
        user32.CloseClipboard()


def read(kind: int | str) -> bytes | None:
    """One kind of clipboard data, by number or by registered name; None when absent."""
    user32, kernel32 = clipboard.libraries()
    if isinstance(kind, str):
        kind = user32.RegisterClipboardFormatW(kind)
    clipboard.open_clipboard(user32)
    try:
        if not user32.IsClipboardFormatAvailable(kind):
            return None
        return _contents(user32, kernel32, kind)
    finally:
        user32.CloseClipboard()


def text() -> str | None:
    data = read(clipboard.CF_UNICODETEXT)
    return None if data is None else data.decode("utf-16-le").split("\0", 1)[0]
