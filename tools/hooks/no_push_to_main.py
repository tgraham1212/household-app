"""Refuse a push straight to the main branch (requirement 6.6).

Changes reach main through a pull request whose checks have passed. The one
exception is the first push, which creates main on GitHub.

pre-commit runs this before every push and tells it, through the
environment, which branch is being pushed to and on which remote.
"""

from __future__ import annotations

import os
import subprocess
import sys

PROTECTED = "refs/heads/main"


def remote_has_main(remote: str) -> bool:
    result = subprocess.run(
        ["git", "ls-remote", "--exit-code", "--heads", remote, "main"],
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


def decide(remote_branch: str | None, main_exists_on_remote: bool) -> str | None:
    """The refusal message, or None when the push may go ahead."""
    if remote_branch != PROTECTED or not main_exists_on_remote:
        return None
    return (
        "Push refused: changes do not go straight to main.\n"
        "Put the work on a branch and open a pull request instead:\n"
        "    git switch -c my-change\n"
        "    git push -u origin my-change\n"
        "    gh pr create"
    )


def main() -> int:
    branch = os.environ.get("PRE_COMMIT_REMOTE_BRANCH")
    remote = os.environ.get("PRE_COMMIT_REMOTE_NAME", "origin")
    message = decide(branch, branch == PROTECTED and remote_has_main(remote))
    if message:
        print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
