"""Checks on the repository itself (requirements 2.15 and 2.17).

- Every commit carries a GitHub no-reply address as author and committer, since a
  commit's address is public on a public repository.
- Every CI job runs on a machine GitHub provides, since a stranger's pull request can
  start CI and a machine of the owner's would run that code beside the owner's data.

Findings never repeat an email address: a count is enough to act on.
"""

import re
import subprocess
from pathlib import Path

from tools.checks import ROOT, relative

WORKFLOWS = ROOT / ".github" / "workflows"

_GITHUB_MACHINE = re.compile(r"(ubuntu|windows|macos)-[\w.]+")
_JOB = re.compile(r"^  ([\w-]+):\s*(#.*)?$")
_RUNS_ON = re.compile(r"^\s+runs-on:\s*(.*?)\s*(#.*)?$")


def is_no_reply(address: str) -> bool:
    address = address.strip().lower()
    return address == "noreply@github.com" or address.endswith("@users.noreply.github.com")


def commit_address_findings(repo: Path = ROOT, revision: str = "HEAD") -> list[str]:
    """One finding when any commit reachable from the revision carries another address."""
    done = subprocess.run(
        ["git", "-C", str(repo), "log", "--format=%ae%x00%ce", revision],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    commits = [line.split("\x00") for line in done.stdout.splitlines() if line]
    other = sum(1 for addresses in commits if not all(map(is_no_reply, addresses)))
    if not other:
        return []
    return [
        f"{other} of {len(commits)} commits carry an author or committer address that is"
        " not a GitHub no-reply address."
    ]


def runs_on_findings(folder: Path = WORKFLOWS) -> list[str]:
    """A finding for each CI job that names a machine GitHub does not provide."""
    findings = []
    for path in sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")]):
        in_jobs = False
        machines: dict[str, str | None] = {}
        job = None
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line.startswith(" "):
                in_jobs = line.rstrip().startswith("jobs:")
                job = None
                continue
            if not in_jobs:
                continue
            if match := _JOB.match(line):
                job = match.group(1)
                machines[job] = None
            elif job and (match := _RUNS_ON.match(line)):
                machines[job] = match.group(1).strip("'\"")
        for name, machine in machines.items():
            if machine is None:
                findings.append(f"{relative(path)}: job '{name}' names no machine (runs-on).")
            elif not _GITHUB_MACHINE.fullmatch(machine):
                findings.append(
                    f"{relative(path)}: job '{name}' runs on '{machine}', which is not a"
                    " machine GitHub provides."
                )
    return findings
