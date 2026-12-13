"""Requirement 2.5: secrets are held by Windows Credential Manager."""

import sys
import uuid

import pytest
from household import secrets


@pytest.mark.real_credentials
@pytest.mark.skipif(sys.platform != "win32", reason="the app targets Windows")
def test_secret_round_trip_uses_credential_store(data_dir):
    name = f"test-{uuid.uuid4().hex}"
    value = "not-a-real-secret"
    try:
        secrets.set_secret(name, value)
        assert secrets.get_secret(name) == value
        assert secrets.store_name() == "WinVaultKeyring"
        # The value went to the credential store, so the data folder holds no file with it.
        assert not data_dir.exists() or not any(data_dir.rglob("*"))
    finally:
        secrets.delete_secret(name)
    assert secrets.get_secret(name) is None
