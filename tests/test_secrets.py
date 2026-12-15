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


def test_tiingo_key_tool_keeps_the_key_in_the_credential_store(credentials, data_dir, tmp_path):
    from tools import set_tiingo_key

    key = "invented-tiingo-key-for-this-test"
    said: list[str] = []
    assert set_tiingo_key.main(ask=lambda prompt: f"  {key}\n", say=said.append) == 0
    assert credentials == {"tiingo-key": key}
    assert not any(key in line for line in said), "the key is never shown"
    assert not data_dir.exists() or not any(data_dir.rglob("*")), "no file holds it"

    # Nothing typed, or a key with a space, changes nothing.
    assert set_tiingo_key.main(ask=lambda prompt: "  ", say=said.append) == 1
    assert set_tiingo_key.main(ask=lambda prompt: "two words", say=said.append) == 1
    assert credentials == {"tiingo-key": key}
    assert any("replaces it" in line for line in said), "a key already held is mentioned"


def test_rentcast_key_tool_keeps_the_key_in_the_credential_store(credentials, data_dir):
    from tools import set_rentcast_key

    key = "invented-rentcast-key-for-this-test"
    said: list[str] = []
    assert set_rentcast_key.main(ask=lambda prompt: f"  {key}\n", say=said.append) == 0
    assert credentials == {"rentcast-key": key}
    assert not any(key in line for line in said), "the key is never shown"
    assert not data_dir.exists() or not any(data_dir.rglob("*")), "no file holds it"

    # Nothing typed, or a key with a space, changes nothing.
    assert set_rentcast_key.main(ask=lambda prompt: "  ", say=said.append) == 1
    assert set_rentcast_key.main(ask=lambda prompt: "two words", say=said.append) == 1
    assert credentials == {"rentcast-key": key}
    assert any("replaces it" in line for line in said), "a key already held is mentioned"
