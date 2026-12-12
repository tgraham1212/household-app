"""Checks that documents keep up with the code (requirements 6.3, 6.4)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from tools.checks import DOCS, ENGINE, ROOT, relative

CALC_FIELDS = ("Module", "Formula", "Data sources", "Description", "Assumptions")
CLOSING_SECTION = "## Keeping This Document Current"
_BACKTICKED = re.compile(r"`([^`\s]+)`")
_TOP_LEVEL = ("engine/", "ui/", "window/", "tools/", "tests/", "docs/", "openspec/", ".github/")
_ROOT_FILES = {
    "README.md",
    "pyproject.toml",
    "uv.lock",
    ".gitignore",
    ".gitattributes",
    ".pre-commit-config.yaml",
    "rust-toolchain.toml",
}
# Folders that a build makes. Version control does not hold them, so a fresh copy of
# the project has none, and a document may still say what a build puts there.
_BUILD_OUTPUT = ("window/src-tauri/target/",)


# -- requirement 6.3: calculations ----------------------------------------------


def calculation_modules(
    engine: Path = ENGINE, extra: tuple[str, ...] = ("money.py",)
) -> list[Path]:
    """Modules that must be documented: the calculations folder, plus named extras."""
    folder = engine / "calculations"
    modules = [path for path in sorted(folder.glob("*.py")) if path.name != "__init__.py"]
    return modules + [engine / name for name in extra]


def calculation_findings(
    modules: list[Path], document: Path = DOCS / "calculations.md"
) -> list[str]:
    text = document.read_text(encoding="utf-8") if document.is_file() else ""
    sections = re.split(r"^## ", text, flags=re.MULTILINE)[1:]
    findings = []
    for module in modules:
        path = relative(module)
        section = next((s for s in sections if f"**Module:** `{path}`" in s), None)
        if section is None:
            findings.append(f"{path} has no section in {relative(document)}.")
            continue
        title = section.splitlines()[0]
        if not re.match(r"Calc \d+: \S", title):
            findings.append(f"The section for {path} must be headed 'Calc N: title'.")
        for name in CALC_FIELDS:
            if f"**{name}:**" not in section:
                findings.append(f"The section for {path} has no **{name}:** entry.")
    return findings


# -- requirement 6.4: feature documents -----------------------------------------


def cited_paths(text: str) -> list[str]:
    """Project paths named in backticks in a document."""
    paths = []
    for token in _BACKTICKED.findall(text):
        token = token.split("::", 1)[0].rstrip(".,;:")
        if token.startswith(_BUILD_OUTPUT):
            continue
        if token in _ROOT_FILES or (token.startswith(_TOP_LEVEL) and "*" not in token):
            paths.append(token)
    return paths


def feature_doc_findings(
    docs: Path = DOCS, root: Path = ROOT, registry: Path | None = None
) -> list[str]:
    registry = registry or docs / "feature-docs.toml"
    registry_name = f"docs/{registry.name}"
    if not registry.is_file():
        return [f"{registry_name} is missing."]
    data = tomllib.loads(registry.read_text(encoding="utf-8"))
    registered: dict[str, dict] = data.get("docs", {})
    exempt = set(data.get("exempt", []))
    findings = []

    on_disk = {path.name for path in docs.glob("*.md")}
    for name in sorted(on_disk - set(registered) - exempt):
        findings.append(f"docs/{name} is not registered in {registry_name}.")
    for name in sorted(set(registered) - on_disk):
        findings.append(f"{registry_name} registers docs/{name}, which does not exist.")

    for name in sorted(set(registered) & on_disk):
        text = (docs / name).read_text(encoding="utf-8")
        code = registered[name].get("code", [])
        if not code:
            findings.append(f"docs/{name} is registered with no code files.")
        for path in code:
            if not (root / path).exists():
                findings.append(f"docs/{name} is registered with {path}, which does not exist.")
        for path in cited_paths(text):
            if not (root / path).exists():
                findings.append(f"docs/{name} cites {path}, which does not exist.")
        if CLOSING_SECTION not in text:
            findings.append(f"docs/{name} has no '{CLOSING_SECTION}' section.")
    return findings
