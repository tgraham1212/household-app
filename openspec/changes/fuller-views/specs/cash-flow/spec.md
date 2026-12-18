## MODIFIED Requirements

### Requirement: 11.20 The recurring view groups items by how often they come
The Recurring view SHALL list the recurring items grouped by rhythm, each with its vendor, category, usual amount, due days over the next 12 months and amount over a year, below the figures across the top and, while any wait, the vendors to sort.

**Rationale:** The yearly figure shows what a small monthly charge really costs. The dots show when each item comes next, so the last and next dates leave the row (round 9, option B, 2026-12-17).
**Traces to:** 11, 11.10
**Verified by:** Test: `ui/src/screens/RecurringScreen.test.tsx::groups items by how often they come`

#### Scenario: Vendors wait to be sorted
- **WHEN** 2 vendors are to sort
- **THEN** a "To sort (2)" list shows them, each with Recurring and One-time buttons

#### Scenario: Nothing to sort
- **WHEN** 0 vendors are to sort
- **THEN** the view shows no to-sort list

#### Scenario: A transfer
- **WHEN** the card payment from checking recurs every month in Transfers
- **THEN** it is listed with "not counted" in place of its amount over a year, and is left out of the money in and out a month

## ADDED Requirements

### Requirement: 11.32 The recurring view shows what comes in, goes out and is due soon
The Recurring view SHALL show across the top the recurring money in and out a month with the count of bills, what is left, and what the bills due in the next 30 days come to, with their count and last day.

**Rationale:** The next 30 days show what is about to leave the account.
**Traces to:** 11, 11.20
**Verified by:** Test: `ui/src/screens/RecurringScreen.test.tsx::shows what comes in, goes out and is due soon`

#### Scenario: Bills in the next 30 days
- **WHEN** today is 13 December 2026, and recurring bills of 65.00 USD are due on 18 December, 1,612.47 USD on 2 January and 186.00 USD on 15 January
- **THEN** the figure reads -1,677.47 USD with "2 bills, to 12 Jan"

#### Scenario: Left for everything else
- **WHEN** the recurring money in is 5,712.37 USD a month and the recurring money out is 1,995.44 USD a month from 12 bills
- **THEN** the figures read +5,712.37, -1,995.44 with "12 bills", and 3,716.93 left

### Requirement: 11.33 Each recurring item shows its due days over the next 12 months
The Recurring view SHALL draw for each recurring item a line over the 12 calendar months from the current one, with a dot on each day after today when it is due, sized by its amount and drawn to tell money in, a bill and an uncounted transfer apart.

**Rationale:** The dots show how often each item comes and which months carry the large ones (owner, 2026-12-17).
**Traces to:** 11, 11.20
**Verified by:** Test: `ui/src/screens/RecurringScreen.test.tsx::draws each item's due days over 12 months`

#### Scenario: A monthly bill
- **WHEN** today is 13 December 2026 and a monthly bill is next due on 18 December 2026
- **THEN** its line shows 12 dots, the first on 18 December 2026 and the last on 18 November 2027

#### Scenario: A paycheck twice a month
- **WHEN** today is 13 December 2026 and a paycheck comes on the 1st and the 15th of each month
- **THEN** its line shows 23 dots, from 15 December 2026 to 15 November 2027, drawn as money in

#### Scenario: A yearly item
- **WHEN** a yearly bill of 950.00 USD is next due on 20 August 2027
- **THEN** its line shows 1 dot, on 20 August 2027, larger than the dots of a 65.00 USD monthly bill

#### Scenario: A transfer
- **WHEN** the transfer to savings recurs every month
- **THEN** its dots are drawn as hollow rings, apart from the filled dots of money in and of bills

### Requirement: 11.34 The recurring view charts the bills ahead by month
Under the recurring items, the Recurring view SHALL chart, for each of the 12 calendar months from the current one, what the recurring bills due after today in that month come to.

**Rationale:** The months that carry a quarterly or yearly bill stand out (owner, 2026-12-18). The chart also lets the view fill a large window.
**Traces to:** 11, 11.33
**Verified by:** Test: `ui/src/screens/RecurringScreen.test.tsx::charts the bills ahead by month`

#### Scenario: A quarterly bill
- **WHEN** today is 13 December 2026, the only recurring bills are 65.00 USD every month on the 18th and 186.00 USD every three months next due on 15 January 2027
- **THEN** the columns for January, April, July and October 2027 read 251.00 USD and every other column reads 65.00 USD

#### Scenario: Money in and transfers
- **WHEN** a paycheck and a transfer to savings recur
- **THEN** neither is in the chart

### Requirement: 11.35 The register shows the chosen transaction's vendor
Under the chosen transaction, the Register SHALL show its vendor's visit count and first date, usual amount and rhythm, 12-month total with a bar for each month, and 8 latest other visits.

**Rationale:** Whether a charge is usual for its vendor helps decide its category (round 9, option A, 2026-12-17).
**Traces to:** 11, 11.22
**Verified by:** Test: `ui/src/screens/TransactionsScreen.test.tsx::shows the chosen transaction's vendor`

#### Scenario: A weekly vendor
- **WHEN** the chosen transaction is at Saturday Farmers Market, seen 76 times since January 2025 at a median of 43.08 USD and about every week
- **THEN** the panel reads 76 times since Jan 2025, 43.08 about every week, the last 12 months' total with 12 bars, and the 8 latest other visits

#### Scenario: A vendor seen once
- **WHEN** the chosen transaction is the only one at its vendor
- **THEN** the panel reads 1 time, gives no rhythm, and says there are no other visits

### Requirement: 11.36 The register lists one vendor's transactions on request
The vendor panel SHALL offer "Show all N in the list", which lists only that vendor's transactions across all accounts and names the vendor beside the filters until the owner clears it.

**Traces to:** 11, 11.35
**Verified by:** Test: `ui/src/screens/TransactionsScreen.test.tsx::lists one vendor's transactions on request`

#### Scenario: Show all
- **WHEN** the owner chooses "Show all 76 in the list" for Saturday Farmers Market
- **THEN** the list holds those 76 transactions, newest first, and "Saturday Farmers Market" shows beside the filters with a way to clear it

#### Scenario: Cleared
- **WHEN** the owner clears the vendor
- **THEN** the list holds every transaction again

### Requirement: 11.37 The register's account list names only accounts with transactions
The Register's account list SHALL offer All accounts first, then only the accounts that hold at least one transaction, whichever filter is chosen.

**Rationale:** Accounts with nothing to list made the list long and hard to search (owner, 2026-12-18).
**Traces to:** 11, 10.14
**Verified by:** Test: `ui/src/screens/TransactionsScreen.test.tsx::names only accounts with transactions`

#### Scenario: Investment accounts and a loan
- **WHEN** the profile holds 7 accounts, of which 2 investment accounts and 1 loan hold no transactions
- **THEN** the list offers All accounts and the other 4

#### Scenario: A filter with nothing in an account
- **WHEN** To sort is chosen and the savings account holds transactions but none to sort
- **THEN** the savings account is still offered
