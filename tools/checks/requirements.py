"""Checks that requirements follow the project's format (requirements 6.1, 6.2).

The format is described in docs/requirements.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from tools.checks import DOCS, OPENSPEC, ROOT, relative

_HEADING = re.compile(r"^### Requirement:\s*(.*)$")
_ID = re.compile(r"^(\d+(?:\.\d+)*)\s+\S")
_FIELD = re.compile(r"^\*\*([A-Za-z ]+):\*\*\s*(.*)$")
_TEST = re.compile(r"`([^`:]+)::([^`]+)`")
_QUOTED = re.compile(r'"([^"]+)"')
_METHODS = ("Test", "Analysis", "Inspection", "Demonstration", "Gap")


@dataclass
class Requirement:
    source: str
    heading: str
    ident: str | None
    statement: str
    fields: dict[str, str] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return f"{self.source}: requirement '{self.heading}'"


def parse(text: str, source: str, delta: bool, wanted: str = "ADDED") -> list[Requirement]:
    """Requirements in a spec. In a delta spec only those of the `wanted` section are taken:
    the ADDED ones, which are new, or the MODIFIED ones, which stand in for main ones."""
    found: list[Requirement] = []
    current: Requirement | None = None
    section = ""
    in_description = False
    for line in text.splitlines():
        if line.startswith("## "):
            section, current = line[3:].strip(), None
            continue
        heading = _HEADING.match(line)
        if heading:
            current = None
            if not delta or section.startswith(wanted):
                title = heading.group(1).strip()
                ident = _ID.match(title)
                current = Requirement(source, title, ident.group(1) if ident else None, "")
                found.append(current)
                in_description = True
            continue
        if current is None:
            continue
        if line.startswith("####"):
            in_description = False
        if not in_description:
            continue
        labelled = _FIELD.match(line)
        if labelled:
            current.fields[labelled.group(1)] = labelled.group(2).strip()
        elif line.strip():
            current.statement += " " + line.strip()
    return found


def spec_files(openspec: Path = OPENSPEC) -> list[tuple[Path, bool]]:
    """(path, is_delta) for the main specs and the specs of changes in progress."""
    files = [(path, False) for path in sorted((openspec / "specs").rglob("spec.md"))]
    for path in sorted((openspec / "changes").glob("*/specs/**/spec.md")):
        if "archive" not in path.relative_to(openspec).parts:
            files.append((path, True))
    return files


def load(openspec: Path = OPENSPEC) -> list[Requirement]:
    """Every requirement, with a change in progress's MODIFIED ones in place of the main ones.

    A change that rewords a requirement is checked in its new wording, which is what its
    tests are written to; the main spec takes that wording when the change is archived.
    """
    requirements: list[Requirement] = []
    modified: dict[str | None, Requirement] = {}
    for path, delta in spec_files(openspec):
        text = path.read_text(encoding="utf-8")
        requirements += parse(text, relative(path), delta)
        if delta:
            modified.update((r.ident, r) for r in parse(text, relative(path), delta, "MODIFIED"))
    replaced = [modified.pop(r.ident, r) for r in requirements]
    # A MODIFIED requirement with no main one is still checked, and reported if it is wrong.
    return replaced + list(modified.values())


def _test_exists(root: Path, file: str, name: str) -> bool:
    path = root / file
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        return re.search(rf"^def {re.escape(name)}\(", text, re.MULTILINE) is not None
    return f'"{name}"' in text or f"'{name}'" in text


def format_findings(
    requirements: list[Requirement],
    root: Path = ROOT,
    checklist: Path = DOCS / "inspection-checklist.md",
    check_tests_exist: bool = True,
) -> list[str]:
    findings = []
    known = {r.ident for r in requirements if r.ident}
    checklist_text = checklist.read_text(encoding="utf-8") if checklist.is_file() else ""

    for requirement in requirements:
        label = requirement.label
        if requirement.ident is None:
            findings.append(f"{label} has no number at the start of its heading.")
            continue

        count = len(re.findall(r"\bSHALL\b", requirement.statement))
        if count != 1:
            findings.append(f"{label} has {count} SHALL in its statement; it needs exactly 1.")
        if re.search(r"\bSHALL NOT\b", requirement.statement):
            findings.append(f"{label} uses SHALL NOT; state what the app does instead.")

        top_level = "." not in requirement.ident
        traces = requirement.fields.get("Traces to")
        if not top_level:
            parents = [p.strip() for p in (traces or "").split(",") if p.strip()]
            primary = requirement.ident.rsplit(".", 1)[0]
            if not parents:
                findings.append(f"{label} has no **Traces to:** line.")
            else:
                if parents[0] != primary:
                    findings.append(
                        f"{label} must list its primary parent {primary} first in **Traces to:**."
                    )
                for parent in parents:
                    if parent not in known:
                        findings.append(f"{label} traces to {parent}, which does not exist.")

        verified = requirement.fields.get("Verified by")
        if not verified:
            findings.append(f"{label} has no **Verified by:** line.")
            continue
        method = verified.split(":", 1)[0].strip()
        if method not in _METHODS:
            findings.append(
                f"{label} has an unknown verification method '{method}'; "
                f"use one of {', '.join(_METHODS)}."
            )
        elif method == "Test":
            named = _TEST.findall(verified)
            if not named:
                findings.append(f"{label} names no test as `path::name`.")
            for file, name in named:
                if check_tests_exist and not _test_exists(root, file, name):
                    findings.append(f"{label} names the test {file}::{name}, which does not exist.")
        elif method == "Inspection":
            rows = _QUOTED.findall(verified)
            if not rows:
                findings.append(f'{label} names no inspection row in "quotes".')
            for row in rows:
                if f"| {row} |" not in checklist_text:
                    findings.append(
                        f"{label} names the inspection row '{row}', which is not in "
                        f"{relative(checklist)}."
                    )
        elif method == "Gap" and "TBR" not in requirement.fields:
            findings.append(
                f"{label} has a verification Gap and needs a **TBR:** line with a date."
            )
    return findings


def retired_ids(path: Path = OPENSPEC / "retired-requirements.md") -> set[str]:
    if not path.is_file():
        return set()
    return set(re.findall(r"^\|\s*(\d+(?:\.\d+)*)\s*\|", path.read_text(encoding="utf-8"), re.M))


def id_findings(requirements: list[Requirement], retired: set[str]) -> list[str]:
    findings = []
    seen: dict[str, Requirement] = {}
    for requirement in requirements:
        if requirement.ident is None:
            continue
        if requirement.ident in seen:
            findings.append(
                f"Number {requirement.ident} is used twice: {seen[requirement.ident].label} "
                f"and {requirement.label}."
            )
        seen[requirement.ident] = requirement
        if requirement.ident in retired:
            findings.append(f"{requirement.label} reuses the retired number {requirement.ident}.")
    return findings
