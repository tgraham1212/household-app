import pytest
from household import config
from household.profiles import ProfileStore


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """A throwaway data folder, so tests never touch real profiles."""
    folder = tmp_path / "data"
    monkeypatch.setenv(config.DATA_DIR_SETTING, str(folder))
    return folder


@pytest.fixture
def store(data_dir):
    return ProfileStore()
