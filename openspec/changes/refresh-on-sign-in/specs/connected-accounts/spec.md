## ADDED Requirements

### Requirement: 10.29 The last refresh's result is kept
The app SHALL keep the latest refresh result in the profile (its time, overall line, prices and home-values lines, and each connection's line) and show it under Last refresh after reopening or unlocking, leaving the earlier result in place when a refresh is stopped by locking.

**Rationale:** A refusal must stay readable after the app closes (#35).
**Traces to:** 10, 9
**Verified by:** Test: `tests/test_refresh.py::test_last_result_is_kept`

#### Scenario: Read after reopening
- **WHEN** a refresh ends with "1 of 2 connections were read." and RentCast refusing the key, and the profile is locked and signed in to again
- **THEN** Last refresh shows the same 2 lines, the time the refresh ran, and the line for each connection

#### Scenario: Only the latest
- **WHEN** 2 refreshes have finished
- **THEN** the profile holds the second one's result only

#### Scenario: Stopped by locking
- **WHEN** a refresh is under way and the app locks
- **THEN** the result kept is the one from the refresh before

### Requirement: 10.30 A refresh starts at sign-in and unlock
When a profile with 1 or more connections is opened (sign-in, unlock or password reset), the app SHALL start a refresh of it, after any refresh still ending; a profile with no connections starts none.

**Rationale:** The owner chose fresh data on every visit without pressing Refresh (2026-12-18).
**Traces to:** 10, 2
**Verified by:** Test: `tests/test_refresh.py::test_refresh_starts_at_sign_in`

#### Scenario: Unlocking
- **WHEN** a profile with 3 connections is unlocked
- **THEN** a refresh of that profile is under way, and the header says so

#### Scenario: The demo profile
- **WHEN** the demo profile, which holds 0 connections, is signed in to
- **THEN** no refresh starts and 0 requests are sent to Plaid, Tiingo, RentCast or Zillow

## MODIFIED Requirements

### Requirement: 10.5 Plaid is contacted only when the owner asks
The app SHALL send requests to Plaid only while carrying out a refresh, a connection, a renewal or a take-over that the owner asked for, or a refresh started by the owner signing in or unlocking (10.30).

**Rationale:** The owner decides when data moves: by asking, or by opening the profile. Starting the app, opening views and anything else sends nothing.
**Traces to:** 10, 2
**Verified by:** Test: `tests/test_refresh.py::test_plaid_is_contacted_only_on_request`

#### Scenario: Starting and signing in
- **WHEN** the app is started and a profile with 0 connections is signed in to
- **THEN** 0 requests have been sent to Plaid

#### Scenario: Signing in with connections
- **WHEN** a profile with 5 connections is signed in to
- **THEN** requests are sent to Plaid until the refresh that sign-in started ends, and none after

#### Scenario: The owner asks for a refresh
- **WHEN** the owner asks for a refresh
- **THEN** requests are sent to Plaid until the refresh ends, and none after
