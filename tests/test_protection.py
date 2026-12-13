"""Requirements 8.1, 8.2, 8.5, 8.16 and 9.10: the profile file and the locks on its key."""

import hashlib
import json
import re
import subprocess
import sys
import uuid

import pytest
from household import secrets
from household.protection import (
    DamagedFile,
    InvalidPassword,
    InvalidRecoveryKey,
    NotAvailable,
    UnknownFormat,
    WrongSecret,
    format,
    locks,
)
from protection_tools import PASSWORD, TEST_COST

DATABASE = b"SQLite format 3\x00" + bytes(range(256)) * 4  # stands in for a database


def _file(password=PASSWORD, cost=TEST_COST, database=DATABASE):
    header, data_key, recovery_key = locks.new_header(password, cost)
    return format.write(header, data_key, database), recovery_key


def _open(blob, password=PASSWORD):
    """What opening a profile does with its file: take apart, unlock, decrypt."""
    parsed = format.read(blob)
    return format.decrypt(parsed, locks.open_with_password(parsed.header, password))


def _flip(blob, position, bit=0):
    changed = bytearray(blob)
    changed[position] ^= 1 << bit
    return bytes(changed)


def _with_header(blob, edit):
    """The same file with its header edited and its check worked out again, as someone
    altering the file on purpose would do."""
    parsed = format.read(blob)
    header = json.loads(json.dumps(parsed.header))
    edit(header)
    body = json.dumps(header, sort_keys=True, separators=(",", ":")).encode()
    start = format.MAGIC + (1).to_bytes(2, "big") + len(body).to_bytes(4, "big") + body
    return start + hashlib.sha256(start).digest() + parsed.nonce + parsed.encrypted


# -- requirement 8.2 ------------------------------------------------------------


def test_changed_file_is_refused():
    blob, _ = _file()
    assert _open(blob) == DATABASE
    header_length = int.from_bytes(blob[10:14], "big")
    header_end = 14 + header_length
    data_start = header_end + format.CHECK_BYTES + format.NONCE_BYTES

    def refused_as_damaged(changed):
        with pytest.raises(DamagedFile, match="damaged"):
            _open(changed)

    # One bit of the encrypted data, at its start, its middle and its end.
    for position in (data_start, (data_start + len(blob)) // 2, len(blob) - 1):
        refused_as_damaged(_flip(blob, position))

    # One bit anywhere in the header, which holds the three locks and their settings:
    # every byte of it is tried, with the right password.
    for position in range(14, header_end):
        refused_as_damaged(_flip(blob, position, bit=position % 8))
    for kind in ("password", "recovery", "windows"):
        assert kind.encode() in blob[14:header_end], "the locks are in the part just tried"

    # One bit of the check, of the value used once, and of the header's length.
    for position in (header_end, header_end + format.CHECK_BYTES, data_start - 1, 13):
        refused_as_damaged(_flip(blob, position))

    # Cut short: by 100 bytes, to a stub, and in the middle of the header.
    for length in (len(blob) - 100, 5, 14, header_end - 3, data_start - 1):
        refused_as_damaged(blob[:length])
    refused_as_damaged(b"")

    # The first bytes are not a profile's: an ordinary database, for one.
    refused_as_damaged(DATABASE)
    refused_as_damaged(b"X" + blob[1:])

    # Written by a newer version: the number is named.
    newer = blob[:8] + (2).to_bytes(2, "big") + blob[10:]
    with pytest.raises(UnknownFormat, match="format 2"):
        _open(newer)

    # Altered on purpose, with the check worked out again, is still caught.
    def rename_setting(header):
        lock = header["locks"]["password"]
        lock["memory_kjb"] = lock.pop("memory_kib")  # one bit of a setting's name

    def swap_recovery_lock(header):
        other, _, _ = locks.new_header(PASSWORD, TEST_COST)
        header["locks"]["recovery"] = other["locks"]["recovery"]

    def drop_the_locks(header):
        del header["locks"]

    for edit in (rename_setting, swap_recovery_lock, drop_the_locks):
        refused_as_damaged(_with_header(blob, edit))

    # The original still opens: nothing above changed it.
    assert _open(blob) == DATABASE


# -- requirements 8.4 and 8.5: the password lock --------------------------------


def test_password_key_settings(monkeypatch):
    # A profile made the ordinary way records the full setting.
    header, data_key, _ = locks.new_header(PASSWORD)
    recorded = format.read(format.write(header, data_key, DATABASE)).header["locks"]["password"]
    assert recorded["kdf"] == "argon2id"
    assert (recorded["memory_kib"], recorded["passes"], recorded["lanes"]) == (262_144, 3, 4)
    assert locks.FULL == locks.Cost(memory_kib=262_144, passes=3, lanes=4)

    # The demo profile's setting is the light one, because its password is published.
    assert (locks.LIGHT.memory_kib, locks.LIGHT.passes) == (19_456, 2)

    # A file that asks for more than the limits is damaged, and no memory is set aside.
    blob, _ = _file()
    worked = []
    real = locks.hash_secret_raw

    def watched(**given):
        worked.append(given)
        return real(**given)

    monkeypatch.setattr(locks, "hash_secret_raw", watched)
    assert _open(blob) == DATABASE and len(worked) == 1, "the stand-in is the one used"

    for setting, value in (
        ("memory_kib", 1_048_577),
        ("memory_kib", 2**40),
        ("passes", 11),
        ("lanes", 17),
        ("memory_kib", 0),
        ("passes", 0),
        ("memory_kib", "262144"),
        ("memory_kib", True),
    ):

        def ask_for(header, setting=setting, value=value):
            header["locks"]["password"][setting] = value

        with pytest.raises(DamagedFile, match="damaged"):
            _open(_with_header(blob, ask_for))
    assert len(worked) == 1, "Argon2id was not started for any of them"

    def at_the_limit(header):
        header["locks"]["password"]["memory_kib"] = 1_048_576

    monkeypatch.setattr(locks, "hash_secret_raw", lambda **given: worked.append(given) or b"k" * 32)
    with pytest.raises(WrongSecret):  # allowed through; the stand-in key opens nothing
        _open(_with_header(blob, at_the_limit))
    assert worked[-1]["memory_cost"] == 1_048_576


def test_wrong_password_is_refused():
    blob, _ = _file()
    for wrong in ("correct horse batter", PASSWORD + " ", PASSWORD.upper(), "", "x" * 5000):
        with pytest.raises(WrongSecret, match="does not open"):
            _open(blob, wrong)
    assert _open(blob) == DATABASE


def test_password_length_is_the_only_rule():
    key = locks.new_data_key()
    for length in (0, 1, 11, 1025, 5000):
        with pytest.raises(InvalidPassword, match="12|1,024"):
            locks.password_lock("a" * length, key, TEST_COST)
    for accepted in ("a" * 12, "a" * 1024, "            ", "pässwörd mit ü", "🔑" * 12):
        lock = locks.password_lock(accepted, key, TEST_COST)
        header = {"locks": {"password": lock}}
        assert locks.open_with_password(header, accepted) == key
    # Counted as typed: nothing is trimmed.
    padded = locks.password_lock(" eleven chars ", key, TEST_COST)
    with pytest.raises(WrongSecret):
        locks.open_with_password({"locks": {"password": padded}}, "eleven chars")


# -- requirement 8.7: the recovery key ------------------------------------------

KEY_FORM = re.compile(r"([A-Z2-7]{4}-){7}[A-Z2-7]{4}")


def test_recovery_keys_read_back_as_written():
    seen = set()
    for _ in range(1000):
        key = locks.new_recovery_key()
        assert KEY_FORM.fullmatch(key)
        raw = locks.read_recovery_key(key)
        assert len(raw) * 8 == 160
        assert locks.write_recovery_key(raw) == key
        seen.add(key)
    assert len(seen) == 1000, "every key is different"


def test_recovery_key_is_read_loosely():
    # An invented key holding every letter that has a look-alike digit. Written as
    # groups so that the secret scan does not take it for a real key.
    key = "-".join(["OIBO", "IBOI", "K7QD", "2MXR", "AAAA", "ZZZZ", "2345", "67BI"])
    raw = locks.read_recovery_key(key)
    for typed in (
        key.lower(),
        key.replace("-", ""),
        key.replace("-", " "),
        "  " + key.lower().replace("-", "  ") + "\n",
        key.replace("O", "0").replace("I", "1").replace("B", "8"),
        "o1b0 1bo1 k7qd 2mxr aaaa zzzz 2345 6781",
    ):
        assert locks.read_recovery_key(typed) == raw, typed

    data_key = locks.new_data_key()
    header = {"locks": {"recovery": locks.recovery_lock(key, data_key)}}
    assert locks.open_with_recovery_key(header, key.lower().replace("-", " ")) == data_key
    with pytest.raises(WrongSecret, match="does not open"):
        locks.open_with_recovery_key(header, locks.new_recovery_key())


def test_malformed_recovery_keys_are_refused_with_a_message():
    key = locks.new_recovery_key()
    for typed, said in (
        ("", "has 0"),
        (key[:-1], "has 31"),
        (key + "A", "has 33"),
        (key[:-1] + "9", "holds 9"),
        (key[:-1] + "!", "holds !"),
        (key.replace("-", "_"), "holds _"),
        (None, "8 groups of 4"),
        (12345, "8 groups of 4"),
    ):
        with pytest.raises(InvalidRecoveryKey, match=re.escape(said)):
            locks.read_recovery_key(typed)


# -- requirement 8.10: the Windows lock -----------------------------------------


def _credential_manager_lists(text: str) -> bool:
    listed = subprocess.run(["cmdkey", "/list"], capture_output=True, text=True, check=True)
    return text in listed.stdout


@pytest.mark.real_credentials
@pytest.mark.skipif(sys.platform != "win32", reason="the app targets Windows")
def test_windows_lock_uses_credential_manager():
    profile = f"test-{uuid.uuid4().hex}"
    other = f"test-{uuid.uuid4().hex}"
    data_key = locks.new_data_key()
    try:
        header = {"locks": {"windows": locks.windows_lock(profile, data_key)}}
        assert header["locks"]["windows"]["credential"] == f"profile-lock:{profile}"
        assert _credential_manager_lists(profile), "the secret is kept by Windows"
        assert locks.open_with_windows_account(header) == data_key

        # A second lock for the same profile uses the same secret, so both open.
        kept = secrets.get_secret(locks.credential_name(profile))
        again = {"locks": {"windows": locks.windows_lock(profile, data_key)}}
        assert secrets.get_secret(locks.credential_name(profile)) == kept
        assert locks.open_with_windows_account(again) == data_key
        assert locks.open_with_windows_account(header) == data_key

        # A profile this PC holds no secret for: the lock does not open.
        moved = {**header["locks"]["windows"], "credential": f"profile-lock:{other}"}
        elsewhere = {"locks": {"windows": moved}}
        with pytest.raises(NotAvailable, match="Use the recovery key"):
            locks.open_with_windows_account(elsewhere)
        assert not locks.windows_lock_opens(elsewhere)

        # Removed with the profile.
        locks.forget_windows_secret(profile)
        with pytest.raises(NotAvailable):
            locks.open_with_windows_account(header)
        locks.forget_windows_secret(profile)  # a second removal is not an error
    finally:
        secrets.delete_secret(locks.credential_name(profile))
        secrets.delete_secret(locks.credential_name(other))
    assert not _credential_manager_lists("profile-lock:test-")


def test_windows_lock_reads_only_the_apps_own_entries(credentials):
    credentials["aggregator-token"] = format.to_text(b"s" * 32)
    data_key = locks.new_data_key()
    lock = locks.windows_lock("abc", data_key)
    doctored = {"locks": {"windows": {**lock, "credential": "aggregator-token"}}}
    with pytest.raises(DamagedFile):
        locks.open_with_windows_account(doctored)

    # A profile made without a Windows lock, as the demo is.
    assert not locks.has_windows_lock({"locks": {"windows": None}})
    with pytest.raises(NotAvailable):
        locks.open_with_windows_account({"locks": {"windows": None}})
