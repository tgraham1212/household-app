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
