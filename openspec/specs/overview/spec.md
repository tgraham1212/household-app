# overview Specification

## Purpose

The Overview page: the owner's money at a glance for a chosen period, from this month so far
to the last 12 months, against what is usual, with what is still to come this month.

## Requirements

### Requirement: 11.23 Overview offers five periods
The Overview SHALL offer the periods MTD, 3M, 6M, YTD and 1Y as words in the row below the tabs, opening on MTD, each running from the 1st of a month through today.

**Rationale:** These are the periods finance sites use; starting on the 1st keeps whole months comparable with a usual month.
**Traces to:** 11, 7.11
**Verified by:** Test: `tests/test_overview.py::test_period_dates`

#### Scenario: Where each period starts
- **WHEN** today is 13 December 2026
- **THEN** MTD starts on 1 December 2026, 3M on 1 October 2026, 6M on 1 July 2026, YTD on 1 January 2026 and 1Y on 1 January 2026

#### Scenario: Six months on 13 December 2026
- **WHEN** today is 13 December 2026 and the owner chooses 6M
- **THEN** the period runs from 1 July 2026 to 13 December 2026

#### Scenario: Opening the Overview
- **WHEN** the owner opens the Overview
- **THEN** MTD is chosen and marked as the current period

### Requirement: 11.24 A usual period scales the usual month
The app SHALL take a category's usual spending for a period as its usual month for each whole month in the period, plus its usual month times the days so far over the days in the current month, to the nearest cent; a group's and the period's usual totals are sums over categories.

**Rationale:** Comparing 13 days with a whole usual month would always look thrifty.
**Traces to:** 11, 11.14
**Verified by:** Test: `tests/test_overview.py::test_usual_for_a_period`

#### Scenario: Six months on 13 December
- **WHEN** Dining out's usual month is 421.00 USD, the period is 6M and today is 13 December
- **THEN** Dining out's usual for the period is 421.00 USD times (5 + 13/31), rounded to the nearest cent: 2,281.55 USD

### Requirement: 11.25 This month shows what is still to come
For MTD the Overview SHALL list the recurring items whose next date falls after today and within the current month, and show the spending and income still to come and the amount expected to be left at month end: income so far plus income to come, less spending so far and spending to come.

**Rationale:** Half-way through the month, what is left matters more than what is spent.
**Traces to:** 11, 11.13
**Verified by:** Test: `tests/test_overview.py::test_still_to_come`

#### Scenario: Bills and a paycheck to come
- **WHEN** on 13 December 3 subscriptions totalling 109.02 USD and a 2,850.00 USD paycheck are next due in December
- **THEN** Coming up lists all 4 with their dates, still to come is 109.02 USD and income still to come is 2,850.00 USD

#### Scenario: A transfer to come
- **WHEN** the card payment, in Transfers, is next due on 22 December
- **THEN** it is listed in Coming up and counted in neither still-to-come figure

### Requirement: 11.26 Net worth is what is held less what is owed
The app SHALL take net worth today as the sum of each account's latest balance, counting credit cards and loans as owed and every other kind as held, plus each property's value, and name any account or property left out because its balance or value is not known.

**Rationale:** Net worth is the one figure that sums up every account; the home is most of it.
**Traces to:** 11, 10, 4, 13
**Verified by:** Test: `tests/test_overview.py::test_net_worth`

#### Scenario: Five accounts
- **WHEN** checking holds 2,000.00, savings 11,000.00 and investments 150,000.00 USD, and the card owes 1,200.00 and the loan 270,000.00 USD
- **THEN** net worth is −108,200.00 USD

#### Scenario: A balance not given
- **WHEN** an account's latest balance was not given
- **THEN** net worth leaves that account out and the Overview names it

#### Scenario: A home and its mortgage
- **WHEN** checking holds 2,000.00 USD, the home is valued at 431,500.00 USD and the mortgage owes 186,411.00 USD
- **THEN** net worth is 247,089.00 USD

#### Scenario: A property with no value yet
- **WHEN** a property takes its value from RentCast and holds no estimate
- **THEN** net worth leaves it out and the Overview names it

### Requirement: 11.27 The Overview shows the period at a glance
The Overview SHALL show, for the chosen period, figures across the top, net worth over time, spending by group against the usual period, and the 10 latest transactions, with Coming up for MTD and, for longer periods, spending in each month against a usual month.

**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/OverviewScreen.test.tsx::shows the period at a glance`

#### Scenario: MTD
- **WHEN** the Overview shows MTD
- **THEN** the figures are net worth, spent so far, still to come, usual month, income so far and left at month end, and Coming up is shown

#### Scenario: 6M
- **WHEN** the owner chooses 6M
- **THEN** the figures are net worth with its change since the period began, spent with its change against usual, usual for the period, income and saved, and spending by month is shown in place of Coming up

### Requirement: 11.38 A transaction's category is changed in place on the Overview
The Overview's Transactions list SHALL let the owner change a transaction's category in its row, once or every time for its vendor, saved when a category is picked, with nothing changed when the list is closed without a pick.

**Rationale:** The owner labels new transactions where they first see them (#18; round 9, option B revised, 2026-12-17).
**Traces to:** 11, 11.6, 11.22
**Verified by:** Test: `ui/src/screens/OverviewScreen.test.tsx::changes a category in the transactions list`

#### Scenario: Changed once
- **WHEN** the owner opens the category of a Noodle Garden transaction in Dining out, picks Groceries and leaves "Every time for Noodle Garden" unticked
- **THEN** that transaction is saved in Groceries, other Noodle Garden transactions are unchanged, and the Overview's figures are worked out again

#### Scenario: Changed every time
- **WHEN** the owner opens the category, ticks "Every time for Noodle Garden" and picks Dining out
- **THEN** before the pick the list says how many other transactions change too, and after it every Noodle Garden transaction is in Dining out

#### Scenario: Closed without a pick
- **WHEN** the owner opens the category, moves through the list with the arrow keys and presses Escape
- **THEN** nothing is saved, the list closes and the control has the keyboard focus again

#### Scenario: A transaction to sort
- **WHEN** a transaction has no category
- **THEN** its control reads "Choose a category", and "To sort" is not one of the choices in the list

### Requirement: 11.39 The Overview marks and lists the transactions to sort
The Overview's Transactions list SHALL highlight each row still to sort, say how many transactions are still to sort, and offer "Only to sort" to list the 10 latest of them while any are left.

**Rationale:** What still needs a category stands out, and older items to sort can be reached without the Register (#18).
**Traces to:** 11, 11.21, 11.27
**Verified by:** Test: `ui/src/screens/OverviewScreen.test.tsx::marks and lists the transactions to sort`

#### Scenario: Some to sort
- **WHEN** 3 transactions are still to sort, 2 of them among the 10 latest
- **THEN** the note reads "10 most recent, 3 to sort", those 2 rows are highlighted, and "Only to sort" is offered

#### Scenario: Only to sort
- **WHEN** the owner ticks "Only to sort"
- **THEN** the list shows the 3 transactions still to sort, newest first

#### Scenario: The last one sorted
- **WHEN** the owner gives the last transaction to sort a category
- **THEN** the note reads "10 most recent", "Only to sort" is not offered, and the 10 latest transactions are listed

#### Scenario: The same as the Register
- **WHEN** the Register's To sort filter lists 3 transactions
- **THEN** the Overview counts the same 3 as still to sort
