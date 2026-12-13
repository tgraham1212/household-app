"""The three locks on a profile's data key (requirements 8.4, 8.5, 8.7, 8.10).

The data key is 32 random bytes made once per profile. It encrypts the
database and is never written anywhere by itself. The file's header holds
three copies of it, each encrypted ("wrapped") with AES-256-GCM under a
different key:

    password lock   the password, turned into a key by Argon2id
    recovery lock   the recovery key, turned into a key by HKDF-SHA256
    Windows lock    a random secret kept in Windows Credential Manager

Any one of them opens the profile. See docs/profile-protection.md.
"""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass

from argon2.exceptions import Argon2Error
from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from household import secrets as credentials
from household.protection import (
    InvalidPassword,
    InvalidRecoveryKey,
    NotAvailable,
    WrongSecret,
    format,
)

MIN_PASSWORD = 12
MAX_PASSWORD = 1024
SALT_BYTES = 16
RECOVERY_BYTES = 20  # 160 bits
RECOVERY_GROUPS = 8
RECOVERY_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
# Digits that base32 does not use, read as the letters they are mistaken for.
_LOOKALIKES = str.maketrans({"0": "O", "1": "I", "8": "B"})
CREDENTIAL_PREFIX = "profile-lock:"


@dataclass(frozen=True)
class Cost:
    """What Argon2id is asked to spend on one password."""

    memory_kib: int
    passes: int
    lanes: int


# About a quarter of a second and 256 MiB for each guess (requirement 8.5).
FULL = Cost(memory_kib=262_144, passes=3, lanes=4)
# For the demo profile, whose password is published.
LIGHT = Cost(memory_kib=19_456, passes=2, lanes=1)
# The most a file may ask for. More than this is treated as damage, so a
# doctored file cannot use up the PC's memory.
LIMIT = Cost(memory_kib=1_048_576, passes=10, lanes=16)


def new_data_key() -> bytes:
    return os.urandom(format.KEY_BYTES)


def _wrap(key: bytes, data_key: bytes, kind: str) -> dict:
    nonce = os.urandom(format.NONCE_BYTES)
    wrapped = AESGCM(key).encrypt(nonce, data_key, kind.encode("ascii"))
    return {"nonce": format.to_text(nonce), "wrapped": format.to_text(wrapped)}


def _unwrap(key: bytes, lock: dict, kind: str) -> bytes | None:
    """The data key, or None when `key` is not the one that locked it."""
    nonce = format.from_text(lock.get("nonce"), format.NONCE_BYTES)
    wrapped = format.from_text(lock.get("wrapped"), format.KEY_BYTES + 16)
    try:
        return AESGCM(key).decrypt(nonce, wrapped, kind.encode("ascii"))
    except InvalidTag:
        return None


def _part(header: dict, kind: str) -> dict:
    locks = header.get("locks")
    lock = locks.get(kind) if isinstance(locks, dict) else None
    if not isinstance(lock, dict):
        raise format.damaged(f"its {kind} lock is missing")
    return lock


def _whole_number(lock: dict, name: str) -> int:
    value = lock.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise format.damaged(f"the setting '{name}' is missing from its header")
    return value


# -- the password lock ----------------------------------------------------------


def check_new_password(password: str) -> None:
    """The one rule for a new password: its length (requirement 8.4)."""
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise InvalidPassword(f"A password is at least {MIN_PASSWORD} characters.")
    if len(password) > MAX_PASSWORD:
        raise InvalidPassword(f"A password is at most {MAX_PASSWORD:,} characters.")


def _password_key(password: str, salt: bytes, cost: Cost) -> bytes:
    return hash_secret_raw(
        secret=password.encode("utf-8", "surrogatepass"),
        salt=salt,
        time_cost=cost.passes,
        memory_cost=cost.memory_kib,
        parallelism=cost.lanes,
        hash_len=format.KEY_BYTES,
        type=Type.ID,
    )


def password_lock(password: str, data_key: bytes, cost: Cost = FULL) -> dict:
    """Lock the data key with a new password."""
    check_new_password(password)
    salt = os.urandom(SALT_BYTES)
    return {
        "kdf": "argon2id",
        "memory_kib": cost.memory_kib,
        "passes": cost.passes,
        "lanes": cost.lanes,
        "salt": format.to_text(salt),
        **_wrap(_password_key(password, salt, cost), data_key, "password"),
    }


def password_cost(header: dict) -> Cost:
    """The Argon2id setting a file records. Refused as damage if it is beyond the limits."""
    lock = _part(header, "password")
    if lock.get("kdf") != "argon2id":
        raise format.damaged("its password lock names a method this app does not use")
    cost = Cost(
        _whole_number(lock, "memory_kib"),
        _whole_number(lock, "passes"),
        _whole_number(lock, "lanes"),
    )
    within = (
        1 <= cost.lanes <= LIMIT.lanes
        and 1 <= cost.passes <= LIMIT.passes
        and 8 * cost.lanes <= cost.memory_kib <= LIMIT.memory_kib
    )
    if not within:
        raise format.damaged("its password lock asks for more work than a profile ever needs")
    return cost


def open_with_password(header: dict, password: str) -> bytes:
    """The data key, given the password."""
    lock = _part(header, "password")
    cost = password_cost(header)  # checked before any memory is set aside
    salt = format.from_text(lock.get("salt"), SALT_BYTES)
    if not isinstance(password, str) or len(password) > MAX_PASSWORD:
        raise WrongSecret("That password does not open the profile.")
    try:
        key = _password_key(password, salt, cost)
    except Argon2Error as error:
        raise format.damaged("its password lock cannot be worked") from error
    data_key = _unwrap(key, lock, "password")
    if data_key is None:
        raise WrongSecret("That password does not open the profile.")
    return data_key


# -- the recovery lock ----------------------------------------------------------


def write_recovery_key(raw: bytes) -> str:
    """160 bits as 8 groups of 4 characters, for example K7QD-2MXR-..."""
    text = base64.b32encode(raw).decode("ascii")
    return "-".join(text[i : i + 4] for i in range(0, len(text), 4))


def new_recovery_key() -> str:
    return write_recovery_key(os.urandom(RECOVERY_BYTES))


def read_recovery_key(typed: str) -> bytes:
    """The 160 bits of a recovery key as typed: capitals, spaces and hyphens do not matter."""
    if not isinstance(typed, str):
        raise InvalidRecoveryKey("A recovery key is 8 groups of 4 letters and digits.")
    text = "".join(typed.upper().replace("-", "").split()).translate(_LOOKALIKES)
    strangers = sorted({character for character in text if character not in RECOVERY_ALPHABET})
    if strangers:
        raise InvalidRecoveryKey(
            "A recovery key holds only the letters A to Z and the digits 2 to 7. "
            f"That one holds {' '.join(strangers)}."
        )
    if len(text) != RECOVERY_GROUPS * 4:
        raise InvalidRecoveryKey(
            f"A recovery key is {RECOVERY_GROUPS} groups of 4 characters, {RECOVERY_GROUPS * 4} "
            f"in all. That one has {len(text)}."
        )
    return base64.b32decode(text)


def _recovery_key(raw: bytes, salt: bytes) -> bytes:
    derive = HKDF(
        algorithm=hashes.SHA256(),
        length=format.KEY_BYTES,
        salt=salt,
        info=b"household recovery lock",
    )
    return derive.derive(raw)


def recovery_lock(recovery_key: str, data_key: bytes) -> dict:
    salt = os.urandom(SALT_BYTES)
    key = _recovery_key(read_recovery_key(recovery_key), salt)
    return {"kdf": "hkdf-sha256", "salt": format.to_text(salt), **_wrap(key, data_key, "recovery")}


def open_with_recovery_key(header: dict, typed: str) -> bytes:
    """The data key, given the recovery key as typed."""
    raw = read_recovery_key(typed)
    lock = _part(header, "recovery")
    salt = format.from_text(lock.get("salt"), SALT_BYTES)
    data_key = _unwrap(_recovery_key(raw, salt), lock, "recovery")
    if data_key is None:
        raise WrongSecret("That recovery key does not open the profile.")
    return data_key


# -- the Windows lock -----------------------------------------------------------

NOT_ON_THIS_PC = (
    "This PC's Windows account cannot open the profile: it has not been opened here with its "
    "password. Use the recovery key."
)


def credential_name(profile_id: str) -> str:
    """The Credential Manager entry for a profile, named by its id, not its file name."""
    return f"{CREDENTIAL_PREFIX}{profile_id}"


def _windows_secret(name: str) -> bytes | None:
    stored = credentials.get_secret(name)
    if stored is None:
        return None
    try:
        secret = base64.b64decode(stored, validate=True)
    except ValueError:
        return None
    return secret if len(secret) == format.KEY_BYTES else None


def windows_lock(profile_id: str, data_key: bytes) -> dict:
    """Lock the data key with this PC's secret for the profile, making the secret if needed."""
    name = credential_name(profile_id)
    secret = _windows_secret(name)
    if secret is None:
        secret = os.urandom(format.KEY_BYTES)
        credentials.set_secret(name, format.to_text(secret))
    return {"credential": name, **_wrap(secret, data_key, "windows")}


def has_windows_lock(header: dict) -> bool:
    """False for a profile made without one (the demo profile)."""
    locks = header.get("locks")
    return isinstance(locks, dict) and isinstance(locks.get("windows"), dict)


def open_with_windows_account(header: dict) -> bytes:
    """The data key, given only that this is the Windows account that last opened the profile."""
    if not has_windows_lock(header):
        raise NotAvailable(NOT_ON_THIS_PC)
    lock = _part(header, "windows")
    name = lock.get("credential")
    # Only the app's own entries are ever read, whatever a doctored header names.
    if not isinstance(name, str) or not name.startswith(CREDENTIAL_PREFIX):
        raise format.damaged("its Windows lock names no entry of this app's")
    secret = _windows_secret(name)
    data_key = _unwrap(secret, lock, "windows") if secret is not None else None
    if data_key is None:
        raise NotAvailable(NOT_ON_THIS_PC)
    return data_key


def windows_lock_opens(header: dict) -> bool:
    try:
        open_with_windows_account(header)
    except NotAvailable:
        return False
    return True


def forget_windows_secret(profile_id: str) -> None:
    """Remove a profile's entry from Credential Manager. Done when the profile is deleted."""
    credentials.delete_secret(credential_name(profile_id))


# -- a new profile's header -----------------------------------------------------


def new_header(
    password: str, cost: Cost = FULL, windows: bool = True
) -> tuple[dict, bytes, str]:
    """The header, the data key and the recovery key of a profile that is being created."""
    check_new_password(password)
    profile_id = os.urandom(16).hex()
    data_key = new_data_key()
    recovery_key = new_recovery_key()
    header = {
        "profile_id": profile_id,
        "locks": {
            "password": password_lock(password, data_key, cost),
            "recovery": recovery_lock(recovery_key, data_key),
            "windows": windows_lock(profile_id, data_key) if windows else None,
        },
    }
    return header, data_key, recovery_key


def profile_id(header: dict) -> str:
    value = header.get("profile_id")
    if not isinstance(value, str) or not value:
        raise format.damaged("its header names no profile")
    return value
