## MODIFIED Requirements

### Requirement: 13.28 Figures held at an earliest balance are named
Assets › Net worth SHALL draw the line dashed up to the last day an account or loan is held at its earliest balance or valued at an estimate, mark that day, and name each such one with the day it is worked out from when the dashed part or its one key is pointed at or focused; a property held at today's value for lack of an index is named in a sentence.

**Rationale:** The owner can tell which parts of the line are guesses, a first known price included, without a sentence for each (#34, #83).
**Traces to:** 13, 13.19, 12.10
**Verified by:** Test: `ui/src/screens/NetWorthScreen.test.tsx::draws the held stretch dashed and names it when pointed at`

#### Scenario: Savings with 12 months of transactions
- **WHEN** a savings account is held at its earliest balance before 2025-12-15
- **THEN** the line is dashed up to 15 Dec 2025, the mark there reads "every figure known from 15 Dec 2025", and pointing at the dashed part names the savings account with "before 15 Dec 2025"

#### Scenario: Eight accounts held
- **WHEN** 8 accounts and loans are held, the last of them before 2025-07-31
- **THEN** no sentence is written for any of them, the line is dashed up to 31 Jul 2025, one key reads "Some accounts estimated before their first known figures", and focusing the key names all 8 with their days

#### Scenario: An account held throughout
- **WHEN** one account is held throughout the period and another is held before 2025-07-31
- **THEN** the line is dashed up to 31 Jul 2025 only, and the key names the first account with "throughout"

#### Scenario: A fund valued at its first known price
- **WHEN** a 401(k)'s only fund has no price before 2025-12-15 and is valued at that day's price before it
- **THEN** the line is dashed up to 15 Dec 2025 and pointing at the dashed part names the 401(k) with "before 15 Dec 2025", while its value before then follows its shares, not its earliest balance

#### Scenario: Nothing held
- **WHEN** every figure of the period is worked out
- **THEN** the line is solid, with no mark and no key

#### Scenario: A home with no index
- **WHEN** a home is held at today's value because its ZIP code has no index
- **THEN** a sentence under the chart reads "<its name> is at today's value throughout: its ZIP code has no index."

## ADDED Requirements

### Requirement: 13.31 An empty investment account counts as 0
The app SHALL count an investment account that has no recorded holdings, no activity and only zero balances as 0 on every day, and not name it as held.

**Rationale:** Its value is known exactly; naming it among the guesses made the key longer and less true (#83).
**Traces to:** 13, 13.24, 13.28
**Verified by:** Test: `tests/test_net_worth_history.py::test_an_empty_investment_account_counts_as_0`

#### Scenario: An unused brokerage account
- **WHEN** an investment account has never held anything, has no activity and every recorded balance is 0.00 USD
- **THEN** it adds 0.00 USD to every month end and is not named when the dashed part or the key is pointed at
