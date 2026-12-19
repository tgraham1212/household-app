## MODIFIED Requirements

### Requirement: 13.8 RentCast and Zillow are contacted only when the owner asks
The app SHALL send requests to RentCast and Zillow only while carrying out a refresh of a profile with 1 or more connections that the owner asked for, or that the owner's signing in or unlocking started (10.30).

**Rationale:** The owner decides when data moves: by asking, or by opening the profile. Opening a view sends nothing.
**Traces to:** 13, 2
**Verified by:** Test: `tests/test_real_estate.py::test_rentcast_and_zillow_are_contacted_only_on_request`

#### Scenario: Starting, signing in and opening the views
- **WHEN** the app is started, a profile with no connections is signed in to, Net worth, Debts and Real estate are opened, and a property is saved
- **THEN** 0 requests have been sent to RentCast or Zillow

#### Scenario: The demo profile
- **WHEN** a refresh is asked for on the demo profile, which holds 0 connections
- **THEN** 0 requests are sent to RentCast or Zillow and the demo's invented estimates and index are unchanged
