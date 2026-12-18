## MODIFIED Requirements

### Requirement: 10.13 The accounts view lists every account
The accounts view SHALL list every account of the open profile, grouped by kind, with its institution, its latest balance, a small line of its month-end balances over the last 12 months and its change over those 12 months.

**Rationale:** The line and the change show which way each account is going without opening it (round 9, option B, 2026-12-17). The balance's date moves to the chosen account's panel.
**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/AccountsScreen.test.tsx::lists every account by kind with its latest balance and date`

#### Scenario: Accounts of several kinds
- **WHEN** the open profile holds 1 checking account, 1 credit card and 2 investment accounts
- **THEN** the view shows 3 groups, and each account shows its institution, balance, 12-month line and change

#### Scenario: A growing savings account
- **WHEN** a savings account held 15,358.00 USD at the end of the month 12 months ago and holds 19,045.41 USD now
- **THEN** its row reads +24%

#### Scenario: An account with less than 12 months
- **WHEN** an account's history begins 3 months ago
- **THEN** its line covers those 3 months and its change is measured from the first of them

#### Scenario: No accounts yet
- **WHEN** the open profile holds 0 accounts
- **THEN** the view says there are no accounts yet and points to the connections view

### Requirement: 10.15 The holdings view lists every position
The holdings view SHALL list the latest positions of every investment account rolled up by security, with the symbol, the name, the accounts holding it, the value, the gain, the gain as a percentage and the share of the total, and give the shares and the price once the row is opened.

**Rationale:** The 2-year line and the share bar need the room that the shares and price columns took (round 9, option B, 2026-12-17).
**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::lists each holding rolled up across accounts`

#### Scenario: Positions in two accounts
- **WHEN** the open profile holds 3 positions in one investment account and 2 in another, one of the 2 in the same security as one of the 3
- **THEN** the view shows 4 rows, the shared security's row naming both accounts with their values added together and, once opened, their shares added together, and a total row

#### Scenario: A security without a symbol
- **WHEN** a position's security has no ticker symbol
- **THEN** the row shows the security's name and `not given` for the symbol

## ADDED Requirements

### Requirement: 10.27 The net of all accounts takes away what is owed
The accounts view SHALL show the net of all accounts as the balances of the accounts that hold money less the balances owed on credit cards and loans.

**Rationale:** A card's or a loan's balance is what is owed; adding it overstated the net (#72, 2026-12-17).
**Traces to:** 10, 10.13
**Verified by:** Test: `ui/src/screens/AccountsScreen.test.tsx::takes what is owed away in the net`

#### Scenario: A checking account and a credit card
- **WHEN** the open profile holds 1 checking account of 100.00 USD and 1 credit card owing 30.00 USD
- **THEN** the net of all accounts reads 70.00 USD

#### Scenario: More owed than held
- **WHEN** the accounts hold 206,843.02 USD and the cards and loans owe 271,372.67 USD
- **THEN** the net of all accounts reads -64,529.65 USD

### Requirement: 10.28 The chosen account shows its last 12 months
Beside the list, the accounts view SHALL show the chosen account's balance and date, its 12-month change, a chart of its month-end balances, each month's money in, money out and month-end balance for 12 months, and its 6 latest transactions with a link to the Register.

**Rationale:** Round 9, option B (2026-12-17); the chart fills a large window (owner, 2026-12-18).
**Traces to:** 10, 10.13
**Verified by:** Test: `ui/src/screens/AccountsScreen.test.tsx::shows the chosen account's last 12 months`

#### Scenario: The current month
- **WHEN** today is 13 December 2026 and the checking account received 2,850.00 USD and paid out 2,144.48 USD so far this month, holding 51,254.53 USD
- **THEN** the table's first row reads "Dec 2026 so far", +2,850.00, -2,144.48 and 51,254.53

#### Scenario: A credit card
- **WHEN** the chosen account is a credit card that was paid 1,076.16 USD and charged 1,166.02 USD in November
- **THEN** November reads 1,076.16 in and -1,166.02 out, and its balance at the month's end is what was owed then

#### Scenario: An investment account
- **WHEN** the chosen account is an investment account
- **THEN** its holdings are listed in place of its latest transactions, with a way to open it in Investments

#### Scenario: Open in Register
- **WHEN** the owner chooses "Open in Register" for the checking account
- **THEN** the Register opens with the checking account chosen
