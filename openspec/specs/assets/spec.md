# assets Specification

## Purpose

What the household owns and owes over time: bank and card balances worked back from their
transactions, each loan's payment, schedule and past balances, net worth at each month end
and what moved it, and the Assets tab's Net worth and Debts views.

## Requirements

### Requirement: 13.18 A bank or card balance is worked back from its transactions
The app SHALL take a bank, other or credit card account's balance at the end of a past day as its first balance recorded on or after that day, less the effect of each transaction posted after the day and on or before the recorded day.

**Rationale:** Balances are recorded only on the days of a refresh; transactions go back 24 months.
**Traces to:** 13, 10
**Verified by:** Test: `tests/test_net_worth_history.py::test_balances_are_worked_back`

#### Scenario: A checking account
- **WHEN** checking held 2,000.00 USD on 2026-12-13, with a payment out of 50.00 USD posted on 2026-12-10 and a deposit of 1,000.00 USD on 2026-12-12
- **THEN** its balance at the end of 2026-11-30 is 1,050.00 USD

#### Scenario: A credit card
- **WHEN** a card owed 1,200.00 USD on 2026-12-13, with a charge of 300.00 USD posted on 2026-12-05 and a payment of 500.00 USD on 2026-12-08
- **THEN** it owed 1,400.00 USD at the end of 2026-11-30

### Requirement: 13.19 Before its history an account holds its earliest balance
The app SHALL take a bank, other or credit card account's balance on a day before its earliest transaction held as its worked-back balance on the day of that transaction.

**Rationale:** Some institutions give less than 24 months; leaving the account out would make net worth jump.
**Traces to:** 13, 13.18
**Verified by:** Test: `tests/test_net_worth_history.py::test_before_the_earliest_transaction`

#### Scenario: Savings with 12 months of transactions
- **WHEN** a savings account's earliest transaction is on 2025-12-15 and its worked-back balance that day is 9,000.00 USD
- **THEN** its balance at every month end before 2025-12-15 is 9,000.00 USD

### Requirement: 13.20 A loan's monthly payment is split into principal and interest
The app SHALL take a loan's monthly principal and interest as P = B × r ÷ (1 − (1 + r)^−n) to the nearest cent, with B its balance, r the yearly rate ÷ 12 and n the payments left to its maturity month; or, with no maturity date given, as P = A × r ÷ (1 − (1 + r)^−m) from its original amount A and term of m months, paid off in the month of the last payment its balance needs.

**Traces to:** 13, 4
**Verified by:** Test: `tests/test_loans.py::test_principal_and_interest`

#### Scenario: A mortgage
- **WHEN** a mortgage owes 186,411.00 USD at 3.25% a year, with 191 monthly payments left from January 2027 to November 2042
- **THEN** its principal and interest are 1,251.36 USD a month

#### Scenario: A mortgage with no maturity date given
- **WHEN** a mortgage owes 186,411.00 USD at 3.25% a year, with its next payment in January 2027 and no maturity date given, and it began as 300,000.00 USD over 30 years
- **THEN** its principal and interest are 1,305.62 USD a month, and it is paid off in January 2042, after 181 payments

#### Scenario: No rate or maturity given
- **WHEN** a loan's rate was not given, or neither its maturity date nor its original amount and term were
- **THEN** its principal and interest are not known

#### Scenario: Original terms that do not fit the balance
- **WHEN** a loan with no maturity date given owes so much that a month's interest is the payment from its original terms or more
- **THEN** its principal and interest are not known

### Requirement: 13.21 The rest of a loan payment is escrow
The app SHALL take the part of a loan's next payment above its principal and interest as escrow.

**Rationale:** A mortgage payment often carries property tax and insurance, which do not pay down the loan.
**Traces to:** 13, 13.20
**Verified by:** Test: `tests/test_loans.py::test_escrow`

#### Scenario: A payment with escrow
- **WHEN** a mortgage's next payment is 1,650.00 USD and its principal and interest are 1,251.36 USD
- **THEN** its escrow is 398.64 USD

#### Scenario: A payment with no escrow
- **WHEN** a loan's next payment is 1,251.36 USD and its principal and interest are 1,251.36 USD
- **THEN** it shows no escrow

### Requirement: 13.22 A loan's payments are split by year until it is paid off
The app SHALL split a loan's payments, from the next one to the month it is paid off (13.20), into principal and interest for each calendar year, each month's interest being the balance times r to the nearest cent, and the last payment clearing the balance.

**Traces to:** 13, 13.20
**Verified by:** Test: `tests/test_loans.py::test_yearly_schedule`

#### Scenario: The mortgage's first and last years
- **WHEN** the mortgage of requirement 13.20 is split by year
- **THEN** 2027 holds 9,092.62 USD of principal and 5,923.70 USD of interest, and 2042, its last year, 13,544.86 USD and 221.11 USD

### Requirement: 13.23 A loan's past balance is worked back from its payments
The app SHALL take a loan's balance at the end of a past day as its first balance recorded after that day, worked back one payment for each monthly payment day between them: before = (after + P) ÷ (1 + r), to the nearest cent.

**Rationale:** Loan accounts hold no transactions to work back from.
**Traces to:** 13, 13.20
**Verified by:** Test: `tests/test_loans.py::test_past_balance`

#### Scenario: One payment back
- **WHEN** the mortgage of requirement 13.20 owed 186,411.00 USD on 2026-12-13 and its payments fall on the 2nd of each month
- **THEN** it owed 187,155.48 USD at the end of 2026-11-30

#### Scenario: No rate or maturity given
- **WHEN** a loan's principal and interest are not known
- **THEN** its balance before its first recorded balance is that first recorded balance

### Requirement: 13.24 Net worth at a month end sums every part
The app SHALL take net worth at the end of a past month as the bank and other accounts' balances, the investment accounts' values and the properties' values, less the cards' and loans' balances, each on that day.

**Traces to:** 13, 11.26, 12.10
**Verified by:** Test: `tests/test_net_worth_history.py::test_net_worth_at_month_ends`

#### Scenario: Five parts
- **WHEN** at the end of a month the bank accounts hold 25,000.00, the investments 262,000.00 and the home 420,000.00 USD, and the cards owe 1,600.00 and the mortgage 186,000.00 USD
- **THEN** net worth at that month end is 519,400.00 USD

#### Scenario: An investment account with no value that day
- **WHEN** an investment account has no rebuilt value at a month end
- **THEN** it counts at its earliest recorded balance

### Requirement: 13.25 Each month's change is split into saved, markets and home values
The app SHALL split each month's change in net worth into markets (the investment accounts' change less money put in), home values (the change in properties held at both month ends) and saved (the rest).

**Rationale:** The owner wants to see how much came from saving and how much from markets.
**Traces to:** 13, 12.12
**Verified by:** Test: `tests/test_net_worth_history.py::test_what_moved_net_worth`

#### Scenario: A month with all three
- **WHEN** net worth rose 6,405.00 USD in a month in which the investments rose 5,000.00 USD with 1,495.00 USD put in and the home rose 1,000.00 USD
- **THEN** markets is +3,505.00, home values +1,000.00 and saved +1,900.00 USD

#### Scenario: A property bought in the month
- **WHEN** a property worth 400,000.00 USD was bought during a month
- **THEN** its value counts in that month's saved, and not in home values

### Requirement: 13.26 Net worth shows the period at a glance
Assets › Net worth SHALL offer the periods 1Y, 2Y and All, opening on 2Y, and show net worth today, its change over the period, the period's saved, markets and home values, a line of month-end net worth, bars of each month's parts, and a table of each kind at 5 month ends with its change.

**Traces to:** 13, 7
**Verified by:** Test: `ui/src/screens/NetWorthScreen.test.tsx::shows the period at a glance`

#### Scenario: Two years
- **WHEN** the owner opens Net worth on 2026-12-13
- **THEN** 2Y is chosen, the line and bars run from January 2025 to December 2026, and the table shows bank accounts, investments, each property, credit cards and each loan at 5 month ends

#### Scenario: All
- **WHEN** the owner chooses All
- **THEN** the line starts at the earliest month end the app can work out

### Requirement: 13.27 The net worth line is scaled to its figures
The net worth line SHALL start its axis at a round figure at or below the period's lowest month end and above 0, when every month end is above 0.

**Rationale:** On an axis from 0 the line looks flat and shows nothing.
**Traces to:** 13, 13.26, 7
**Verified by:** Test: `ui/src/screens/NetWorthScreen.test.tsx::starts the axis near the figures`

#### Scenario: Month ends from 419,000 to 520,000
- **WHEN** the period's month ends run from 419,000.00 to 520,000.00 USD
- **THEN** the axis starts above 300,000.00 USD and at or below 419,000.00 USD, and ends at or above 520,000.00 USD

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

### Requirement: 13.29 Debts shows each loan with its payoff by year
Assets › Debts SHALL show each loan, the one linked to a primary residence first and the rest by amount owed, with what is owed, its rate, its payment as principal and interest plus escrow, its next due date, the month it is paid off, and its principal and interest for each year until then.

**Traces to:** 13, 13.22
**Verified by:** Test: `ui/src/screens/DebtsScreen.test.tsx::shows each loan with its payoff by year`

#### Scenario: The home's mortgage
- **WHEN** the owner opens Debts with the mortgage of requirement 13.20, linked to the primary residence, and a next payment of 1,650.00 USD due on 2 January 2027
- **THEN** the mortgage comes first, reading owed 186,411.00 USD, rate 3.25%, payment 1,251.36 USD plus 398.64 USD escrow, next due 2 Jan, paid off Nov 2042, with a principal and an interest bar for each year 2027 to 2042

#### Scenario: A loan with no rate given
- **WHEN** a loan's rate was not given
- **THEN** its owed figure and next due date are shown, and its payment split and years read "–"

### Requirement: 13.30 Debts lists the cards below the loans
Below the loans, Assets › Debts SHALL list each credit card with what is owed, its statement balance, its minimum payment, its due date and its purchase rate, and the cards' total owed.

**Traces to:** 13, 10
**Verified by:** Test: `ui/src/screens/DebtsScreen.test.tsx::lists the cards below the loans`

#### Scenario: Two cards
- **WHEN** one card owes 1,284.00 USD and another 312.00 USD
- **THEN** both are listed with their statement, minimum, due date and rate, and the total reads 1,596.00 USD

#### Scenario: A figure not given
- **WHEN** a card's minimum payment was not given
- **THEN** its minimum reads "–"

### Requirement: 13.31 An empty investment account counts as 0
The app SHALL count an investment account that has no recorded holdings, no activity and only zero balances as 0 on every day, and not name it as held.

**Rationale:** Its value is known exactly; naming it among the guesses made the key longer and less true (#83).
**Traces to:** 13, 13.24, 13.28
**Verified by:** Test: `tests/test_net_worth_history.py::test_an_empty_investment_account_counts_as_0`

#### Scenario: An unused brokerage account
- **WHEN** an investment account has never held anything, has no activity and every recorded balance is 0.00 USD
- **THEN** it adds 0.00 USD to every month end and is not named when the dashed part or the key is pointed at
