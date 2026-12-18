## MODIFIED Requirements

### Requirement: 13.28 Figures held at an earliest balance are named
Assets › Net worth SHALL draw the line dashed up to the last day an account or loan is held at its earliest balance, mark that day, and name each one held with the day it is worked out from when the dashed part or its one key is pointed at or focused; a property held at today's value for lack of an index is named in a sentence.

**Rationale:** The owner can tell which parts of the line are guesses, without a sentence for each (#34; round 9, option B, 2026-12-17).
**Traces to:** 13, 13.19
**Verified by:** Test: `ui/src/screens/NetWorthScreen.test.tsx::draws the held stretch dashed and names it when pointed at`

#### Scenario: Savings with 12 months of transactions
- **WHEN** a savings account is held at its earliest balance before 2025-12-15
- **THEN** the line is dashed up to 15 Dec 2025, the mark there reads "every balance known from 15 Dec 2025", and pointing at the dashed part names the savings account with "before 15 Dec 2025"

#### Scenario: Eight accounts held
- **WHEN** 8 accounts and loans are held, the last of them before 2025-07-31
- **THEN** no sentence is written for any of them, the line is dashed up to 31 Jul 2025, one key reads "Some accounts held flat before their first known balance", and focusing the key names all 8 with their days

#### Scenario: An account held throughout
- **WHEN** one account is held throughout the period and another is held before 2025-07-31
- **THEN** the line is dashed up to 31 Jul 2025 only, and the key names the first account with "throughout"

#### Scenario: Nothing held
- **WHEN** every figure of the period is worked out
- **THEN** the line is solid, with no mark and no key

#### Scenario: A home with no index
- **WHEN** a home is held at today's value because its ZIP code has no index
- **THEN** a sentence under the chart reads "<its name> is at today's value throughout: its ZIP code has no index."
