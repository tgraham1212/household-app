import pytest
from household import config, secrets
from household.profiles import ProfileStore


@pytest.fixture(autouse=True)
def credentials(request, monkeypatch):
    """Keep tests out of Windows Credential Manager, unless marked `real_credentials`.

    Secrets set during a test are held in a dictionary and gone when it ends.
    """
    if request.node.get_closest_marker("real_credentials"):
        yield None
        return
    held: dict[str, str] = {}
    monkeypatch.setattr(secrets, "set_secret", held.__setitem__)
    monkeypatch.setattr(secrets, "get_secret", held.get)
    monkeypatch.setattr(secrets, "delete_secret", lambda name: held.pop(name, None))
    yield held


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """A throwaway data folder, so tests never touch real profiles."""
    folder = tmp_path / "data"
    monkeypatch.setenv(config.DATA_DIR_SETTING, str(folder))
    return folder


@pytest.fixture
def store(data_dir):
    return ProfileStore()
