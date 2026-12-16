"""Look for the owner's real details anywhere a repository shows them (requirement 2.14).

Looks in:
  - every file version in the history of every branch and tag (local and remote),
  - every commit message,
  - the GitHub repository's issues and pull requests: titles, text, comments, review
    comments, and the earlier versions kept in their edit histories.

Looks for the profile's institution names (and their distinctive words, since a bank is
often written shorter than its full name), account names, account-number endings,
property names, streets, cities, ZIP codes and sent addresses, fund and stock names and
symbols, distinctive amounts, the profile's name, the git email and the Windows user
name. Transaction descriptions and merchants are not looked for: most are common names.
Fund symbols are reported but expected: the common index funds in the test data and
documents were left there on purpose (docs/privacy.md).

Prints counts, file names, and issue and pull request numbers only: never a value.
Reads the profile and changes nothing, in the profile, the repository or on GitHub.

Run from the project folder, with the app closed:

    uv run python -m tools.real_data_scan [--repo FOLDER] [--github OWNER/NAME | --no-github]
"""

import argparse
import getpass
import json
import os
import re
import sqlite3
import subprocess
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from tools.checks import ROOT

REFS = ["--branches", "--remotes", "--tags"]
LOCK_FILES = ("package-lock.json", "uv.lock", "Cargo.lock")
LARGEST_FILE = 5_000_000  # bytes; larger files are not read

# Words that name kinds of account, or this app, rather than anyone's own account.
GENERIC = set(
    """
    account accounts bank banking basic brokerage business card cash checking chk
    credit debit deposit education everyday high hsa individual interest investment
    ira joint loan market money mortgage my plus premier primary rewards roth rollover
    sav savings secondary share shares spending standard student total traditional
    trust visa mastercard yield 401k 403b 529 ugma utma sep simple the and of
    household home family personal main default app profile trial demo
    """.split()
)
# Words in institution names too common to look for on their own.
COMMON_IN_INSTITUTIONS = set(
    """
    credit union federal national financial investments investment services group
    company corp corporation inc llc fsb america american first united community
    savings trust capital mutual securities wealth management
    """.split()
)
AMOUNTS = (
    "SELECT current_minor FROM balances",
    "SELECT available_minor FROM balances",
    "SELECT statement_balance_minor FROM card_details",
    "SELECT next_payment_minor FROM loan_details",
    "SELECT original_minor FROM loan_details",
    "SELECT value_minor FROM home_estimates",
    "SELECT own_value_minor FROM properties",
)
KINDS = (
    "institution names",
    "account names",
    "property names and streets",
    "cities",
    "addresses sent for estimates",
    "fund and stock names",
    "profile name",
    "your git email",
    "your Windows user name",
    "account-number endings",
    "ZIP codes",
    "fund and stock symbols",
    "amounts",
)
_NUMBER = re.compile(r"(?<![\w,])(?<!\d\.)\d+(?:,\d{3})*(?:\.\d+)?(?!\w)(?!,\d)(?!\.\d)")


def distinctive(text: str) -> bool:
    words = re.findall(r"[a-z0-9]+", text.lower())
    letters = sum(len(w) for w in words if not w.isdigit())
    return letters >= 4 and any(w not in GENERIC for w in words)


def _pattern(values: set[str], before: str, after: str, flags: int = 0) -> re.Pattern | None:
    if not values:
        return None
    alternatives = "|".join(re.escape(v) for v in sorted(values, key=len, reverse=True))
    return re.compile(rf"{before}(?:{alternatives}){after}", flags)


# Whole words. Numbers also stand alone from a decimal point ("0.1234" holds no "1234"),
# but a full stop that ends a sentence does not hide one ("ending 1234.").
_WORD = (r"(?<!\w)", r"(?!\w)")
_STANDALONE = (r"(?<![\w,])(?<!\d\.)", r"(?![\w,])(?!\.\d)")


@dataclass
class Lookout:
    """What to look for, kept in memory only: the values are never printed."""

    words: dict[str, set[str]]
    exact: dict[str, set[str]]
    amounts: set[int]
    patterns: dict[str, re.Pattern] = field(init=False)
    amount_forms: set[str] = field(init=False)

    def __post_init__(self) -> None:
        self.patterns = {}
        for kind, values in self.words.items():
            if pattern := _pattern(values, *_WORD, re.IGNORECASE):
                self.patterns[kind] = pattern
        for kind, values in self.exact.items():
            if pattern := _pattern(values, *_STANDALONE):
                self.patterns[kind] = pattern
        # Short or round figures turn up everywhere by chance; only distinctive ones count.
        big = {a for a in self.amounts if len(str(a).strip("0")) >= 5}
        self.amounts = big
        self.amount_forms = (
            {str(a) for a in big}
            | {f"{a / 100:,.2f}" for a in big}
            | {f"{a / 100:.2f}" for a in big}
            | {f"{a // 100:,}" for a in big if a >= 100_000}
        )

    def counts(self) -> dict[str, int]:
        sizes = {kind: len(values) for kind, values in {**self.words, **self.exact}.items()}
        return {kind: sizes.get(kind, len(self.amounts)) for kind in KINDS}

    def found_in(self, text: str, skip_amounts: bool = False) -> dict[str, set[str]]:
        """Kind -> the distinct values found in the text."""
        hits = {}
        for kind, pattern in self.patterns.items():
            if values := {m.group(0).lower() for m in pattern.finditer(text)}:
                hits[kind] = values
        if not skip_amounts:
            numbers = {m.group(0) for m in _NUMBER.finditer(text)}
            if values := numbers & self.amount_forms:
                hits["amounts"] = values
        return hits


def lookout(db: sqlite3.Connection, profile_name: str, email: str, user: str) -> Lookout:
    """Everything to look for, read from an open profile."""

    def column(sql: str) -> set[str]:
        return {str(row[0]).strip() for row in db.execute(sql) if row[0]}

    words = {
        "institution names": column("SELECT institution FROM connections")
        | column("SELECT institution FROM accounts"),
        "account names": column("SELECT name FROM accounts")
        | column("SELECT official_name FROM accounts"),
        "property names and streets": column("SELECT name FROM properties")
        | column("SELECT street FROM properties"),
        "cities": column("SELECT city FROM properties"),
        "addresses sent for estimates": column("SELECT address FROM home_estimates"),
        "fund and stock names": column("SELECT name FROM securities"),
    }
    words = {kind: {v for v in values if distinctive(v)} for kind, values in words.items()}
    words["institution names"] |= {
        word
        for full in words["institution names"]
        for word in re.findall(r"[A-Za-z]{4,}", full)
        if word.lower() not in GENERIC | COMMON_IN_INSTITUTIONS
    }
    words["profile name"] = {profile_name} if distinctive(profile_name) else set()
    words["your git email"] = {email} if email else set()
    words["your Windows user name"] = {user} if len(user) >= 4 else set()
    exact = {
        "account-number endings": {
            m for m in column("SELECT mask FROM accounts") if len(m) >= 4
        },
        "ZIP codes": column("SELECT zip FROM properties"),
        "fund and stock symbols": {
            t for t in column("SELECT ticker FROM securities") if len(t) >= 3
        },
    }
    amounts = {abs(int(row[0])) for sql in AMOUNTS for row in db.execute(sql) if row[0]}
    return Lookout(words, exact, amounts)


Results = dict[str, dict[str, set[str]]]  # kind -> place -> distinct values


def _git(repo: Path, *args: str, stdin: str | None = None) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=True,
    ).stdout


def scan_history(repo: Path, look: Lookout, results: Results) -> tuple[int, int]:
    """Every file version on every branch and tag. Returns (versions read, versions)."""
    current = {line.split()[2] for line in _git(repo, "ls-tree", "-r", "HEAD").splitlines()}
    paths: dict[str, str] = {}
    for line in _git(repo, "rev-list", "--objects", *REFS).splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2:
            paths.setdefault(parts[0], parts[1])
    checked = _git(
        repo,
        "cat-file",
        "--batch-check=%(objectname) %(objecttype) %(objectsize)",
        stdin="\n".join(paths) + "\n",
    ).splitlines()
    blobs = [
        parts[0]
        for parts in (line.split() for line in checked)
        if parts[1:2] == ["blob"] and int(parts[2]) <= LARGEST_FILE
    ]
    reader = subprocess.Popen(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )

    def feed() -> None:
        # Fed from its own thread: git's output is read while the ids still go in.
        reader.stdin.write(("\n".join(blobs) + "\n").encode())
        reader.stdin.close()

    threading.Thread(target=feed, daemon=True).start()
    read = 0
    for _ in blobs:
        header = reader.stdout.readline().split()
        data = reader.stdout.read(int(header[2]))
        reader.stdout.read(1)
        if b"\0" in data[:8000]:
            continue
        read += 1
        sha = header[0].decode()
        path = paths[sha]
        where = "now" if sha in current else "history only"
        text = data.decode("utf-8", errors="ignore")
        for kind, values in look.found_in(text, path.endswith(LOCK_FILES)).items():
            results[kind][f"{path} ({where})"] |= values
    reader.wait()
    return read, len(blobs)


def scan_commits(repo: Path, look: Lookout, email: str, results: Results) -> tuple[int, int]:
    """Commit messages. Returns (commits, commits with the git email on them)."""
    log = _git(repo, "log", *REFS, "--format=%ae%x00%ce%x00%B%x01")
    commits = [entry.strip("\n").split("\x00") for entry in log.split("\x01") if entry.strip()]
    with_email = 0
    for author, committer, message in commits:
        if email and email.lower() in (author.lower(), committer.lower()):
            with_email += 1
        for kind, values in look.found_in(message).items():
            results[kind]["commit messages"] |= values
    return len(commits), with_email


GITHUB_QUERY = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    issues(first: 100) { totalCount nodes { number title body
      userContentEdits(first: 30) { nodes { diff } }
      comments(first: 60) { nodes { body userContentEdits(first: 10) { nodes { diff } } } } } }
    pullRequests(first: 100) { totalCount nodes { number title body
      userContentEdits(first: 30) { nodes { diff } }
      comments(first: 60) { nodes { body userContentEdits(first: 10) { nodes { diff } } } }
      reviews(first: 30) { nodes { body comments(first: 30) { nodes { body } } } } } }
  }
}
"""


def scan_github(repository: dict, look: Lookout, results: Results) -> list[str]:
    """Issue and pull request text from a GraphQL answer. Returns lines to print."""
    lines = []
    attachments = 0
    for group, label in (("issues", "issue"), ("pullRequests", "pull request")):
        nodes = repository[group]["nodes"]
        if repository[group]["totalCount"] > len(nodes):
            total = repository[group]["totalCount"]
            lines.append(f"NOTE: only the first {len(nodes)} of {total} {group} were read")
        for node in nodes:
            texts = {
                "title": [node["title"] or ""],
                "text": [node["body"] or ""],
                "edit history": [e["diff"] or "" for e in node["userContentEdits"]["nodes"]],
                "comments": [],
            }
            for comment in node["comments"]["nodes"]:
                texts["comments"].append(comment["body"] or "")
                texts["edit history"] += [
                    e["diff"] or "" for e in comment["userContentEdits"]["nodes"]
                ]
            for review in node.get("reviews", {"nodes": []})["nodes"]:
                texts["comments"].append(review["body"] or "")
                texts["comments"] += [c["body"] or "" for c in review["comments"]["nodes"]]
            for part, bodies in texts.items():
                joined = "\n".join(bodies)
                attachments += len(re.findall(r"user-attachments|user-images", joined))
                for kind, values in look.found_in(joined).items():
                    results[kind][f"{label} #{node['number']} {part}"] |= values
    lines.append(
        f"GitHub: {len(repository['issues']['nodes'])} issues and"
        f" {len(repository['pullRequests']['nodes'])} pull requests read;"
        f" attached pictures or files: {attachments} (not read: check them by eye)"
    )
    return lines


def report(results: Results) -> list[str]:
    lines = ["Found (number of different values found in each place):"]
    if not any(results.values()):
        lines.append("  nothing")
    for kind in KINDS:
        places = results.get(kind)
        if not places:
            continue
        total = len(set().union(*places.values()))
        lines.append(f"  {kind}: {total} different values, in {len(places)} places")
        lines += [f"    {place}: {len(places[place])}" for place in sorted(places)]
    return lines


def scan(repo: Path, look: Lookout, email: str, github: dict | None) -> list[str]:
    """The whole report, as lines to print."""
    results: Results = defaultdict(lambda: defaultdict(set))
    lines = ["Looking for:"]
    lines += [f"  {kind}: {count}" for kind, count in look.counts().items()]
    read, versions = scan_history(repo, look, results)
    commits, with_email = scan_commits(repo, look, email, results)
    lines += [
        "",
        f"File versions read: {read} (from {versions} in the history)",
        f"Commits: {commits}; with your git email as author or committer: {with_email}",
    ]
    if github is not None:
        lines += scan_github(github, look, results)
    return [*lines, "", *report(results)]


def _github(repo: Path, name: str | None) -> dict:
    if not name:
        name = subprocess.run(
            ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    owner, short = name.split("/")
    answer = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={GITHUB_QUERY}",
         "-F", f"owner={owner}", "-F", f"name={short}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    return json.loads(answer)["data"]["repository"]


def main(argv: list[str] | None = None) -> None:
    from household.profiles import ProfileStore

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, default=ROOT, help="the repository to scan")
    parser.add_argument("--github", help="OWNER/NAME of the GitHub repository to read")
    parser.add_argument("--no-github", action="store_true", help="skip issues and PRs")
    args = parser.parse_args(argv)

    store = ProfileStore()
    name = store.last_used()
    print("Profile: the one used last")
    profile = store.open(name, getpass.getpass("Password (not shown): "))
    try:
        email = _git(args.repo, "config", "user.email").strip()
    except subprocess.CalledProcessError:  # no email set
        email = ""
    with profile.read() as db:
        look = lookout(db, name, email, os.environ.get("USERNAME", ""))
    github = None
    if not args.no_github:
        try:
            github = _github(args.repo, args.github)
        except (subprocess.CalledProcessError, KeyError, ValueError):
            print("GitHub text NOT read; run 'gh auth status' and try again")
    print()
    print("\n".join(scan(args.repo, look, email, github)))
    print()
    print("Done. Paste everything above; it holds no values.")


if __name__ == "__main__":
    main()
