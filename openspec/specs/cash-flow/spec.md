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
The Year grid view SHALL show the spending of each spending group, and of each category within a group the owner opens, in each of the 12 months ending with the current month, with a total for each month and each row, as a table with charts of spending by group and income by source beneath it.

**Rationale:** The owner chose round 9's option B on 2026-12-17: the table and the charts are read together, so there is no switch between them.
**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/YearGridScreen.test.tsx::shows each group in each of 12 months`

#### Scenario: Shown as a table
- **WHEN** the owner opens Year grid
- **THEN** a row for each spending group and a total row show 12 months each, the current month marked "so far"

#### Scenario: A group is opened
- **WHEN** the owner opens the group Food
- **THEN** rows for Groceries, Dining out and Fast food & coffee appear beneath it, and they add up to Food's row

#### Scenario: Shown as charts
- **WHEN** the owner opens Year grid
- **THEN** beneath the table, the groups' figures are drawn as stacked columns by month with every group named in a legend, and beside them income is drawn by source and month, with each source's 12-month total and share

#### Scenario: No switch
- **WHEN** the owner opens Year grid
- **THEN** no Table and Charts switch is shown

### Requirement: 11.16 The calendar shows spending by day
The Calendar view SHALL show one month's spending on each day, split by spending group, with the day's total and the month's total, and a way to step to the month before and after.

**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/CalendarScreen.test.tsx::shows each day's spending`

#### Scenario: A month is shown
- **WHEN** the owner opens Calendar for November 2026
- **THEN** each of its 30 days shows that day's spending, and the month's total is shown once

#### Scenario: A day split by group
- **WHEN** 5 December 2026 holds 120.00 USD of Food and 40.00 USD of Transportation
- **THEN** that day shows 160.00 USD and a bar split 3 to 1 in Food's and Transportation's colours

### Requirement: 11.17 By category shows one group or category over time
The By category view SHALL show the chosen group's or category's spending in each of the 12 months ending with the current month against its usual month, as a chart beside a table of each month against the usual, and its transactions newest first; a chosen group also shows its categories' shares.

**Rationale:** The owner chose round 9's option C on 2026-12-17: one layout for every choice, with no Table and Charts switch. A group's categories by month are in the Year grid, where the group opens.
**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/ByCategoryScreen.test.tsx::shows one group's or category's months and transactions`

#### Scenario: A category is chosen
- **WHEN** the owner chooses Dining out
- **THEN** the view shows Dining out's 12 months with its usual month marked, a table of each month against the usual, and lists its transactions newest first

#### Scenario: A group is chosen
- **WHEN** the owner chooses the group Food
- **THEN** the view shows Food's 12 months split into Groceries, Dining out and Fast food & coffee, their shares beside the chart, and lists the transactions of all 3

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
The By category view, with Income chosen, SHALL show income from each source (its vendor) in each of the 12 months ending with the current month, each source's 12-month total and share, each month's income against a usual month of income, and the deposits of the 12 months newest first.

**Rationale:** The owner chose round 9's option C on 2026-12-17: income is one more choice in By category, not a view of its own. Its usual month follows requirement 11.14's rule.
**Traces to:** 11, 7, 11.14
**Verified by:** Test: `ui/src/screens/ByCategoryIncome.test.tsx::shows each income source by month`

#### Scenario: Two sources
- **WHEN** the profile holds paychecks from Brightwater Design and interest from Rainy Day Savings, and the owner chooses Income
- **THEN** the view shows both sources by month, each with its 12-month total and share, and no spending

#### Scenario: No Income view
- **WHEN** the owner opens Cash flow
- **THEN** its views are Year grid, Calendar, By category, Recurring and Register

#### Scenario: Income's usual month
- **WHEN** the income in the whole months before December 2026 has a median of 5,711.62 USD
- **THEN** Income's usual month is 5,711.62 USD, and each month is shown against it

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

### Requirement: 11.29 The calendar lists the chosen day's transactions by group
The Calendar view SHALL list every transaction of the chosen day beside the month: its spending by group in the owner's order with subtotals, then money in, then transfers as not counted, totalled as the day's spending.

**Rationale:** Round 9's Calendar B, "Busy 1" (owner, 2026-12-17): the groups named here replace a legend.
**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/CalendarScreen.test.tsx::lists the chosen day by group`

#### Scenario: A busy day
- **WHEN** the owner chooses Saturday 5 December 2026, which holds 14 transactions in 4 groups and one transfer
- **THEN** all 14 are listed under their 4 groups, each group with its subtotal and colour, the transfer last as not counted, and the day's spending as the total

#### Scenario: The day shown first
- **WHEN** the owner opens Calendar on 13 December 2026 and the latest transaction in December is on 12 December
- **THEN** 12 December is the chosen day

#### Scenario: A day with nothing
- **WHEN** the owner chooses a day with no transactions
- **THEN** the list says there were no transactions that day

#### Scenario: No legend
- **WHEN** the owner opens Calendar
- **THEN** no colour legend is shown under the month

### Requirement: 11.30 The calendar marks money in and bills to come
The Calendar view SHALL show on each day the income that arrived that day, and, on each day after today in the current month, how many recurring bills (recurring items that count as spending) are next due that day.

**Traces to:** 11, 11.10
**Verified by:** Test: `ui/src/screens/CalendarScreen.test.tsx::marks money in and bills to come`

#### Scenario: A paycheck arrives
- **WHEN** a paycheck of 2,850.00 USD arrived on 1 December 2026
- **THEN** 1 December shows 2,850.00 in, apart from its spending

#### Scenario: Bills ahead
- **WHEN** today is 13 December 2026 and 2 recurring items are next due on 18 December
- **THEN** 18 December shows 2 due, and no day before 14 December shows any due

### Requirement: 11.31 The calendar compares the month with a usual month
The Calendar view SHALL show the month's spending so far against a usual month spread evenly over its days, its biggest day and, in the current month, the spending still to come, and draw the spending added up by day against that usual line.

**Rationale:** Spending means most against what is usual by that day; round 9's board spread it evenly (owner, 2026-12-17).
**Traces to:** 11, 11.14, 7
**Verified by:** Test: `ui/src/screens/CalendarScreen.test.tsx::compares the month with a usual month`

#### Scenario: Partway through a month
- **WHEN** today is 13 December 2026, the usual month is 3,100.00 USD and 2,339.26 USD has been spent
- **THEN** spent so far is 2,339.26 USD, usual by now is 1,300.00 USD (3,100.00 × 13 ÷ 31), and the chart's usual line ends at 3,100.00 USD on 31 December

#### Scenario: A past month
- **WHEN** the owner steps back to November 2026
- **THEN** the figures show November's whole spending against the whole usual month, and no spending to come

#### Scenario: No usual month yet
- **WHEN** the profile has no whole month of history
- **THEN** the usual figure and the usual line are not shown, and the view says there is not yet a whole month of history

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

### Requirement: 11.40 The register searches descriptions, vendors and amounts
The Register SHALL offer a search box in the list's title line that lists only the transactions whose description or vendor holds every typed word, or whose amount is a typed number.

**Rationale:** Finding one purchase meant paging through the list (#25, round 10 C).
**Traces to:** 11, 11.21
**Verified by:** Test: `tests/test_register_search.py::test_search_finds_words_and_amounts`, `ui/src/screens/TransactionsScreen.test.tsx::searches descriptions, vendors and amounts`

#### Scenario: Words
- **WHEN** the owner types "market" and 26 transactions have "Market" in their description or vendor
- **THEN** the list holds those 26, newest first

#### Scenario: An amount with cents
- **WHEN** the owner types "48.33" and one transaction is -48.33 USD
- **THEN** the list holds that transaction

#### Scenario: A whole amount
- **WHEN** the owner types "$48"
- **THEN** the list holds every transaction from 48.00 USD to 48.99 USD, in or out

#### Scenario: Nothing matches
- **WHEN** no transaction matches the search
- **THEN** the list reads "No transactions match." and the count reads "0 of" the total

### Requirement: 11.41 The register's Category heading sorts by group and filters by category
The Register's Category heading SHALL open a menu that sorts by group, then category, in the owner's order, and filters by a checklist of groups and their categories.

**Rationale:** One group's spending is read together (#25, round 10 C).
**Traces to:** 11, 11.21, 11.9
**Verified by:** Test: `tests/test_register_search.py::test_category_heading`, `ui/src/screens/TransactionsScreen.test.tsx::sorts by group and filters by category`

#### Scenario: Sorted by group
- **WHEN** the owner ticks "Sort by group, then category" and the groups are ordered Food, then Home
- **THEN** the list shows Food's transactions before Home's, each group's categories in the owner's order, newest first within a category, under a small row naming each group

#### Scenario: A whole group ticked
- **WHEN** the owner ticks the group Food, which holds Groceries, Dining out and Coffee
- **THEN** all three categories are ticked and the list holds only their transactions

#### Scenario: The heading shows a filter is on
- **WHEN** 3 categories are ticked
- **THEN** the Category heading is drawn brighter and underlined, with its funnel shown, and the menu reads "3 categories"

### Requirement: 11.42 The register's other headings sort the list
The Register's Date, Account, Description and Amount headings SHALL each sort the list by that column, a second choice of the same heading turning the order around, with an arrow on the heading in use and newest first within equal values.

**Traces to:** 11, 11.21
**Verified by:** Test: `tests/test_register_search.py::test_sort_by_column`, `ui/src/screens/TransactionsScreen.test.tsx::sorts by any heading`

#### Scenario: Largest spending first
- **WHEN** the owner chooses the Amount heading
- **THEN** the list starts with the largest amount out, and the Amount heading shows an arrow

#### Scenario: Turned around
- **WHEN** the owner chooses the Amount heading a second time
- **THEN** the list starts with the largest amount in

#### Scenario: Back to the start
- **WHEN** the owner chooses the Date heading
- **THEN** the list is newest first again

### Requirement: 11.43 The register shows how many match and clears them at once
While a search, a category filter or a sort other than newest first is set, the Register SHALL show beside the list's title how many transactions match out of how many the chosen account and Show hold, and offer "Clear all", which clears the three.

**Traces to:** 11, 11.40
**Verified by:** Test: `ui/src/screens/TransactionsScreen.test.tsx::shows how many match and clears them`

#### Scenario: A search on
- **WHEN** the owner has searched "market" and 26 of the 649 transactions match
- **THEN** the title reads "All accounts 26 of 649" with "Clear all"

#### Scenario: Cleared
- **WHEN** the owner chooses Clear all
- **THEN** the search box is empty, no category is ticked, the list is newest first, and the count and Clear all are gone

#### Scenario: More than a page
- **WHEN** 230 transactions match
- **THEN** the count reads 230 and the list pages through all 230, 100 to a page

### Requirement: 11.44 The register keeps its search, filter and sort until the app locks
The Register SHALL keep its search, category filter and sort while the owner moves to other views and back, start with none of them set each time the app is opened or unlocked, and write none of them to disk.

**Rationale:** The owner moves between views while looking into something; a search left behind on disk would say what was looked for (owner, 2026-12-18).
**Traces to:** 11, 8.13
**Verified by:** Test: `ui/src/SignedIn.test.tsx::keeps the register's search until the app locks`

#### Scenario: Away and back
- **WHEN** the owner searches "market", opens Investments, then comes back to the Register
- **THEN** the search box still reads "market" and the list is still narrowed

#### Scenario: After a lock
- **WHEN** the app locks and the owner signs in again
- **THEN** the Register's search box is empty and the list is newest first
