## ADDED Requirements

### Requirement: 2.14 The repository holds none of the owner's identifying details
The GitHub repository SHALL hold 0 of the owner's identifying details in any commit, commit message, issue or pull request.

**Rationale:** Anything in a public repository, old commits included, can be copied by anyone and cannot be called back.
**Traces to:** 2
**Verified by:** Inspection: row "Real data in the repository" in `docs/inspection-checklist.md`.

#### Scenario: What counts as an identifying detail
- **WHEN** the repository is checked for the owner's identifying details
- **THEN** institution names, account names, account-number endings, property names, addresses, ZIP codes and distinctive amounts count, and fund symbols do not, since the ones that appear are common index funds the owner chose to leave

#### Scenario: A document records what a real institution returned
- **WHEN** a document, plan, issue or pull request describes a finding about one of the owner's institutions
- **THEN** it names the institution by a neutral label, such as Bank A or Brokerage B

#### Scenario: The repository is scanned
- **WHEN** the owner runs the real-data scan on the repository
- **THEN** it reports 0 institution names, account names, account-number endings, property names, addresses, ZIP codes and distinctive amounts in the files of every commit, the commit messages, and the issue and pull request text, edit histories included

### Requirement: 2.15 Commits carry GitHub's no-reply address
Every commit in the GitHub repository SHALL carry a GitHub no-reply email address (one ending in `@users.noreply.github.com`, or `noreply@github.com`) as its author and committer address.

**Rationale:** A commit's email address is public on a public repository, and a personal address there is collected by spammers and scammers.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_commits_carry_no_reply_addresses`

#### Scenario: A commit is made with a personal address
- **WHEN** the history holds a commit whose author or committer address is not a GitHub no-reply address
- **THEN** the automated check fails and gives the number of such commits, without the address

#### Scenario: History as delivered by this change
- **WHEN** the automated check runs on the repository's history
- **THEN** it passes with 0 findings

### Requirement: 2.16 GitHub refuses a push that holds a secret
The GitHub repository SHALL have GitHub secret scanning with push protection turned on.

**Rationale:** Push protection stops a token on GitHub's side before it is stored, which matters more once anyone can read what is stored.
**Traces to:** 2
**Verified by:** Inspection: row "GitHub push protection" in `docs/inspection-checklist.md`.

#### Scenario: The repository's security settings are read
- **WHEN** the repository's security settings are read
- **THEN** secret scanning and push protection are both turned on

### Requirement: 2.17 CI runs on GitHub's machines only
Every CI job SHALL run on a machine that GitHub provides (`ubuntu-*`, `windows-*` or `macos-*`).

**Rationale:** On a public repository anyone's pull request can start CI; a machine of the owner's would run a stranger's code beside the owner's data.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_ci_runs_on_github_hosted_machines`

#### Scenario: A job is set to run on another machine
- **WHEN** a CI job names a machine that is not one GitHub provides, such as `self-hosted`
- **THEN** the automated check fails and names the job

#### Scenario: CI as delivered by this change
- **WHEN** the automated check reads the CI jobs
- **THEN** it passes with 0 findings

### Requirement: 2.18 A stranger's pull request waits for the owner
CI SHALL run a pull request from anyone without write access to the repository only after the owner approves the run.

**Rationale:** CI holds no secret and no data of the owner's, and approval keeps a stranger from spending the repository's CI time or testing changes against it unseen.
**Traces to:** 2
**Verified by:** Inspection: row "Outside pull requests wait for approval" in `docs/inspection-checklist.md`.

#### Scenario: The repository's Actions settings are read
- **WHEN** the repository's Actions settings are read
- **THEN** pull requests from all outside contributors need approval before CI runs

## REMOVED Requirements

### Requirement: 2.4 The GitHub repository is private
**Reason**: The private repository has no free CI time left, and a public one gets CI, push protection and branch protection for free. Privacy now rests on the repository holding nothing identifying (2.14, 2.15) and on GitHub-side protections (2.16 to 2.18), checked before the move by a scan of the whole history and every issue.
**Migration**: The project moves to a new public repository with a rewritten history; the private repository is renamed `household-app-private` and kept, untouched. Number 2.4 is added to `openspec/retired-requirements.md` when this change is archived.
