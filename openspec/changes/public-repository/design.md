# Design

## Context

See proposal.md for why. Today:

- **One private GitHub repository, `tgraham1212/household-app`.**
  - 152 commits on `main`, 15 branches, 37 issues and pull requests, of which 19 issues are
    open (all backlog, none with comments).
  - The project board ("Household App", project 1) holds a card for each issue.
- **What a scan of the whole history and every issue found.** The owner's
  `public_scan.py` printed counts only:
  - institution names in `docs/connected-accounts.md`, in the `connected-accounts` change
    (proposal, design and tasks, before and after archiving), and in issue #17's title and
    text;
  - 8 of the owner's 82 fund symbols, in test data, documents and the price code;
  - nothing else.
- **What every commit carries.** Commits carry the GitHub login as the name, and the
  owner's personal email address as author and committer (GitHub's own merge commits carry
  `noreply@github.com`).
- **What GitHub keeps.** It keeps each pull request's original commits under
  `refs/pull/<n>/head`. The repository owner cannot change or delete those refs, and they
  survive a force-push.
- **CI.** It checks out the latest commit only for the Checks and Window jobs, and the full
  history for the Secret scan job. No job uses a stored secret.

## Goals / Non-Goals

**Goals:**

- A public repository whose every reachable commit, commit message and issue holds none of
  the owner's identifying details or personal address (2.14, 2.15).
- Nothing becomes public until it has been checked. The new repository stays private
  until the scan of it comes back clean.
- Rules that keep it that way: push protection, branch protection, approval for strangers'
  CI runs, CI on GitHub's machines only, and neutral labels in writing.
- References that still work: issue numbers in documents, plans and the owner's notes.

**Non-Goals:**

- Changing the app. No requirement outside the repository's handling changes.
- Moving the old pull requests. They stay readable in the private repository.
- Removing the fund symbols (owner's decision, 2026-12-15).
- Making the private repository public later. It is kept as it is.

## Decisions

### 1. A new repository, not a rewrite in place

Rewriting the private repository's history and making it public would leave every old
commit reachable from its pull request pages (`refs/pull/<n>/head`), personal address
included. Only GitHub Support can clear those.

A new repository receives only the rewritten `main`. It has no pull requests, so it has no
such refs.

- *Rejected: rewrite in place and ask GitHub Support.* This depends on a third party and
  leaves a window where the old commits are public.
- *Rejected: a new repository with one squashed commit.* This loses the history the
  project's records cite ("task 2.5", the inspection rows' pull requests).

### 2. The private repository is renamed, and the public one keeps the name

The private repository becomes `household-app-private`, and the new one is
`household-app`.

- The project folder's remote address, the board and the owner's notes keep the name they
  use.
- GitHub's redirect from the old name ends when the new repository takes it, which is
  wanted: nothing should still lead to the private one by the old address.

### 3. The history is rewritten with `git filter-repo`

`git filter-repo` is git's recommended tool for rewriting history. It runs on a fresh
clone of `main` and this change's branch, with two inputs kept **outside the project
folder**:

- **An email map.** It replaces the personal address with the GitHub no-reply address
  (`<id>+tgraham1212@users.noreply.github.com`).
- **A replacement list.** It turns each institution's name, and its short forms, into its
  neutral label in every version of every file:
  - matching is case-sensitive and on whole words, longest form first;
  - colour names and HTML `td` tags are left alone (checked: the only upper-case
    two-letter match is in the one document).

The list itself names the institutions, so it must never be committed.

Commit messages are not rewritten. The scan found nothing in them.

**How the result is checked, before anything is pushed:**

1. **Same number of commits.**
2. **No identifying details left.** The real-data scan, run on the rewritten copy, finds 0
   institution names and 0 of the other kinds. A search of every file version finds 0
   copies of the personal address.
3. **Every commit carries a no-reply address**, as author and committer. 2.15's test, run in
   the copy, passes.
4. **Only the replacements differ at the tip.** Compared with the private `main`, the
   rewritten `main` differs in the files that named an institution, and only by the labels.

The neutral labels are not typed into the current files on this branch. The rewrite puts
them into every version, the current one included, so the branch never holds the names
and never needs to.

The trial run on 2026-12-15 kept all 152 commits, left 0 matches, changed 4 files at the
tip and left the icons unchanged.

### 4. This change's pull request is opened on the public repository

This change cannot land in the private repository first:

- the private repository has no CI minutes;
- 2.15's test fails on a history that still carries the personal address.

So the branch is rewritten together with `main` and opened as a pull request on the
public repository, where CI is free and the whole history carries no-reply addresses.

The checklist rows that record GitHub's settings and the first scans are added to the same
pull request before it merges. Between the moment the repository becomes public and the
merge, `main` still states requirement 2.4. This is accepted for that short time, because
the scan has already come back clean.

### 5. Issue numbers are kept by filling the gaps

Issues and pull requests share one number sequence. The new repository is filled in order
from 1 to the highest number used:

- an issue that is open in the private repository is recreated with its title, text and
  labels, after the same replacements;
- every other number becomes a closed placeholder issue, "Number N: kept in the private
  record".

Documents, plans, the board and the owner's notes cite #13, #15, #34 and so on, and these
then still mean the same thing. Old commit messages that cite a pull request ("Merge pull
request #36") lead to a placeholder rather than to an unrelated issue.

- *Rejected: renumber and edit every reference.* References in commit messages cannot be
  edited without a second rewrite, and the owner's notes would drift.

The ticket for this change is opened in the private repository and recreated, open, in the
public one. It closes there when the change is archived.

### 6. The scan becomes a project tool

`tools/real_data_scan.py` is `public_scan.py` made into a project tool:

- It reads the last-used profile with its password, like `tools/set_tiingo_key.py` asks
  for a key.
- `--repo <folder>` scans another clone, used for the rewritten copy.
- `--github <owner/name>` reads that repository's issues and pull requests, edit
  histories included, through `gh`.
- It prints counts, file names, and issue and pull request numbers only, never a value.
  This rule is enforced by its test, which plants invented values in a throwaway repository
  and checks that the output holds none of them.

It verifies 2.14's inspection row. It is re-run when a change records findings from real
accounts, and before any publication of this kind again.

### 7. Two new automated checks in `tests/test_privacy.py`

- **`test_commits_carry_no_reply_addresses` (2.15).** It reads the author and committer
  address of every commit reachable from `HEAD` and fails with a count when any is not a
  no-reply address.
  - On the owner's PC it sees the whole history.
  - In CI's Checks job it sees the commits that checkout fetched. For a pull request that
    is the test merge GitHub makes, so it checks what is about to land.
- **`test_ci_runs_on_github_hosted_machines` (2.17).** It reads every job's `runs-on` in
  `.github/workflows/` and fails, naming the job, when it is not an `ubuntu-`, `windows-`
  or `macos-` label.

### 8. GitHub settings are set through `gh` and recorded as inspections

Once public, through GitHub's REST API:

- secret scanning and push protection on (2.16);
- branch protection on `main`, which needs a pull request and the Checks, Window and
  Secret scan jobs green, with no approving review required, since the owner is the only
  reviewer (6.6);
- fork pull request runs need approval from all outside contributors (2.18);
- Dependabot alerts on, private vulnerability reporting on, wiki off.

Each is a row in `docs/inspection-checklist.md`, with the command that reads it back.

Two settings belong to the owner's GitHub account, not the repository: "Keep my email
addresses private" and "Block command line pushes that expose my email". The owner turns
them on, because the `gh` sign-in on this PC does not have the account permission (the
`user` scope).

### 9. The project folder is switched to the new history

The project folder must never push an old commit again. So, after the new repository has
`main`:

- the folder's own git email is set to the no-reply address;
- its `main` is moved to the new history;
- every other local branch is deleted (each is already in the private repository);
- the old references and their reflog entries are dropped, and git's garbage collection
  removes the old commits from the folder.

A check then confirms that `git log --all` shows only no-reply addresses. Files that git
ignores (`.venv`, `node_modules`, builds) are not touched.

## Risks / Trade-offs

- **[Something identifying the scan cannot see]** Transaction descriptions and merchant
  names are not searched (most are common names), and neither are pictures.
  - The project's rule has always been invented data in tests, mock-ups and screenshots.
  - The issues hold no attached pictures (scan: 0).
  - Each earlier change checked its own added text for real values.
- **[Public is permanent]** Once public, copies can be made by anyone (forks, archives,
  search engines), and making it private again does not recall them.
  - The new repository is created private, filled and scanned first. It becomes public
    only when the scan reports 0.
- **[The replacement or email-map file is committed by mistake]** Both are kept in the
  session's scratch folder, outside the project folder, and are deleted after the move.
  - The scan of the rewritten copy would also catch the institution names.
- **[GitHub's test merge commit carries another address]** If the first public CI run fails
  2.15's test on the commit GitHub makes for the run, the test checks the pull request's
  own commits (`HEAD^2` and its new ancestors) instead. Its requirement is unchanged.
- **[The public main briefly states 2.4]** From the moment the repository becomes public
  until this change's pull request merges, `main` still says the repository is private
  (decision 4). The scan of everything public has already reported 0, and the pull request
  is opened at once.
- **[The board's old cards]** These are archived, not deleted, so they can be restored.
  The new issues get new cards with the same Status.
- **[Commit ids change]** Nothing in the project cites a commit id (checked: 0 in
  documents and plans), and the secret scan has no allow-list file keyed by commit.

## Migration Plan

1. **On this branch, on the owner's PC:** the requirement and document changes, the two
   tests and the scan tool. Checks run on the PC. 2.15's test is expected to fail here,
   until the rewrite.
2. **The owner turns on the two email settings** on GitHub.
3. **The new history is made:**
   - a fresh clone of `main` and this branch, rewritten as in decision 3;
   - the four checks pass;
   - the real-data scan of the copy reports 0.
4. **The private repository is renamed** `household-app-private`.
5. **A new private `household-app` is created.** The rewritten `main` is pushed, the
   labels are made, and the issues are filled in as in decision 5.
6. **The owner runs the real-data scan** on the new repository and its issues, and it
   reports 0.
7. **The repository is made public**, and the settings of decision 8 are turned on.
8. **This change's branch is pushed and its pull request opened** on the public
   repository. CI runs, and the settings and scans are recorded in the checklist on the
   same branch. The owner merges.
9. **The project folder is switched over** (decision 9).
10. **This change is archived** in the public repository, which adds 2.4 to the retired
    list.

**Rollback:**

- *Before step 7.* Delete the new private repository and rename the old one back. Nothing
  was public, and the project folder has not been switched yet.
- *After step 7.* Make the repository private again. Copies made in the meantime cannot be
  recalled, which is why steps 4 to 6 must report 0 first.
