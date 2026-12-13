"""Checks that profile data reaches disk only through the protected file.

Requirement 8.1: a profile's file holds no readable data. Two rules keep that
true as the engine grows:

1. Engine code connects SQLite to memory only, and only in `storage/__init__.py`.
   A database opened on a file would be a readable copy of a profile.
2. Engine code writes files only in `protection/saving.py`. Whatever is written
   to a profile goes through the one place that encrypts and saves it.

Deleting a file and making a folder write no data, so they are allowed anywhere.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from tools.checks import relative

# The only engine file allowed to connect to SQLite, and what it may connect to.
DATABASE_FILE = "storage/__init__.py"
MEMORY = ":memory:"
# The only engine file allowed to write files.
SAVING_FILE = "protection/saving.py"

# Other libraries that keep data in files of their own.
STORE_MODULES = {"aiosqlite", "apsw", "dbm", "duckdb", "peewee", "pickle", "shelve", "sqlalchemy"}
# Libraries whose purpose is writing, copying or moving files.
FILE_MODULES = {"shutil", "tempfile"}
# Path operations that write a file, whatever they are called on.
WRITING_METHODS = {"write_bytes", "write_text", "touch", "rename", "hardlink_to", "symlink_to"}
# Operations of the `os` library that write, move or open files.
OS_WRITERS = {"open", "fdopen", "replace", "rename", "renames", "link", "symlink", "truncate"}
LOG_FILE_CLASSES = {"FileHandler", "RotatingFileHandler", "TimedRotatingFileHandler"}
# SQL that makes SQLite write a database to a file from a connection held in memory.
_SQL_TO_FILE = re.compile(r"\bATTACH\s+(DATABASE\s+)?['\"?:@$]|\bVACUUM\s+INTO\b", re.IGNORECASE)
_WRITING_MODE = re.compile(r"[wax+]")


def _names_for(tree: ast.AST, module: str) -> tuple[set[str], set[str]]:
    """The names a file uses for a library, and for things imported from it.

    `import sqlite3 as db` gives ({"db"}, set()); `from sqlite3 import connect as c`
    gives (set(), {"c"}).
    """
    library, members = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            library |= {alias.asname or alias.name for alias in node.names if alias.name == module}
        elif isinstance(node, ast.ImportFrom) and node.module == module:
            members |= {alias.asname or alias.name for alias in node.names}
    return library, members


def _imports(tree: ast.AST) -> list[tuple[str, int]]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(alias.name.split(".")[0], node.lineno) for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.append((node.module.split(".")[0], node.lineno))
    return found


def _is_call_to(node: ast.Call, library: set[str], members: set[str], name: str) -> bool:
    """Whether a call is `<library>.<name>(...)` or `<name>(...)` imported from it."""
    func = node.func
    if isinstance(func, ast.Attribute) and func.attr == name:
        return isinstance(func.value, ast.Name) and func.value.id in library
    return isinstance(func, ast.Name) and func.id == name and name in members


def _mode(node: ast.Call, position: int) -> str | None:
    """The text given as a call's `mode`, by position or by name, if it is written out."""
    given = node.args[position] if len(node.args) > position else None
    for keyword in node.keywords:
        if keyword.arg == "mode":
            given = keyword.value
    if isinstance(given, ast.Constant) and isinstance(given.value, str):
        return given.value
    return None


def _database_findings(tree: ast.AST, where: str, is_database_file: bool) -> list[str]:
    findings = []
    library, members = _names_for(tree, "sqlite3")
    for module, line in _imports(tree):
        if module in STORE_MODULES:
            findings.append(
                f"{where}:{line}: imports '{module}', which keeps data in files of its own. "
                "Profile data is held in memory and saved only as the protected file."
            )
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if _SQL_TO_FILE.search(node.value):
                findings.append(
                    f"{where}:{node.lineno}: has SQL that makes SQLite write a database to a "
                    "file (ATTACH or VACUUM INTO). Profile data is saved only as the "
                    "protected file."
                )
        if not isinstance(node, ast.Call):
            continue
        connects = _is_call_to(node, library, members, "connect") or _is_call_to(
            node, library, members, "Connection"
        )
        if not connects:
            continue
        if not is_database_file:
            findings.append(
                f"{where}:{node.lineno}: connects to SQLite. Only {DATABASE_FILE} may, "
                "and only to memory."
            )
            continue
        target = node.args[0] if node.args else None
        for keyword in node.keywords:
            if keyword.arg == "database":
                target = keyword.value
        if not (isinstance(target, ast.Constant) and target.value == MEMORY):
            findings.append(
                f"{where}:{node.lineno}: connects SQLite to something other than "
                f"'{MEMORY}'. A database on disk would be a readable copy of a profile."
            )
    return findings


def _writing_findings(tree: ast.AST, where: str) -> list[str]:
    findings = []
    os_names, os_members = _names_for(tree, "os")
    only = f"Only {SAVING_FILE} writes files."

    for module, line in _imports(tree):
        if module in FILE_MODULES:
            findings.append(f"{where}:{line}: imports '{module}', which writes files. {only}")

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        line = node.lineno
        if isinstance(func, ast.Name) and func.id == "open":
            mode = _mode(node, 1)
            if mode is None and (len(node.args) > 1 or any(k.arg == "mode" for k in node.keywords)):
                findings.append(
                    f"{where}:{line}: opens a file in a way that cannot be told from the "
                    f"code. Write the mode out, or use the saving module. {only}"
                )
            elif mode is not None and _WRITING_MODE.search(mode):
                findings.append(f"{where}:{line}: opens a file for writing ('{mode}'). {only}")
        elif any(_is_call_to(node, os_names, os_members, name) for name in OS_WRITERS):
            called = func.attr if isinstance(func, ast.Attribute) else func.id
            findings.append(f"{where}:{line}: calls 'os.{called}', which writes files. {only}")
        elif isinstance(func, ast.Attribute):
            if func.attr in WRITING_METHODS:
                findings.append(
                    f"{where}:{line}: calls '.{func.attr}(...)', which writes a file. {only}"
                )
            elif func.attr == "open":
                mode = _mode(node, 0)
                if mode is not None and _WRITING_MODE.search(mode):
                    findings.append(f"{where}:{line}: opens a file for writing ('{mode}'). {only}")
            elif func.attr == "replace" and len(node.args) == 1 and not node.keywords:
                # Text is replaced with two values; a path is moved onto one.
                findings.append(
                    f"{where}:{line}: calls '.replace(...)' with one value, which moves a "
                    f"file onto another. {only}"
                )
            elif func.attr in LOG_FILE_CLASSES:
                findings.append(f"{where}:{line}: writes a log to a file. {only}")
            elif func.attr == "basicConfig" and any(k.arg == "filename" for k in node.keywords):
                findings.append(f"{where}:{line}: writes a log to a file. {only}")
        elif isinstance(func, ast.Name) and func.id in LOG_FILE_CLASSES:
            findings.append(f"{where}:{line}: writes a log to a file. {only}")
    return findings


def scan_storage(
    engine_dir: Path, database_file: str = DATABASE_FILE, saving_file: str = SAVING_FILE
) -> list[str]:
    """Findings for engine code that could put profile data on disk unprotected."""
    findings = []
    for path in sorted(engine_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        where = relative(path)
        inside = path.relative_to(engine_dir).as_posix()
        findings += _database_findings(tree, where, inside == database_file)
        if inside != saving_file:
            findings += _writing_findings(tree, where)
    return sorted(findings)
