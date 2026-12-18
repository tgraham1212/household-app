## ADDED Requirements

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
