# profiles Specification

## Purpose

Lets the app hold several separate sets of financial data, called profiles, and open one at a
time. Includes the synthetic demo profile used for development, tests and screenshots.

## Requirements

### Requirement: 3.1 Profiles can be listed
The app SHALL list every profile in the user data folder by name.

**Traces to:** 3
**Verified by:** Test: `tests/test_profiles.py::test_list_profiles`

#### Scenario: Two profiles exist
- **WHEN** profiles named `demo` and `home` exist and the list is requested
- **THEN** the list holds exactly `demo` and `home`

### Requirement: 3.2 A profile can be created
The app SHALL create an empty profile from a name of 1 to 40 characters drawn from letters, digits, hyphen and underscore.

**Rationale:** The name becomes a file name, so it is limited to characters that are safe in one.
**Traces to:** 3
**Verified by:** Test: `tests/test_profiles.py::test_create_profile`

#### Scenario: A valid new name
- **WHEN** a profile named `home` is created and no profile of that name exists
- **THEN** the profile appears in the list and holds 0 accounts

#### Scenario: A name already in use
- **WHEN** a profile is created with the name of an existing profile
- **THEN** the request is refused with a message and the existing profile is unchanged

#### Scenario: A name with other characters
- **WHEN** a profile is created with the name `..\other`
- **THEN** the request is refused with a message and 0 files are created

### Requirement: 3.3 One profile is open at a time
The app SHALL open the profile the owner selects and serve data from that profile alone.

**Traces to:** 3
**Verified by:** Test: `tests/test_profiles.py::test_switch_profile_isolates_data`

#### Scenario: Switching profiles
- **WHEN** the owner switches from `demo` to `home`
- **THEN** every later answer from the app comes from `home` and contains 0 records from `demo`

#### Scenario: Selecting a profile that does not exist
- **WHEN** a profile name that is not in the list is selected
- **THEN** the request is refused with a message and the open profile stays the same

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

### Requirement: 3.5 The demo profile is synthetic and repeatable
The app SHALL build the `demo` profile from generated data that is identical on every run with the same seed number.

**Rationale:** Tests and screenshots need data that is realistic, safe to publish and stable.
**Traces to:** 3, 2
**Verified by:** Test: `tests/test_demo_profile.py::test_seed_is_repeatable`

#### Scenario: The demo profile is built twice
- **WHEN** the demo profile is built 2 times with seed 1
- **THEN** both builds hold the same accounts, transactions, positions and balance records

#### Scenario: The demo profile is inspected
- **WHEN** the demo profile is built
- **THEN** it holds at least 5 accounts, among them 1 investment account with at least 4 positions and 1 loan, at least 12 months of transactions and at least 12 months of balance records, all generated
