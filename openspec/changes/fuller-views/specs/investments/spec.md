## ADDED Requirements

### Requirement: 12.47 Each holding shows its price over 2 years
Each row of the Holdings view SHALL draw the holding's closing price over the last 2 years as a small line beside its gain, and a bar for its share of the total beside that share.

**Rationale:** The line shows each holding's direction without opening it (round 9, option B, 2026-12-17).
**Traces to:** 12, 10.15
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::draws each holding's price over 2 years`

#### Scenario: A holding bought this year
- **WHEN** a holding was first bought 8 months ago and its security has closing prices for the last 2 years
- **THEN** its line covers the 2 years

#### Scenario: No prices
- **WHEN** a holding's security has no closing prices
- **THEN** its row draws no line and reads `no prices` in its place

### Requirement: 12.48 Holdings charts the gain by holding
Below the holdings, the Holdings view SHALL chart each holding's gain since it was bought, largest first, with a loss drawn on the other side of zero in the loss colour.

**Traces to:** 12, 12.30
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::charts the gain by holding`

#### Scenario: Gains and a loss
- **WHEN** the holdings shown gained 8,438.00, 2,450.00 and 37.00 USD and one lost 120.00 USD
- **THEN** the chart lists them in that order, the loss last and drawn the other way

#### Scenario: Brokerage only
- **WHEN** the owner chooses Brokerage
- **THEN** the chart holds only the holdings in Brokerage accounts

### Requirement: 12.49 Holdings shows what the money is in
Beside the gain chart, the Holdings view SHALL show the value shown, cash included, split into Cash, Funds, Single stocks, Bonds and Other by the bank connection's kind for each security, as a bar of shares and a table of value and share.

**Rationale:** The bank's kinds are known today (owner, 2026-12-18); a finer split of funds is a backlog card.
**Traces to:** 12, 12.30
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::shows what the money is in`

#### Scenario: Funds of two kinds
- **WHEN** the holdings shown are a mutual fund worth 31,229.00 USD, an exchange-traded fund worth 4,185.00 USD and 54,961.00 USD of cash
- **THEN** Funds reads 35,414.00 USD at 39% and Cash 54,961.00 USD at 61%

#### Scenario: A kind with nothing in it
- **WHEN** no holding shown is a bond
- **THEN** Bonds is left out of the bar and the table
