## ADDED Requirements

### Requirement: 10.17 Every refresh reads 2 years of investment activity
Each refresh SHALL ask Plaid for the investment activity of the 730 days before the refresh day, so an item Plaid adds late to any of those days is read.

**Rationale:** Plaid collects a new connection's older activity over hours or days, and a refresh that asks only for recent days never reads what arrived late, leaving past holdings and returns short.
**Traces to:** 10, 12
**Verified by:** Test: `tests/test_refresh.py::test_every_refresh_reads_two_years_of_activity`

#### Scenario: Older activity arrives after the first refresh
- **WHEN** the first refresh on 2027-01-10 reads 1 buy dated 2026-12-20, and Plaid then adds a buy dated 2025-06-01
- **THEN** the refresh on 2027-01-11 asks for 2025-01-11 to 2027-01-11, and the profile holds both buys

#### Scenario: An item falls out of the 2 years
- **WHEN** an item dated 2025-01-10 is read on 2027-01-10, and the refresh on 2027-01-11 no longer asks for that day
- **THEN** the profile still holds the item

## MODIFIED Requirements

### Requirement: 10.15 The holdings view lists every position
The holdings view SHALL list the latest positions of every investment account rolled up by security, with the symbol, the name, the accounts holding it, the shares, the price, the value, the gain, the gain as a percentage and the share of the total.

**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::lists each holding rolled up across accounts`

#### Scenario: Positions in two accounts
- **WHEN** the open profile holds 3 positions in one investment account and 2 in another, one of the 2 in the same security as one of the 3
- **THEN** the view shows 4 rows, the shared security's row naming both accounts with their shares and values added together, and a total row

#### Scenario: A security without a symbol
- **WHEN** a position's security has no ticker symbol
- **THEN** the row shows the security's name and `not given` for the symbol
