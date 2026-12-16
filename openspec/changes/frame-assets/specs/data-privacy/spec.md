## MODIFIED Requirements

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
