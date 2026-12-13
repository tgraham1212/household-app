"""Checks behind the visual style (requirements 7.1, 7.14 and 7.16).

The colour arithmetic (contrast, colour blindness) is checked by the screen's
own tests in ui/src/tokens/tokens.test.ts. These checks read the screen's
files and settings. See docs/style-guide.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from tools.checks import UI_SRC, relative

TOKENS_DIR = "tokens"
COMPONENT_DIRS = ("components", "charts")
# Whole screens: each file named for a screen has an entry too. Other files in the
# folder are parts the screens share.
SCREENS_DIR = "screens"
SCREEN_FILES = "*Screen.tsx"

_HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
_FUNCTION = re.compile(r"\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(")
_NAMES = (
    "white|black|red|green|blue|yellow|orange|purple|gray|grey|pink|brown|cyan|magenta|"
    "silver|gold|navy|teal|maroon|olive|lime|aqua|fuchsia|indigo|violet|beige|ivory|tan"
)
# A named colour as a stylesheet value, for example "border: 1px solid red".
_NAMED_IN_CSS = re.compile(rf":[^;{{]*?\b({_NAMES})\b(?!-)")
# A named colour given to a colour property in screen code, for example fill="white".
_NAMED_IN_CODE = re.compile(
    r"\b(?:fill|stroke|color|background|backgroundColor|borderColor|outlineColor|stopColor)"
    rf"\s*[:=]\s*\{{?\s*[\"']({_NAMES})[\"']"
)


def _code_lines(path: Path):
    """Lines of a file with their numbers, leaving out comment lines."""
    in_block = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if in_block:
            in_block = "*/" not in stripped
            continue
        if stripped.startswith("/*"):
            in_block = "*/" not in stripped
            continue
        if stripped.startswith(("//", "*")):
            continue
        yield number, line


def colour_findings(ui_src: Path = UI_SRC) -> list[str]:
    """Colour values written outside the token list (requirement 7.1)."""
    findings = []
    tokens = ui_src / TOKENS_DIR
    files = sorted(p for p in ui_src.rglob("*") if p.suffix in {".ts", ".tsx", ".css"})
    for path in files:
        if tokens in path.parents:
            continue
        named = _NAMED_IN_CSS if path.suffix == ".css" else _NAMED_IN_CODE
        for number, line in _code_lines(path):
            found = _HEX.search(line) or _FUNCTION.search(line)
            stated = found.group(0) if found else None
            if stated is None:
                name = named.search(line)
                stated = name.group(1) if name else None
            if stated is not None:
                findings.append(
                    f"{relative(path)}:{number}: states a colour directly ({stated.rstrip('(')}). "
                    "Screen files take every colour from the tokens, as var(--color-...)."
                )
    return findings


def catalogue_entry_findings(ui_src: Path = UI_SRC) -> list[str]:
    """Components and screens with no entry in the living style guide (requirement 7.14)."""
    findings = []
    parts = [(folder, "*.tsx") for folder in COMPONENT_DIRS] + [(SCREENS_DIR, SCREEN_FILES)]
    for folder, pattern in parts:
        for path in sorted((ui_src / folder).glob(pattern)):
            if path.name.endswith((".stories.tsx", ".test.tsx")):
                continue
            entry = path.with_name(f"{path.stem}.stories.tsx")
            if not entry.is_file():
                findings.append(
                    f"{relative(path)} has no entry in the living style guide. "
                    f"Add {entry.name} beside it."
                )
    return findings


def catalogue_local_findings(ui_root: Path = UI_SRC.parent) -> list[str]:
    """Settings that would let the style guide leave this PC (requirement 7.16)."""
    findings = []
    package = ui_root / "package.json"
    scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts", {})
    command = scripts.get("storybook", "")
    if not command:
        findings.append(f"{relative(package)} has no storybook command.")
    elif not re.search(r"(?:--host|-h)[ =]127\.0\.0\.1(?:\s|$)", command):
        findings.append(
            f"{relative(package)}: the storybook command must name its address "
            "with --host 127.0.0.1."
        )
    settings = ui_root / ".storybook" / "main.ts"
    if not settings.is_file():
        findings.append(f"{relative(settings)} is missing.")
    elif not re.search(r"\bdisableTelemetry\s*:\s*true\b", settings.read_text(encoding="utf-8")):
        findings.append(
            f"{relative(settings)} must switch usage reporting off with "
            "core.disableTelemetry: true."
        )
    return findings
