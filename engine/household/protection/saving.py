"""Writing profile files: all or nothing (requirements 9.1 and 9.2).

This is the only module that writes a profile file or a copy of one. A new
version is first written in full beside the file, as `<name>.household.tmp`,
and flushed to disk. Then one Windows operation swaps it into place. At every
instant the real file is either the complete earlier version or the complete
new one.

Windows refuses the swap while another program, such as a virus scanner, has
the file open. The swap is then tried again for up to 3 seconds before the
save is given up and reported.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from household.protection import SaveFailed

# Seconds to wait before each further try: 3 seconds in all.
RETRY_WAITS: tuple[float, ...] = (0.1, 0.2, 0.4, 0.8, 1.5)
TEMPORARY_SUFFIX = ".tmp"


def beside(path: Path) -> Path:
    """Where the new version of `path` is written before it is swapped in."""
    return path.with_name(path.name + TEMPORARY_SUFFIX)


def read(path: Path) -> bytes:
    return path.read_bytes()


def write_beside(path: Path, blob: bytes) -> Path:
    """Write the new version in full beside the file, and have Windows put it on disk."""
    temporary = beside(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(temporary, "wb") as file:
            file.write(blob)
            file.flush()
            os.fsync(file.fileno())
    except OSError as error:
        remove_leftover(path)
        raise SaveFailed(f"The change could not be saved: {error}") from error
    return temporary


def swap_in(
    path: Path,
    waits: Sequence[float] = RETRY_WAITS,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Put the version written beside the file in its place, in one step."""
    temporary = beside(path)
    for wait in (*waits, None):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            # Another program has the file open. Give it a moment and try again.
            if wait is not None:
                sleep(wait)
        except OSError as error:
            remove_leftover(path)
            raise SaveFailed(f"The change could not be saved: {error}") from error
    remove_leftover(path)
    raise SaveFailed(
        f"The change could not be saved: another program kept {path.name} open for "
        f"{sum(waits):g} seconds. Nothing was changed. Try again in a moment."
    )


def save(
    path: Path,
    blob: bytes,
    waits: Sequence[float] = RETRY_WAITS,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Replace the file at `path` with `blob`, whole, or leave it exactly as it was."""
    write_beside(path, blob)
    swap_in(path, waits, sleep)


def remove_leftover(path: Path) -> None:
    """Remove what a save that was cut off left beside the file."""
    try:
        beside(path).unlink(missing_ok=True)
    except OSError:
        pass  # it is tried again at the next save, which writes over it
