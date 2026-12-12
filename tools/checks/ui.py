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
