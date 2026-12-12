"""Check that the screen gets its data from the engine alone (requirement 5.5)."""

from __future__ import annotations

import re
from pathlib import Path

from tools.checks import UI_SRC, relative

CLIENT = "api/client.ts"
# Ways a screen file could reach the network on its own.
_NETWORK_USE = re.compile(
    r"\b(fetch\s*\(|XMLHttpRequest|WebSocket|EventSource|sendBeacon|axios|import\s*\(\s*['\"]https?:)"
)
_ABSOLUTE_URL = re.compile(r"https?://")


def _lines(path: Path):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.lstrip().startswith("//"):
            yield number, line


def single_client_findings(ui_src: Path = UI_SRC) -> list[str]:
    findings = []
    client = ui_src / CLIENT
    if not client.is_file():
        return [f"{relative(client)} is missing."]
    for path in sorted(p for p in ui_src.rglob("*") if p.suffix in {".ts", ".tsx"}):
        is_client = path == client
        for number, line in _lines(path):
            if not is_client and _NETWORK_USE.search(line):
                findings.append(
                    f"{relative(path)}:{number}: makes its own network request. "
                    f"Screen files get data through {CLIENT} only."
                )
            if is_client and _ABSOLUTE_URL.search(line):
                findings.append(
                    f"{relative(path)}:{number}: names an absolute address. "
                    "The client talks to the engine through relative /api/ paths only."
                )
    client_text = client.read_text(encoding="utf-8")
    if "fetch(`/api/" not in client_text:
        findings.append(f"{relative(client)} must send its requests to /api/ paths.")
    return findings


# -- requirement 5.7: fonts, styles, scripts and images come from the app itself ----

_OUTSIDE = r"(?:https?:)?//"
# In a stylesheet: url(https://...) or @import "https://...".
_CSS_OUTSIDE = re.compile(
    rf"url\(\s*[\"']?{_OUTSIDE}|@import\s+(?:url\(\s*)?[\"']?{_OUTSIDE}", re.IGNORECASE
)
# In a page or drawing: src="https://..." or href="https://...".
_MARKUP_OUTSIDE = re.compile(rf"\b(?:src|href|srcset)\s*=\s*[\"']?{_OUTSIDE}", re.IGNORECASE)


def _resource_files(ui_root: Path) -> list[tuple[Path, re.Pattern]]:
    """The screen's stylesheets, pages, drawings and style guide settings, with what to look for."""
    files: list[tuple[Path, re.Pattern]] = []
    for folder in ("src", "dist"):  # dist is the built screen, when it has been built
        files += [(p, _CSS_OUTSIDE) for p in sorted((ui_root / folder).rglob("*.css"))]
    files += [(p, _MARKUP_OUTSIDE) for p in sorted(ui_root.glob("*.html"))]
    files += [(p, _MARKUP_OUTSIDE) for p in sorted((ui_root / "dist").glob("*.html"))]
    files += [(p, _MARKUP_OUTSIDE) for p in sorted((ui_root / "public").rglob("*.svg"))]
    for path in sorted((ui_root / ".storybook").glob("*")):
        if path.suffix == ".css":
            files.append((path, _CSS_OUTSIDE))
        elif path.suffix == ".html":
            files.append((path, _MARKUP_OUTSIDE))
        elif path.suffix in {".ts", ".tsx"}:
            files.append((path, _ABSOLUTE_URL))
    return files


def outside_resource_findings(ui_root: Path = UI_SRC.parent) -> list[str]:
    findings = []
    for path, pattern in _resource_files(ui_root):
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                findings.append(
                    f"{relative(path)}:{number}: names an outside address. The screen loads its "
                    "fonts, stylesheets, scripts and images from the app's own files only."
                )
    return findings
