"""The one approved place for secrets (requirement 2.5).

Secrets such as a read-only aggregator token are kept in Windows Credential
Manager through the `keyring` library. They are never written to a file.
"""

from __future__ import annotations

import keyring
from keyring.errors import KeyringError, PasswordDeleteError

SERVICE = "HouseholdApp"
# What the functions below raise when Credential Manager cannot be used.
Unavailable = KeyringError


def set_secret(name: str, value: str) -> None:
    keyring.set_password(SERVICE, name, value)


def get_secret(name: str) -> str | None:
    return keyring.get_password(SERVICE, name)


def delete_secret(name: str) -> None:
    try:
        keyring.delete_password(SERVICE, name)
    except PasswordDeleteError:
        pass  # already absent


def store_name() -> str:
    """Name of the credential store in use, for display and tests."""
    return type(keyring.get_keyring()).__name__
