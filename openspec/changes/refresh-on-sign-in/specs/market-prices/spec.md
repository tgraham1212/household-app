## MODIFIED Requirements

### Requirement: 12.3 Tiingo is contacted only when the owner asks
The app SHALL send requests to Tiingo only while carrying out a refresh of a profile with 1 or more connections that the owner asked for, or that the owner's signing in or unlocking started (10.30).

**Rationale:** The owner decides when data moves: by asking, or by opening the profile. Opening a view sends nothing.
**Traces to:** 12, 2
**Verified by:** Test: `tests/test_market_prices.py::test_tiingo_is_contacted_only_on_request`

#### Scenario: Starting, signing in and opening the views
- **WHEN** the app is started, a profile with no connections is signed in to, and Holdings, Performance and Trades are opened
- **THEN** 0 requests have been sent to Tiingo

#### Scenario: The demo profile
- **WHEN** a refresh is asked for on the demo profile, which holds 0 connections
- **THEN** 0 requests are sent to Tiingo and the demo's invented prices are unchanged
