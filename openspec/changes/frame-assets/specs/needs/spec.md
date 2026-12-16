## ADDED Requirements

### Requirement: 13 What the household owns and owes
The app SHALL show what the household owns and owes, account by account, property by property and loan by loan, today and at each month end of the past 2 years, and what moved it.

**Rationale:** Net worth is the one figure that sums up the household; the house and the mortgage are most of it.
**Verified by:** Analysis: every requirement numbered 13.x is verified.

#### Scenario: Owner asks how net worth changed over two years
- **WHEN** the owner opens Assets after a refresh
- **THEN** the app shows net worth at each month end for 2 years with the house counted, what moved it each month, and each loan and card with what is owed
