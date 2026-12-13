# Spec Delta

## MODIFIED Requirements

### Requirement: 3.4 Each profile is one file
The app SHALL keep all of a profile's data in one file named after the profile.

**Rationale:** One file per profile makes a profile easy to back up, move or delete as a unit.
**Traces to:** 3
**Verified by:** Test: `tests/test_profiles.py::test_profile_is_single_file`

#### Scenario: A profile is created and closed
- **WHEN** the profile `home` is created and the app is closed
- **THEN** the profiles folder holds exactly 1 file for it, named `home.household`

#### Scenario: A file from before profiles were encrypted is present
- **WHEN** the profiles folder holds a file named `old.db` from an earlier version
- **THEN** the list of profiles leaves it out, and the `household profile list` command names it as an unprotected file that was not opened
