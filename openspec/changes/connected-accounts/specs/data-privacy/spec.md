# Spec Delta

## MODIFIED Requirements

### Requirement: 2.6 Outside connections are limited to an allow list
The app SHALL open outside network connections only to hosts on its allow list, which holds 1 host, `production.plaid.com`.

**Rationale:** Data that goes to fewer places can be intercepted in fewer places; later changes add hosts one by one, each with a reason.
**Traces to:** 2, 5
**Verified by:** Test: `tests/test_privacy.py::test_outbound_hosts_match_allow_list`

#### Scenario: Code that contacts a new host is added
- **WHEN** engine code that contacts a host missing from the allow list is added
- **THEN** the automated check fails and names the host

#### Scenario: The allow list is inspected
- **WHEN** the allow list is read
- **THEN** it holds `production.plaid.com` with its reason, and no other host

## ADDED Requirements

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
