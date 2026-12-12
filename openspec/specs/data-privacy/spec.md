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
The repository SHALL ignore database, statement and export file types (`*.db`, `*.sqlite*`, `*.csv`, `*.ofx`, `*.qfx`, `*.qif`, `*.xlsx`, `*.pdf`, `.env*`).

**Rationale:** A second safeguard in case a data file is copied into the project folder by hand.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_data_file_types_are_ignored`

#### Scenario: A statement file is dropped into the project folder
- **WHEN** a file named `statement.csv` is placed anywhere in the project folder
- **THEN** version control lists it as ignored

### Requirement: 2.3 Commits are scanned for secrets
The repository SHALL scan every commit for secrets before the commit is recorded.

**Rationale:** Catches a pasted token or key at the earliest point, on the owner's PC.
**Traces to:** 2
**Verified by:** Demonstration: a commit holding a planted fake token is rejected (task 2.4).

#### Scenario: A commit contains a token
- **WHEN** a commit that contains a string shaped like an access token is attempted
- **THEN** the commit is rejected and the file and line are named

### Requirement: 2.4 The GitHub repository is private
The GitHub repository SHALL have private visibility.

**Rationale:** Limits who can see the code at all, so a mistake that slips past the other safeguards is not public.
**Traces to:** 2
**Verified by:** Inspection: row "GitHub repository visibility" in `docs/inspection-checklist.md`.

#### Scenario: Repository settings are inspected
- **WHEN** the repository's settings are read
- **THEN** visibility is private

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
The app SHALL open outside network connections only to hosts on its allow list, which holds 0 hosts in this change.

**Rationale:** Data that never leaves the PC cannot be intercepted; later changes add hosts one by one, each with a reason.
**Traces to:** 2, 5
**Verified by:** Test: `tests/test_privacy.py::test_outbound_hosts_match_allow_list`

#### Scenario: Code that contacts a new host is added
- **WHEN** engine code that contacts a host missing from the allow list is added
- **THEN** the automated check fails and names the host
