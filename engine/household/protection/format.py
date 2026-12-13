"""Format 1 of a profile file (requirements 8.1 and 8.2).

    bytes 0-7      the letters HOUSEHLD
    bytes 8-9      the format number, 1
    bytes 10-13    the length of the header, N
    next N bytes   the header: JSON text holding the profile's id and its locks
    next 32 bytes  a SHA-256 check of every byte before it
    next 12 bytes  a random value used once (a "nonce"), new at every save
    the rest       the SQLite database, encrypted with AES-256-GCM under the data key

Every byte before the encrypted part is given to AES-GCM as "associated
data", so decryption fails if one bit anywhere in the file has changed.

The SHA-256 check is not a secret and adds no security. It is there so that a
header damaged on disk is reported as damage before a password is tried. A
flipped bit in the password's lock would otherwise look like a wrong password.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from household.protection import DamagedFile, UnknownFormat

MAGIC = b"HOUSEHLD"
FORMAT = 1
KEY_BYTES = 32
NONCE_BYTES = 12
CHECK_BYTES = 32
# A real header is under 1,000 bytes. The limit stops a doctored length from
# asking for a huge read.
MAX_HEADER_BYTES = 65_536
_FIXED_BYTES = len(MAGIC) + 2 + 4

DAMAGED = "This profile file is damaged: {reason}. Restore it from a copy (see docs/backups.md)."


@dataclass(frozen=True)
class Parsed:
    """A profile file taken apart, not yet decrypted."""

    header: dict
    associated: bytes  # every byte before the encrypted part
    nonce: bytes
    encrypted: bytes


def damaged(reason: str) -> DamagedFile:
    return DamagedFile(DAMAGED.format(reason=reason))


def to_text(value: bytes) -> str:
    """Bytes as text, for the header."""
    return base64.b64encode(value).decode("ascii")


def from_text(value: object, length: int | None = None) -> bytes:
    """Bytes back from header text. Anything else means a damaged header."""
    if not isinstance(value, str):
        raise damaged("a value in its header is missing")
    try:
        data = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError) as error:
        raise damaged("a value in its header cannot be read") from error
    if length is not None and len(data) != length:
        raise damaged("a value in its header has the wrong length")
    return data


def write(header: dict, data_key: bytes, database: bytes) -> bytes:
    """The bytes of a profile file holding `database`, encrypted under `data_key`."""
    body = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(body) > MAX_HEADER_BYTES:
        raise ValueError("The header is larger than the format allows.")
    start = MAGIC + FORMAT.to_bytes(2, "big") + len(body).to_bytes(4, "big") + body
    nonce = os.urandom(NONCE_BYTES)
    associated = start + hashlib.sha256(start).digest() + nonce
    return associated + AESGCM(data_key).encrypt(nonce, database, associated)


def read(blob: bytes) -> Parsed:
    """Take a profile file apart and check everything that needs no key."""
    if blob[: len(MAGIC)] != MAGIC:
        raise damaged("it does not begin as a profile file does")
    if len(blob) < _FIXED_BYTES:
        raise damaged("it is cut short")
    number = int.from_bytes(blob[8:10], "big")
    if number != FORMAT:
        raise UnknownFormat(
            f"This profile file is written in format {number}. This version of the app reads "
            f"format {FORMAT}. Open it with the version of the app that wrote it, or a newer one."
        )
    length = int.from_bytes(blob[10:14], "big")
    if length > MAX_HEADER_BYTES:
        raise damaged("its header is longer than a header can be")
    header_end = _FIXED_BYTES + length
    check_end = header_end + CHECK_BYTES
    nonce_end = check_end + NONCE_BYTES
    if len(blob) < nonce_end:
        raise damaged("it is cut short")
    if hashlib.sha256(blob[:header_end]).digest() != blob[header_end:check_end]:
        raise damaged("its header has changed since it was saved")
    try:
        header = json.loads(blob[_FIXED_BYTES:header_end].decode("utf-8"))
    except ValueError as error:
        raise damaged("its header cannot be read") from error
    if not isinstance(header, dict):
        raise damaged("its header cannot be read")
    return Parsed(header, blob[:nonce_end], blob[check_end:nonce_end], blob[nonce_end:])


def decrypt(parsed: Parsed, data_key: bytes) -> bytes:
    """The database inside a profile file. Fails if one bit of the file has changed."""
    try:
        return AESGCM(data_key).decrypt(parsed.nonce, parsed.encrypted, parsed.associated)
    except InvalidTag as error:
        raise damaged("its contents have changed since they were saved") from error
