"""Requirement 2.14's scan tool: it finds planted details and never prints one.

Built on the demo profile's invented details, planted in a throwaway repository and in an
invented GitHub answer, so the test reads no real profile and makes no call to GitHub.
"""

import os
import subprocess

from household import demo

from tools import real_data_scan as tool

ADDRESS = "12345+someone@users.noreply.github.com"


def _commit(repo, files: dict[str, str], message: str) -> None:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Someone",
        "GIT_AUTHOR_EMAIL": ADDRESS,
        "GIT_COMMITTER_NAME": "Someone",
        "GIT_COMMITTER_EMAIL": ADDRESS,
    }
    for name, text in files.items():
        (repo / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True, env=env)
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-q", "--no-verify", "-m", message],
        check=True,
        env=env,
    )


def _issue(number: int, title: str) -> dict:
    return {
        "number": number,
        "title": title,
        "body": "",
        "userContentEdits": {"nodes": []},
        "comments": {"nodes": []},
    }


def test_scan_reports_counts_and_places_only(store, tmp_path):
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as db:
        look = tool.lookout(db, demo.DEMO_NAME, "someone@example.com", "someone")
    institution = sorted(look.words["institution names"], key=len)[-1]
    ending = sorted(look.exact["account-number endings"])[0]
    amount = sorted(look.amounts)[0]
    planted = [institution, ending, f"{amount / 100:,.2f}", str(amount)]
    assert look.words["profile name"] == set(), "the demo's name is a common word"

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _commit(repo, {"notes.md": f"Read from {institution}, account ending {ending}.\n"}, "Notes")
    _commit(
        repo,
        {
            "notes.md": f"Read from {institution}.\n",
            "other.md": f"A balance of {amount / 100:,.2f}, then {amount}.\n",
        },
        f"More about {institution}",
    )
    github = {
        "issues": {"totalCount": 1, "nodes": [_issue(3, f"Account ending {ending}")]},
        "pullRequests": {"totalCount": 0, "nodes": []},
    }

    lines = tool.scan(repo, look, "someone@example.com", github)
    output = "\n".join(lines)

    assert "Commits: 2; with your git email as author or committer: 0" in output
    assert "institution names: 1 different values, in 3 places" in output
    assert "    notes.md (history only): 1" in output
    assert "    notes.md (now): 1" in output
    assert "    commit messages: 1" in output
    assert "account-number endings: 1 different values, in 2 places" in output
    assert "    issue #3 title: 1" in output
    # One amount written two ways (dollars, and cents as stored) counts twice.
    assert "amounts: 2 different values, in 1 places" in output
    assert "    other.md (now): 2" in output
    for value in planted:
        assert value.lower() not in output.lower(), "a planted value was printed"


def test_a_clean_repository_reports_nothing(store, tmp_path):
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as db:
        look = tool.lookout(db, demo.DEMO_NAME, "", "")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    _commit(tmp_path, {"readme.md": "Bank A gives about 2 months of history.\n"}, "Readme")
    lines = tool.scan(tmp_path, look, "", github=None)
    assert lines[-1] == "  nothing"
