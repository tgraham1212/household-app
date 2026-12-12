"""Checks behind the project standards.

Each check returns a list of findings (plain sentences naming the file and
the problem). An empty list means the standard is met. The tests in tests/
run these checks on the project, and also on deliberately broken samples to
prove that each check can fail.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "engine" / "household"
UI_SRC = ROOT / "ui" / "src"
DOCS = ROOT / "docs"
OPENSPEC = ROOT / "openspec"


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()
