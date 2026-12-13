"""Requirements 9.1 to 9.9: a profile stays recoverable."""

import os
import signal
import subprocess
import sys
import textwrap
import time

import pytest
from household.protection import InUse, SaveFailed, guard, opened, saving
from protection_tools import PASSWORD, TEST_COST, account_names, add_account


@pytest.fixture
def home(tmp_path):
    """The path of a profile file holding one account, closed."""
    path = tmp_path / "profiles" / "home.household"
    profile, _ = opened.create("home", path, PASSWORD, TEST_COST)
    add_account(profile, "Earlier")
    profile.close()
    return path


def _open(path, **options):
    return opened.open_file("home", path, password=PASSWORD, **options)


# -- requirement 9.1 ------------------------------------------------------------


class Stopped(BaseException):
    """Stands in for the app being ended in the middle of a save."""


def test_interrupted_save_leaves_the_earlier_file(home, monkeypatch):
    before = home.read_bytes()
    profile = _open(home)

    def stopped(path, waits, sleep):
        raise Stopped

    # The new version is written beside the file; the app ends before the swap.
    with monkeypatch.context() as patch:
        patch.setattr(saving, "swap_in", stopped)
        with pytest.raises(Stopped):
            add_account(profile, "Never saved")
    profile.close()  # Windows lets go of the hold when a program ends

    unfinished = saving.beside(home)
    assert unfinished.is_file() and unfinished.name == "home.household.tmp"
    assert unfinished.read_bytes() != before, "the unfinished file held the new version"
    assert home.read_bytes() == before, "the real file is the complete earlier version"

    # The next sign-in: the earlier version opens, and the unfinished file is removed.
    reopened = _open(home)
    assert account_names(reopened) == ["Earlier"]
    assert not unfinished.exists()
    assert sorted(path.name for path in home.parent.iterdir()) == ["home.household"]
    reopened.close()


# -- requirement 9.2 ------------------------------------------------------------


def test_blocked_save_is_retried_then_refused(home):
    assert sum(saving.RETRY_WAITS) == 3.0, "a save is tried for 3 seconds in all"

    # Another program holds the file open for 1 second, then lets go.
    slept = []
    holder = open(home, "rb")  # noqa: SIM115 - held open on purpose

    def wait_and_release(seconds):
        slept.append(seconds)
        if sum(slept) >= 1.0:
            holder.close()

    profile = _open(home, sleep=wait_and_release)
    add_account(profile, "Saved after a wait")
    assert slept == [0.1, 0.2, 0.4, 0.8], "tried again until the file was released"
    assert not saving.beside(home).exists()
    profile.close()
    reopened = _open(home)
    assert account_names(reopened) == ["Earlier", "Saved after a wait"], "the change is on disk"
    reopened.close()

    # Another program holds the file for longer than 3 seconds.
    before = home.read_bytes()
    slept.clear()
    holder = open(home, "rb")  # noqa: SIM115
    try:
        profile = _open(home, sleep=slept.append)
        with pytest.raises(SaveFailed, match="could not be saved") as refused:
            add_account(profile, "Refused")
        assert "3 seconds" in str(refused.value)
        assert slept == list(saving.RETRY_WAITS)
        assert home.read_bytes() == before, "the file on disk is the earlier version"
        assert not saving.beside(home).exists(), "nothing is left beside it"
        # The open profile matches the file again: the refused change is gone from memory.
        assert account_names(profile) == ["Earlier", "Saved after a wait"]
    finally:
        holder.close()

    # Once the file is released, the same open profile saves as usual.
    add_account(profile, "Saved later")
    profile.close()
    reopened = _open(home)
    assert account_names(reopened) == ["Earlier", "Saved after a wait", "Saved later"]
    reopened.close()


# -- requirement 9.3 ------------------------------------------------------------

SECOND_ENGINE = """
    import sys
    from pathlib import Path
    from household.protection import opened

    profile = opened.open_file("home", Path(sys.argv[1]), password=sys.argv[2])
    print("open", os.getpid(), flush=True)
    sys.stdin.read()  # hold the profile until the program is ended
"""


def _end_by_force(process_id: int) -> None:
    """End a program the way Task Manager does: at once, with no chance to tidy up."""
    os.kill(process_id, signal.SIGTERM)  # on Windows this is TerminateProcess


def _wait_until_released(path) -> None:
    """Windows lets go of an ended program's holds a moment after it ends."""
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            guard.hold(path).release()
            return
        except InUse:
            time.sleep(0.05)
    raise AssertionError("the hold outlived the program that took it by 10 seconds")


def test_second_engine_is_refused(home, tmp_path):
    script = tmp_path / "second_engine.py"
    script.write_text("import os\n" + textwrap.dedent(SECOND_ENGINE))
    first = subprocess.Popen(
        [sys.executable, str(script), str(home), PASSWORD],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    # The program started above may be a launcher for the real Python, so the engine
    # reports its own process number and that is the one ended.
    engine = None
    try:
        said, number = first.stdout.readline().split()
        engine = int(number)
        assert said == "open", "the first engine holds the profile"

        # A second engine, given the right password, is refused.
        with pytest.raises(InUse, match="open in another copy of the app"):
            _open(home)
        # However the path is written, it is the same profile.
        with pytest.raises(InUse):
            _open(home.parent / "." / "HOME.household")

        # The first engine is ended by force, with no chance to tidy up.
        _end_by_force(engine)
        first.wait(timeout=10)
        _wait_until_released(home)
        second = _open(home)
        assert account_names(second) == ["Earlier"]

        # Within one engine too: a profile is held once.
        with pytest.raises(InUse):
            _open(home)
        second.close()
        _open(home).close()
    finally:
        first.stdin.close()  # the engine's read ends, so it ends even if the test failed
        if first.poll() is None and engine is not None:
            try:
                _end_by_force(engine)
            except OSError:
                pass  # it has ended already
        first.wait(timeout=10)
