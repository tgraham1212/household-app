# Tasks

The institution names, the replacement list and the email map never appear in these tasks,
in any project file, or in any issue or pull request (design decision 3). The two input
files live in the session's scratch folder only.

## 1. Ticket and branch

- [x] 1.1 Open the ticket "Move to a public repository" in the private repository, with its card In progress on the board, and commit this change's planning files on the branch `public-repository` (from `main` after pull request 37 merges); verify `openspec validate public-repository --strict` passes and `git log origin/main..HEAD` lists only this change's commits

## 2. Privacy documents and checks

- [x] 2.1 Add `tests/test_privacy.py::test_ci_runs_on_github_hosted_machines` (requirement 2.17, both scenarios, including a planted `self-hosted` job read from a throwaway workflow file); verify `uv run pytest tests/test_privacy.py -k github_hosted` passes on the current `.github/workflows/ci.yml`
- [x] 2.2 Add `tests/test_privacy.py::test_commits_carry_no_reply_addresses` (requirement 2.15: every commit reachable from `HEAD`; on failure, the number of commits and never the address), with a throwaway repository holding one commit by `someone@example.com` for the failing scenario; verify that scenario passes, and record that the history scenario fails here as expected until task 4.4 (design, migration step 1)
- [x] 2.3 Rewrite `docs/privacy.md`:
  - safeguard 5 becomes "nothing identifying is in the repository, checked by a scan of the whole history and every issue" (2.14, 2.15);
  - new rows for push protection (2.16), CI on GitHub's machines (2.17) and approval for outside pull requests (2.18);
  - the "Limits" paragraph on public-only GitHub features becomes what the public repository now has;
  - "If a secret is ever committed" says the repository is public;
  - a new section, "Writing about your real accounts", covers neutral labels (Bank A, Brokerage A) and where the scan tool is.

  Verify `uv run pytest tests/test_feature_docs.py` passes and the safeguards table lists every requirement numbered 2.x in the specs as changed.
- [x] 2.4 Add the inspection rows "Real data in the repository" (2.14), "GitHub push protection" (2.16), "Outside pull requests wait for approval" (2.18) and "Branch protection on main" (6.6) to `docs/inspection-checklist.md`, each with its read-back command and "Not yet checked: after the move (task 5.x)". Mark the row "GitHub repository visibility" as covering retired requirement 2.4, to be removed at archive. Verify `uv run pytest tests/test_requirements.py` passes

## 3. The scan tool

- [x] 3.1 Write `tools/real_data_scan.py` from the session's `public_scan.py` (design decision 6):
  - `--repo <folder>` and `--github <owner/name>`;
  - every file version on every branch and tag, commit messages, and issue and pull request text with edit histories;
  - counts, file names and numbers only.

  Add `tests/test_real_data_scan.py`, which builds an invented profile and a throwaway repository with one planted institution name, one account-number ending and one amount (current and history-only), and checks the counts and places reported and that none of the planted values appears in the output. Register the tool in `docs/privacy.md` and `docs/feature-docs.toml`. Verify `uv run pytest tests/test_real_data_scan.py tests/test_feature_docs.py` passes, with 0 calls to GitHub in the test.
- [x] 3.2 Run the full set of checks on the PC (ruff, `npm test`, screen build, style guide build, `cargo fmt`, `cargo clippy`, `cargo test`, `uv run pytest` with the window tests, pre-commit), and commit; verify every check passes except the history scenario of 2.2, as expected

## 4. The rewritten history

- [x] 4.1 Owner: turn on "Keep my email addresses private" and "Block command line pushes that expose my email" in GitHub's email settings; verify the owner confirms both
- [x] 4.2 Make a fresh clone of `main` and `public-repository` in the scratch folder, and run `git filter-repo` with the email map and the replacement list (design decision 3); verify the commit count on each branch is unchanged
- [x] 4.3 Check the copy:
  - every file version holds 0 institution names and 0 copies of the personal address;
  - every commit's author and committer address is a no-reply address;
  - at the tip, the rewritten `main` differs from the private `main` only by the labels, in the files that named an institution;
  - the icons are unchanged.

  Verify all four checks report as stated.
- [x] 4.4 Run `uv run pytest tests/test_privacy.py tests/test_requirements.py` in the copy, and have the owner run `tools/real_data_scan.py --repo <copy>` from it; verify 2.15's test passes and the scan reports 0 for every kind but fund symbols

## 5. The new repository

- [x] 5.1 Rename the private repository to `household-app-private`, and create a new private `tgraham1212/household-app` with the wiki turned off; verify `gh repo view` reports both, and the new one has 0 commits
- [x] 5.2 Push the rewritten `main` (not the branch yet); make the labels `backlog`, `bug` and `enhancement`; fill issue numbers 1 to the ticket's number in order, recreating each open issue with its title, text and labels after the replacements and making every other number a closed placeholder (design decision 5); add the new issues to the board with their old Status and archive the old cards; verify each recreated issue has its old number and title (issue #17's without the institution name) and the board shows each once
- [x] 5.3 Owner: run `tools/real_data_scan.py --github tgraham1212/household-app` against the new, still private, repository; verify it reports 0 for every kind but fund symbols, then record it in the "Real data in the repository" row
- [ ] 5.4 Make the repository public, then turn on, through `gh api`:
  - secret scanning and push protection;
  - approval for all outside contributors' pull request runs;
  - Dependabot alerts and private vulnerability reporting.

  Verify each reads back as on, and record the rows "GitHub push protection" and "Outside pull requests wait for approval".
- [ ] 5.5 Push the rewritten `public-repository` branch, open its pull request, and add branch protection on `main` (a pull request and the Checks, Window and Secret scan jobs required, no review required). Verify:
  - all three jobs are green on the pull request, and 2.15's test runs in Checks;
  - a direct push to `main` with the PC's hook skipped is refused by GitHub, using a throwaway commit that is never kept;
  - the "Branch protection on main" row is recorded, along with the "CI run on pull request" and "CI secret scan" rows with this pull request's numbers.

## 6. The project folder

- [ ] 6.1 After the owner merges, switch the project folder (design decision 9):
  - set its git email to the no-reply address;
  - fetch the new `main` and move the local `main` to it;
  - delete the other local branches, after checking that each is on `household-app-private`;
  - drop the old references and reflog, and collect the old commits.

  Verify `git log --all` shows only no-reply addresses, `git status` is clean, and the files ignored by git are still in place.
- [ ] 6.2 Delete the scratch email map and replacement list, comment on the ticket with counts only, and move its card to Done when this change is archived; verify the scratch folder holds neither file

## Workflow follow-up

- Archive this change in the public repository: 2.4 goes on `openspec/retired-requirements.md` and leaves the main spec, and the "GitHub repository visibility" row is removed.
- The owner's saved notes that name the repository or board items are brought up to date.
