# Proposal

## Why

The private GitHub repository has used up the free GitHub Actions minutes for the month,
so pull requests can no longer be checked on GitHub. A public repository gets GitHub's
standard machines for free, and also gets push protection and branch protection, which
free accounts only have on public repositories. Requirement 2.4 says the repository is
private, so going public needs its own change. The owner chose this route on 2026-12-15,
after a scan of everything GitHub would show.

## What Changes

- The project moves to a **new public repository**. The current private repository is
  renamed and kept, untouched, as the record of the earlier pull requests. A fresh start is
  needed because GitHub keeps each old pull request's original commits on its page, and
  nobody can rewrite those.
- Before the move, a copy of the history is rewritten:
  - every commit gets GitHub's private ("no-reply") email address instead of the owner's
    personal one;
  - the owner's five financial institutions become neutral labels (Bank A, Bank B, Bank C,
    Brokerage A, Brokerage B) in every version of every file.

  A trial run kept all 152 commits and left 0 institution names and 0 personal addresses,
  and only 4 files differed at the tip.
- The owner's scan of the history, the commit messages, and the issue and pull request text
  (counts only) found no account names, account-number endings, address, ZIP code, amounts
  or fund names. Fund symbols do appear: 8 of the owner's 82, all common index funds, in
  test data, documents and the price code. The owner decided to leave them.
- The open backlog issues are recreated in the new repository with the same numbers, so
  references such as #15 and #34 still point to the right issue. Issue #17's title loses its
  institution name.
- The new repository's settings turn on:
  - secret scanning with push protection;
  - branch protection on `main`, which requires a pull request and the three CI jobs;
  - approval before CI runs a stranger's pull request;
  - Dependabot alerts and private vulnerability reporting.

  The wiki is turned off.
- The owner turns on GitHub's email privacy settings. The project folder commits with the
  no-reply address and is switched to the new history, so no old commit can be pushed
  again.
- A tool the owner runs, `tools/real_data_scan.py`, is added: the scan above, kept for
  re-checks. It prints counts and places only.
- From now on, findings about the owner's real accounts are written with neutral labels
  ("Bank C gives about 2 months of history").
- **BREAKING (for links):**
  - Pull request numbers in the new repository start over. Links in old commit messages
    ("Merge pull request #36") point to closed placeholder issues in the new repository.
    The pull requests themselves stay in the private one.
  - Every commit id changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-privacy`:
  - 2.4 (the repository is private) is retired.
  - New requirements: no identifying values anywhere in the repository; no-reply addresses
    on every commit; push protection on GitHub; CI on GitHub's machines only; outside pull
    requests wait for the owner's approval.
- `project-standards`: 6.6 (changes arrive by pull request) is also enforced by GitHub's
  branch protection, not only by the hook on the owner's PC.

## Impact

- **GitHub:**
  - the private `household-app` is renamed `household-app-private`;
  - a new public `household-app` is created, with its settings, labels and the recreated
    issues;
  - the project board gets the new issues, and the old cards are archived.
- **Project files:**
  - `docs/privacy.md` and `docs/inspection-checklist.md`;
  - in every version, through the rewrite: `docs/connected-accounts.md` and the
    `2026-12-13-connected-accounts` archive (institution names replaced);
  - `tests/test_privacy.py` (two new tests);
  - `tools/real_data_scan.py` with its test, and `docs/feature-docs.toml`;
  - `openspec/retired-requirements.md`.
- **The owner's PC:** the project folder's git email setting, its remote and its local
  branches. Files ignored by git (`node_modules`, `.venv`, builds) are untouched.
- **No change to the app:** what it reads, stores, shows or sends stays the same.
- **CI:** this change's pull request is opened on the public repository, where CI is free.
  Until then, its checks run on the owner's PC.
