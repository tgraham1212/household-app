# cash-flow Specification

## Purpose

The Cash flow tab: money in and out by category, by day, by source and by how often it
repeats, plus the register where the owner sorts transactions, with the sums behind each
view.

## Requirements

### Requirement: 11.14 A usual month is the median of the months before
The app SHALL take each spending category's usual month as the median of its spending in the whole months before the current one, using up to the 12 most recent, a group's usual month as the sum of its categories', and the total as the sum of the groups'.

**Rationale:** A median is not thrown by one big month, and a total that is the sum of its rows adds up on screen.
**Traces to:** 11, 4
**Verified by:** Test: `tests/test_cash_flow.py::test_usual_month`

#### Scenario: Twelve months of history
- **WHEN** the spending on Dining out in the 12 whole months before December 2026 has a median of 421.00 USD, and on Groceries 630.00 USD and Fast food & coffee 95.00 USD
- **THEN** Dining out's usual month is 421.00 USD and the group Food's is 1,146.00 USD

#### Scenario: Short history
- **WHEN** the profile's history begins 2 whole months before the current one
- **THEN** each category's usual month is the median of those 2 months, and the view says it rests on 2 months

#### Scenario: No whole month yet
- **WHEN** the profile's history begins in the current month
- **THEN** no usual month is shown, and the view says there is not yet a whole month of history

### Requirement: 11.15 The year grid shows spending by group and month
The Year grid view SHALL show the spending of each spending group, and of each category within a group the owner opens, in each of the 12 months ending with the current month, with a total for each month and each row, as a table or as charts.

**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/YearGridScreen.test.tsx::shows each group in each of 12 months`

#### Scenario: Shown as a table
- **WHEN** the owner opens Year grid with Table chosen
- **THEN** a row for each spending group and a total row show 12 months each, the current month marked "so far"

#### Scenario: A group is opened
- **WHEN** the owner opens the group Food
- **THEN** rows for Groceries, Dining out and Fast food & coffee appear beneath it, and they add up to Food's row

#### Scenario: Shown as charts
- **WHEN** the owner chooses Charts
- **THEN** the groups' figures are drawn as stacked columns by month, with every group named in a legend

### Requirement: 11.16 The calendar shows spending by day
The Calendar view SHALL show one month's spending on each day, with the day's total and the month's total, and a way to step to the month before and after.

**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/CalendarScreen.test.tsx::shows each day's spending`

#### Scenario: A month is shown
- **WHEN** the owner opens Calendar for November 2026
- **THEN** each of its 30 days shows that day's spending, and the month's total is shown once

### Requirement: 11.17 By category shows one group or category over time
The By category view SHALL show the chosen group's or category's spending in each of the 12 months ending with the current month against its usual month, and its transactions newest first; a chosen group also shows its categories' shares.

**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/ByCategoryScreen.test.tsx::shows one group's or category's months and transactions`

#### Scenario: A category is chosen
- **WHEN** the owner chooses Dining out
- **THEN** the view shows Dining out's 12 months with its usual month marked, and lists its transactions newest first

#### Scenario: A group is chosen
- **WHEN** the owner chooses the group Food
- **THEN** the view shows Food's 12 months split into Groceries, Dining out and Fast food & coffee, and lists the transactions of all 3

### Requirement: 11.18 Charts colour at most 7 groups or categories
The cash flow charts SHALL draw the first 7 spending groups in the owner's order in the 7 category colours and every further group together as "Other" in the muted colour, and within one group its categories in the same way.

**Rationale:** Requirement 7.5 allows a short fixed list of colours, and a group keeps its colour on every chart.
**Traces to:** 11, 7.5
**Verified by:** Test: `ui/src/screens/cashFlowColours.test.ts::colours follow the owner's order and fold the rest into Other`

#### Scenario: Fourteen spending groups
- **WHEN** the owner has 14 spending groups
- **THEN** the first 7 take category colours 1 to 7 and the other 7 are drawn together as "Other"

#### Scenario: One group's categories
- **WHEN** a chart shows the 9 categories of Transportation
- **THEN** the first 7 take category colours 1 to 7 and the last 2 are drawn together as "Other"

### Requirement: 11.19 Income shows each source by month
The Income view SHALL show income from each source (its vendor) in each of the 12 months ending with the current month, each source's 12-month total, and the deposits of the latest month, as a table or as charts.

**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/IncomeScreen.test.tsx::shows each source by month`

#### Scenario: Two sources
- **WHEN** the profile holds paychecks from Brightwater Design and interest from Rainy Day Savings
- **THEN** the view shows both sources by month, each with its 12-month total, and no spending

### Requirement: 11.20 The recurring view groups items by how often they come
The Recurring view SHALL list the recurring items grouped by rhythm, each with its vendor, group and category, account, usual amount, last and next dates and amount over a year, below the recurring money in and out a month and, while any wait, the vendors to sort.

**Rationale:** The yearly figure shows what a small monthly charge really costs.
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

### Requirement: 11.21 The register filters by what needs sorting and what repeats
The Register SHALL offer the filters All, To sort with its count, Recurring and One-time, and show each transaction's category and, for a recurring item, how often it repeats.

**Traces to:** 11, 10.14
**Verified by:** Test: `ui/src/screens/TransactionsScreen.test.tsx::filters by to sort, recurring and one-time`

#### Scenario: To sort is chosen
- **WHEN** 3 transactions are "To sort" and the owner chooses To sort (3)
- **THEN** only those 3 are listed

#### Scenario: A recurring transaction
- **WHEN** the Register lists a Streamline TV transaction that recurs every month
- **THEN** its row shows "every month"

### Requirement: 11.22 A transaction's category is changed beside the list
The Register SHALL show the chosen transaction beside the list, with its account, the bank's label, its full description and whether it repeats, and let the owner change its category once or every time for its vendor, saved only when the owner chooses Save.

**Rationale:** The owner sees what the bank said before deciding, and a list of drop-downs is hard to read.
**Traces to:** 11, 11.6
**Verified by:** Test: `ui/src/screens/TransactionsScreen.test.tsx::changes a category beside the list`

#### Scenario: Changed once
- **WHEN** the owner chooses a Corner Market transaction, picks Groceries, leaves "Every time for Corner Market" unticked and chooses Save
- **THEN** that transaction is in Groceries and other Corner Market transactions are unchanged

#### Scenario: Changed every time
- **WHEN** the owner ticks "Every time for Corner Market"
- **THEN** the panel says how many other transactions change too, before Save is chosen

#### Scenario: Cancelled
- **WHEN** the owner picks a category and chooses Cancel
- **THEN** nothing is saved and the transaction keeps its category
