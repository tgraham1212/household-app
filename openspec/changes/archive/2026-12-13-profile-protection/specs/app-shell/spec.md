# Spec Delta

## MODIFIED Requirements

### Requirement: 5.2 The engine reports its status
The engine SHALL report its version, the name of the open profile and the name of a locked profile on request.

**Rationale:** Gives the screen, the tests and the owner one place to confirm the app is running and on which data.
**Traces to:** 5, 3
**Verified by:** Test: `tests/test_app_shell.py::test_status_reports_version_and_profile`

#### Scenario: Status is requested with the demo profile open
- **WHEN** status is requested while `demo` is open
- **THEN** the answer holds the app version and the profile name `demo`

#### Scenario: Status is requested before anyone has signed in
- **WHEN** status is requested while no profile is open and none is locked
- **THEN** the answer holds the app version and names no profile

#### Scenario: Status is requested while a profile is locked
- **WHEN** status is requested after `home` was open and has been locked
- **THEN** the answer holds the app version, names no open profile and names `home` as locked
