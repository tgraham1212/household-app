"""Where the app keeps its data.

Personal data lives in the user data folder, outside the project folder, so
version control cannot publish it (requirement 2.1).
"""

from __future__ import annotations

import os
from pathlib import Path

DATA_FOLDER_NAME = "HouseholdApp"
DATA_DIR_SETTING = "HOUSEHOLD_DATA_DIR"


class ConfigError(Exception):
    """The app is set up in a way it refuses to run with."""


def project_root() -> Path | None:
    """The folder holding this project's code, or None when run from an install."""
    for folder in Path(__file__).resolve().parents:
        if (folder / "pyproject.toml").is_file() and (folder / "openspec").is_dir():
            return folder
    return None


def default_data_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    return base / DATA_FOLDER_NAME


def data_dir() -> Path:
    """The user data folder. Refuses a folder inside the project."""
    override = os.environ.get(DATA_DIR_SETTING)
    folder = (Path(override) if override else default_data_dir()).resolve()
    root = project_root()
    if root is not None and (folder == root or root in folder.parents):
        raise ConfigError(
            f"The data folder ({folder}) is inside the project folder ({root}). "
            "Personal data must be kept outside the project so it can never be "
            f"committed. Remove or change the {DATA_DIR_SETTING} setting."
        )
    return folder


def profiles_dir() -> Path:
    return data_dir() / "profiles"
