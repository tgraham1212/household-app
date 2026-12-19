## ADDED Requirements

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
