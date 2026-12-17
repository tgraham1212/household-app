# data-privacy Specification

## Purpose

Keeps the owner's financial data and credentials on the owner's PC and out of the code
repository, using several independent safeguards so that one mistake is not enough to leak data.

## Requirements

### Requirement: 2.1 Profile data lives outside the project folder
The app SHALL store profile data in the user data folder (`%APPDATA%\HouseholdApp\`), outside the project folder.

**Rationale:** Version control can only publish files that are inside the project folder.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_data_folder_is_outside_project`

#### Scenario: A profile is created
- **WHEN** a profile is created
- **THEN** its file appears under the user data folder and the project folder gains 0 files

#### Scenario: The data folder is set to a place inside the project
- **WHEN** the app is configured with a data folder that is inside the project folder
- **THEN** the app stops with a message naming the problem

### Requirement: 2.2 Data file types are ignored by version control
The repository SHALL ignore profile, database, statement and export file types (`*.household`, `*.db`, `*.sqlite*`, `*.csv`, `*.ofx`, `*.qfx`, `*.qif`, `*.xlsx`, `*.pdf`, `.env*`).

**Rationale:** A second safeguard in case a data file is copied into the project folder by hand.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_data_file_types_are_ignored`

#### Scenario: A statement file is dropped into the project folder
- **WHEN** a file named `statement.csv` is placed anywhere in the project folder
- **THEN** version control lists it as ignored

#### Scenario: A profile file is dropped into the project folder
- **WHEN** a file named `home.household` is placed anywhere in the project folder
- **THEN** version control lists it as ignored

### Requirement: 2.3 Commits are scanned for secrets
The repository SHALL scan every commit for secrets before the commit is recorded.

**Rationale:** Catches a pasted token or key at the earliest point, on the owner's PC.
**Traces to:** 2
**Verified by:** Demonstration: a commit holding a planted fake token is rejected (task 2.4).

#### Scenario: A commit contains a token
- **WHEN** a commit that contains a string shaped like an access token is attempted
- **THEN** the commit is rejected and the file and line are named

### Requirement: 2.7 Pushed code is scanned for secrets
The repository SHALL scan the full pushed history for secrets on every push and pull request.

**Rationale:** A safeguard that runs on GitHub's side and still works if the scan on the owner's PC was skipped.
**Traces to:** 2
**Verified by:** Inspection: row "CI secret scan" in `docs/inspection-checklist.md`.

#### Scenario: A push contains a token
- **WHEN** a push that contains a string shaped like an access token reaches GitHub
- **THEN** the automated checks for that push fail and name the file

### Requirement: 2.5 Secrets are held by Windows Credential Manager
The app SHALL keep every secret in Windows Credential Manager.

**Rationale:** Files can be committed, copied or backed up by accident; the credential store is tied to the Windows account.
**Traces to:** 2
**Verified by:** Test: `tests/test_secrets.py::test_secret_round_trip_uses_credential_store`

#### Scenario: A secret is saved and read back
- **WHEN** the app saves a secret and later reads it
- **THEN** the value is returned from Windows Credential Manager and appears in 0 files

### Requirement: 2.6 Outside connections are limited to an allow list
The app SHALL open outside network connections only to hosts on its allow list, which holds 4 hosts, `production.plaid.com`, `api.tiingo.com`, `api.rentcast.io` and `files.zillowstatic.com`.

**Rationale:** Data that goes to fewer places can be intercepted in fewer places; later changes add hosts one by one, each with a reason.
**Traces to:** 2, 5
**Verified by:** Test: `tests/test_privacy.py::test_outbound_hosts_match_allow_list`

#### Scenario: Code that contacts a new host is added
- **WHEN** engine code that contacts a host missing from the allow list is added
- **THEN** the automated check fails and names the host

#### Scenario: The allow list is inspected
- **WHEN** the allow list is read
- **THEN** it holds `production.plaid.com`, `api.tiingo.com`, `api.rentcast.io` and `files.zillowstatic.com`, each with its reason, and no other host

### Requirement: 2.8 API answers are kept out of browser storage
The engine SHALL mark every answer from its local API as not to be stored (`Cache-Control: no-store`).

**Rationale:** A browser, and the window's browser part, keeps a cache on disk outside the profile; figures must not be copied into it.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_api_answers_are_marked_not_to_be_stored`

#### Scenario: An API request is answered
- **WHEN** the engine answers any request to its local API
- **THEN** the answer is marked as not to be stored

#### Scenario: An API request is refused
- **WHEN** the engine refuses a request to its local API
- **THEN** the refusal is marked as not to be stored

### Requirement: 2.9 The window program's own code connects to this PC only
The window program's own code SHALL connect to the loopback address (127.0.0.1) alone.

**Rationale:** The window program needs to reach the engine and nothing else; with no networking library in it, it has no means to send data anywhere.
**Traces to:** 2, 5
**Verified by:** Test: `tests/test_window_rules.py::test_window_program_has_no_network_library`

#### Scenario: A networking package is added to the window program
- **WHEN** a package that can contact other computers is added to the window program
- **THEN** the automated check fails and names the package

#### Scenario: The window program's code names an outside address
- **WHEN** the window program's code or settings name an address other than 127.0.0.1
- **THEN** the automated check fails and names the file and the line

#### Scenario: Code as delivered by this change
- **WHEN** the automated check runs on the window program
- **THEN** it passes with 0 findings

### Requirement: 2.10 The running window makes no outside connection
The running window SHALL open 0 network connections to addresses outside the PC.

**Rationale:** A connection the window makes on its own counts against need 2, whatever it carries.
**Traces to:** 2, 5
**Verified by:** Test: `tests/test_window_e2e.py::test_running_window_makes_no_outside_connection`

#### Scenario: A first-ever start is watched
- **WHEN** the app is started with no files kept from an earlier start, and every program the window program starts is watched for 75 seconds
- **THEN** 0 connections are opened to any address other than 127.0.0.1

#### Scenario: An everyday start is watched
- **WHEN** the app is started again with the files the first start left, and every program the window program starts is watched for 75 seconds
- **THEN** 0 connections are opened to any address other than 127.0.0.1

### Requirement: 2.11 Backup copies live outside the project folder
The app SHALL refuse a backup folder that is inside the project folder.

**Rationale:** Backup copies are profile files; the rule that keeps profiles out of version control's reach applies to them too.
**Traces to:** 2, 9
**Verified by:** Test: `tests/test_privacy.py::test_backup_folder_is_outside_project`

#### Scenario: The backup folder is set to a place inside the project
- **WHEN** the backup folder is set to a folder inside the project folder
- **THEN** the setting is refused with a message naming the problem, and the earlier setting stays

#### Scenario: The backup folder is set to another drive
- **WHEN** the backup folder is set to a folder outside the project folder
- **THEN** the setting is kept

### Requirement: 2.12 The window keeps nothing that was typed
The window's browser part SHALL keep 0 of the values typed into the app's screens once the window has closed.

**Rationale:** A browser remembers what is typed into forms, in a file of its own; a recovery key kept there would undo the encryption.
**Traces to:** 2, 8
**Verified by:** Test: `tests/test_window_e2e.py::test_typed_values_are_not_kept`

#### Scenario: Values are typed and the window is closed
- **WHEN** a marker value is typed with the keyboard into each field of the sign-in and reset screens, each is sent, and the window is closed
- **THEN** the browser part's folder holds 0 copies of the marker

#### Scenario: A password is typed and the window is closed
- **WHEN** a password is typed on the sign-in screen, the profile is opened, and the window is closed
- **THEN** the browser part's folder holds 0 copies of the password, and the window offered at no point to save it

### Requirement: 2.13 Access tokens stay out of the profile file
The app SHALL keep each connection's access token in Windows Credential Manager alone, with 0 copies in the profile file, its safety copies and its backup copies.

**Rationale:** Copies of a profile are kept on other disks and may be moved to another PC; a token inside them would travel too.
**Traces to:** 2
**Verified by:** Test: `tests/test_connections.py::test_tokens_reach_no_file`

#### Scenario: A profile with connections is saved and copied
- **WHEN** a profile with 2 connections is refreshed, saved, and copied to the safety and backup folders
- **THEN** a search of the decrypted profile and of every file in the data folder finds neither access token, nor Plaid's secret

#### Scenario: A profile arrives on another PC
- **WHEN** a profile with 2 connections is opened on a PC whose Credential Manager holds no tokens
- **THEN** the profile opens with its stored data, and both connections are reported as not connected on this PC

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

### Requirement: 2.19 An imported file leaves only its transactions behind
The app SHALL keep, from an imported OFX file, only its transactions and each import's account, days, count and balance check inside the encrypted profile, storing 0 copies of the file and 0 full account numbers.

**Rationale:** A bank's file holds the full account number and the bank's routing details; the app needs neither, and the owner keeps the file wherever they choose.
**Traces to:** 2, 10.18
**Verified by:** Test: `tests/test_statement_import.py::test_file_not_kept`

#### Scenario: After an import
- **WHEN** a file holding account number 000123454410 is imported into Everyday Checking
- **THEN** the profile holds the file's transactions and its import, the text 000123454410 appears nowhere in the profile, and no file is written but the profile and its safety copy

#### Scenario: The file's text in the request
- **WHEN** the page sends the file's text to the engine
- **THEN** the engine reads it in memory and keeps no copy once the import is answered
