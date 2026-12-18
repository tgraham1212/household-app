# projections Specification

## Purpose

Where the household is heading: each spending transaction's kind, the usual month built
from them with its set-aside for one-time costs, its cash cushion and cash over the next 12
months, each part of net worth carried forward 20 years with a low and a high range, the
projections' assumptions, and the Projections tab's Monthly and Long term views.

## Requirements

### Requirement: 14.1 Each spending transaction has a kind
The app SHALL give each posted spending transaction one kind: Scheduled when its vendor's money out is recurring, otherwise Everyday when its category is Everyday, otherwise One-time.

**Rationale:** Bills come on a rhythm, everyday spending comes all month, and one-time costs come rarely; each is projected differently.
**Traces to:** 14, 11.10, 11.28
**Verified by:** Test: `tests/test_usual_month.py::test_spending_kinds`

#### Scenario: A recurring bill
- **WHEN** a payment to Streamline TV, a vendor recurring every month, is in the category Streaming TV
- **THEN** it is Scheduled

#### Scenario: An everyday purchase
- **WHEN** a payment to Maple Street Market, a vendor that is not recurring, is in Groceries, which is Everyday
- **THEN** it is Everyday

#### Scenario: A one-time cost
- **WHEN** a payment to Tall Pines Plumbing, not recurring, is in Maintenance & repairs, which is not Everyday
- **THEN** it is One-time

#### Scenario: Spending still to sort
- **WHEN** a payment has no category and its vendor is not recurring
- **THEN** it is One-time and Discretionary

### Requirement: 14.2 A usual month's income and scheduled bills come from the recurring items
The app SHALL take a usual month's income as the sum of the recurring money in, and its scheduled spending as the sum of the recurring money out, each item counted at its amount over a year ÷ 12, to the cent.

**Rationale:** A bill paid twice a year still costs something every month; counting it at its monthly share keeps the usual month steady.
**Traces to:** 14, 11.10, 11.11
**Verified by:** Test: `tests/test_usual_month.py::test_usual_income_and_scheduled`

#### Scenario: Paychecks every two weeks
- **WHEN** a paycheck of 2,400.00 USD recurs every two weeks and interest of 40.00 USD every month
- **THEN** a usual month's income is 5,240.00 USD

#### Scenario: A yearly bill
- **WHEN** home insurance of 1,188.00 USD recurs every year
- **THEN** it adds 99.00 USD to a usual month's scheduled spending, as Essential

### Requirement: 14.3 A usual month's everyday spending is each Everyday category's usual
The app SHALL take a usual month's everyday spending as the sum over the Everyday categories of the median of each one's Everyday spending, taken as requirement 11.14 takes a usual month.

**Rationale:** It matches the usual the Overview already shows.
**Traces to:** 14, 11.14
**Verified by:** Test: `tests/test_usual_month.py::test_usual_everyday`

#### Scenario: Groceries
- **WHEN** Groceries' Everyday spending in the 12 whole months before this one has 610.00 USD and 630.00 USD as its middle two months
- **THEN** Groceries adds 620.00 USD to a usual month's everyday spending

#### Scenario: A grocery subscription
- **WHEN** a weekly grocery delivery is recurring
- **THEN** its payments are Scheduled and are left out of Groceries' everyday median

### Requirement: 14.4 One-time costs are set aside each month
The app SHALL set aside for one-time costs each month the One-time spending of the whole months before the current one, using up to the 12 most recent, divided by the number of those months, to the cent.

**Rationale:** Repairs, medical bills and furniture come rarely but surely; spreading the last year's over each month shows what to put aside.
**Traces to:** 14, 4
**Verified by:** Test: `tests/test_usual_month.py::test_one_time_set_aside`

#### Scenario: A year of one-time costs
- **WHEN** the One-time spending of the 12 whole months before this one is 10,220.00 USD
- **THEN** the set-aside is 851.67 USD a month

#### Scenario: Three months of history
- **WHEN** the profile holds 3 whole months, with 1,200.00 USD of One-time spending
- **THEN** the set-aside is 400.00 USD a month, and the view says it rests on 3 months

### Requirement: 14.5 A loan payment not found in spending is added as a bill
The app SHALL count each loan with a known payment whose next payment matches no recurring money out to within 1% as a Scheduled Essential bill of that payment every month, named after the loan.

**Rationale:** A payment counted as a transfer still leaves the checking account; leaving it out would overstate what is left.
**Traces to:** 14, 13.20, 13.21
**Verified by:** Test: `tests/test_usual_month.py::test_unmatched_loan_payment`

#### Scenario: The mortgage is paid from checking as spending
- **WHEN** the mortgage's next payment is 1,650.00 USD and a recurring payment of 1,650.00 USD leaves checking every month in Mortgage/rent
- **THEN** that recurring payment is the mortgage's, and nothing is added

#### Scenario: The payment is counted as a transfer
- **WHEN** no recurring money out is within 1% of the mortgage's next payment of 1,650.00 USD
- **THEN** a Scheduled Essential bill of 1,650.00 USD a month, named after the mortgage, is added to the usual month and to cash ahead

### Requirement: 14.6 A usual month says what is left over
The app SHALL take a usual month's left over as its income less its spending, and its cash growth as the left over less the money put into Brokerage accounts over the months of requirement 14.4, divided by their number.

**Rationale:** Money moved from checking to the brokerage is not left in cash.
**Traces to:** 14, 12.12
**Verified by:** Test: `tests/test_usual_month.py::test_left_over`

#### Scenario: A usual month
- **WHEN** a usual month's income is 6,240.00 USD and its spending 4,531.00 USD, and 6,000.00 USD was put into Brokerage accounts over the 12 whole months before this one
- **THEN** 1,709.00 USD is left over, 27.4% of income, 500.00 USD goes to investments, and the cash grows by 1,209.00 USD

#### Scenario: Retirement contributions
- **WHEN** 7,000.00 USD was put into Retirement accounts over the same months
- **THEN** the usual month's cash growth is unchanged, as those contributions come from pay before it reaches the bank

### Requirement: 14.7 The cash cushion is in months of essential spending
The app SHALL take the cash cushion as the latest balances of the checking and savings accounts divided by a usual month's Essential spending, in months to 0.1.

**Rationale:** The usual advice is to keep 3 to 6 months of essential spending in cash.
**Traces to:** 14
**Verified by:** Test: `tests/test_usual_month.py::test_cushion`

#### Scenario: A cushion
- **WHEN** checking and savings hold 25,202.00 USD and a usual month's Essential spending is 3,511.00 USD
- **THEN** the cushion is 7.2 months

### Requirement: 14.8 Cash is carried forward 12 months
The app SHALL carry the checking and savings balances to each of the next 12 month ends, adding recurring income and taking bills on the days they are due, and taking each month a usual month's everyday spending, set-aside and money to investments.

**Rationale:** Bills that come every three months or every year make some months tighter.
**Traces to:** 14, 11.13
**Verified by:** Test: `tests/test_usual_month.py::test_cash_ahead`

#### Scenario: A month ahead
- **WHEN** a month ahead has 6,240.00 USD of income and 2,121.00 USD of bills due, with everyday spending of 1,355.00 USD, a set-aside of 851.00 USD and 500.00 USD to investments
- **THEN** cash grows by 1,413.00 USD that month

#### Scenario: The rest of this month
- **WHEN** today is 13 December, with 18 of December's 31 days left
- **THEN** the first month end takes 18/31 of the everyday spending, set-aside and money to investments, and only the bills and income due after today

#### Scenario: A bill less often than monthly
- **WHEN** home insurance of 1,184.00 USD, recurring every year, is next due in March
- **THEN** the cash line names Home insurance and its amount at March

### Requirement: 14.9 Each month shows spending by kind against income
The app SHALL give for each of the 12 whole months before the current one its Scheduled, Everyday and One-time spending and its income as posted, and for the current month and the 5 after it the bills and income due in the month with a usual month's everyday spending and set-aside.

**Traces to:** 14, 14.1
**Verified by:** Test: `tests/test_usual_month.py::test_months_by_kind`

#### Scenario: A past month and a month ahead
- **WHEN** the owner looks at February past and March ahead
- **THEN** February shows its spending of each kind as posted, and March shows the bills due in March, the usual everyday spending and the set-aside, marked as ahead

### Requirement: 14.10 The Monthly view shows the usual month and what it leaves
The Projections › Monthly view SHALL show a usual month's income, spending with its Essential part, left over, set-aside and cushion; each month by kind against income; the usual month as steps from income to cash growth with a switch to a table; cash for the next 12 months; and the One-time costs of the last 12 months.

**Traces to:** 14, 7
**Verified by:** Test: `ui/src/screens/MonthlyScreen.test.tsx::shows the usual month, the cushion, cash ahead and one-time costs`

#### Scenario: The view is opened
- **WHEN** the owner opens Projections › Monthly
- **THEN** the view shows the figures, the months by kind, the steps of a usual month split into Essential and Discretionary, cash for the next 12 months with a line at 3 months of essentials, the cushion against the usual 3 to 6 months, and the one-time costs

#### Scenario: The steps as a table
- **WHEN** the owner switches the usual month to Table
- **THEN** the same six kinds of spending show as rows with income, left over, money to investments and cash growth

#### Scenario: Small one-time costs
- **WHEN** the last 12 months hold 14 One-time payments under 250.00 USD in Gifts
- **THEN** they show as one row, Gifts, with their count and total, below the costs of 250.00 USD or more listed one by one, largest first

### Requirement: 14.11 Investments and retirement grow at the market return
The app SHALL grow the Brokerage and the Retirement totals each month at (1 + R)^(1/12) − 1 for the yearly market return R, adding each month the money put into that type, taken as in requirement 14.6.

**Rationale:** Contributions continue at the last 12 months' level (decided 2026-12-15).
**Traces to:** 14, 12.12
**Verified by:** Test: `tests/test_long_term.py::test_investments_grow`

#### Scenario: Growth alone
- **WHEN** Brokerage holds 100,000.00 USD, nothing was put in, and the expected return is 7.5% a year
- **THEN** Brokerage is 107,500.00 USD in 12 months, to within 1.00 USD

#### Scenario: With contributions
- **WHEN** 7,000.00 USD was put into Retirement accounts over the 12 whole months before this one
- **THEN** 583.33 USD is added to Retirement every month ahead

#### Scenario: Left over goes to investments
- **WHEN** the owner has chosen that money left over goes to investments
- **THEN** each month's cash growth above 0.00 USD is added to Brokerage instead of cash

### Requirement: 14.12 Homes grow at their area's growth
The app SHALL carry each property's value forward as today's value × (1 + g)^(months ÷ 12), to the cent, with g its area's typical yearly growth.

**Traces to:** 14, 13.15
**Verified by:** Test: `tests/test_long_term.py::test_homes_grow`

#### Scenario: A home
- **WHEN** a home is worth 420,000.00 USD today and its area's typical growth is 1.0% a year
- **THEN** it is worth 441,424.22 USD in 5 years

### Requirement: 14.13 Loans follow their schedule and other balances hold level
The app SHALL carry each loan's balance forward on its schedule to 0.00 USD in the month it is paid off, and hold each card, other account and loan without a schedule at its latest balance.

**Rationale:** Cards are paid each month; a loan without a known schedule cannot be run forward.
**Traces to:** 14, 13.20, 13.22
**Verified by:** Test: `tests/test_long_term.py::test_loans_and_cards`

#### Scenario: A mortgage
- **WHEN** the mortgage is paid off in November 2042 on its schedule
- **THEN** it owes its scheduled balance at each month end until then, and 0.00 USD after

#### Scenario: A card
- **WHEN** a card owes 1,864.00 USD today
- **THEN** it owes 1,864.00 USD at every month end ahead

### Requirement: 14.14 Cash carries income less spending forward
The app SHALL carry cash forward each month by a usual month's income raised by the raise, less its other spending and each loan's escrow raised by inflation, each for every whole year passed, less each loan's principal and interest until paid off and the money to Brokerage.

**Rationale:** A fixed-rate payment stops when the loan is paid off; the escrow's tax and insurance go on and rise.
**Traces to:** 14, 13.21
**Verified by:** Test: `tests/test_long_term.py::test_cash_carried_forward`

#### Scenario: The second year
- **WHEN** a usual month's income is 6,000.00 USD and its spending other than loan payments 4,000.00 USD, with raises of 3.5% and inflation of 2.5% a year
- **THEN** from month 13 to month 24 ahead, income is 6,210.00 USD and that spending 4,100.00 USD a month

#### Scenario: The mortgage is paid off
- **WHEN** the mortgage's principal and interest are 1,251.36 USD and its escrow 398.64 USD, and it is paid off in November 2042
- **THEN** from December 2042 the 1,251.36 USD is no longer taken, and the escrow, raised by inflation, still is

#### Scenario: Cash runs out
- **WHEN** the cash carried forward falls below 0.00 USD
- **THEN** it is shown below 0.00 USD, and the view names the year it first does

### Requirement: 14.15 The range runs from the low to the high assumptions
The app SHALL carry every part forward three times: expected, with the expected market return and each area's typical growth; low, with the low return and each area's slowest growth; and high, with the high return and each area's fastest growth, income and spending being the same in all three.

**Traces to:** 14, 13.15
**Verified by:** Test: `tests/test_long_term.py::test_low_and_high`

#### Scenario: In 20 years
- **WHEN** the low, expected and high returns are 4.5%, 7.5% and 9.5% a year
- **THEN** net worth in 20 years is shown as the expected figure with the low and the high figures as its range, and the low is not above the expected nor the expected above the high

### Requirement: 14.16 Figures ahead are in future dollars with today's dollars beside them
The app SHALL show each figure ahead in the dollars of its day, and beside it in tables and on hover its value in today's dollars, the figure ÷ (1 + inflation)^(months ahead ÷ 12), to the cent.

**Rationale:** Future dollars are what the accounts will say; today's dollars show what they will buy (decided 2026-12-15).
**Traces to:** 14, 4
**Verified by:** Test: `tests/test_long_term.py::test_todays_dollars`

#### Scenario: Ten years ahead
- **WHEN** net worth in 10 years is 1,000,000.00 USD and inflation is 2.5% a year
- **THEN** it is shown as 1,000,000.00 USD, with 781,198.40 USD in today's dollars beside it

### Requirement: 14.17 A part that cannot be carried forward is named
The app SHALL hold at its latest value, and name in the view, each loan without a schedule and each property without growth figures.

**Traces to:** 14
**Verified by:** Test: `tests/test_long_term.py::test_parts_held_level`

#### Scenario: A home without an index
- **WHEN** a second home has no index and so no growth figures
- **THEN** it is held at today's value and the view says so by name

### Requirement: 14.18 The Long term view shows where net worth is heading
The Projections › Long term view SHALL show net worth today and in 5, 10 and 20 years with its range, the year the mortgage is paid off, net worth over 5, 10 or 20 years as the owner chooses with its low and high lines, the assumptions used, each part on its own chart on one scale, and a table of the parts.

**Traces to:** 14, 7
**Verified by:** Test: `ui/src/screens/LongTermScreen.test.tsx::shows net worth ahead with its range, each part and the table`

#### Scenario: The view is opened
- **WHEN** the owner opens Projections › Long term
- **THEN** the view shows 20 years, the figures for today and 5, 10 and 20 years each with its range, the net worth chart with low and high lines, a chart for each of cash, investments, retirement, homes and loans on one scale, and a table of the parts today and in 5, 10 and 20 years

#### Scenario: A shorter horizon
- **WHEN** the owner chooses 5Y
- **THEN** the charts run from today to 5 years ahead

#### Scenario: Before tax
- **WHEN** the view shows investments and retirement
- **THEN** it says the figures are before tax

### Requirement: 14.19 Settings › Assumptions holds the projections' assumptions
Settings › Assumptions SHALL hold the yearly market return low, expected and high, income raises and inflation, each a percent a year to 2 decimal places starting at 4.5, 7.5, 9.5, 3.5 and 2.5, and whether money left over stays in cash or goes to investments, starting in cash, with a way to put back the defaults.

**Traces to:** 14, 11.8
**Verified by:** Test: `tests/test_projections_api.py::test_assumptions`, `ui/src/screens/AssumptionsScreen.test.tsx::holds the projections' assumptions`

#### Scenario: The accepted values
- **WHEN** the owner enters the assumptions
- **THEN** each return is accepted from −20% to 30%, raises from −10% to 20% and inflation from 0% to 20%

#### Scenario: Changed and kept
- **WHEN** the owner sets the expected return to 6.5% and saves
- **THEN** it is kept in the open profile, and both Projections views use it

#### Scenario: Out of order
- **WHEN** the owner sets the low return above the expected
- **THEN** the app refuses and says the low return must not be above the expected

#### Scenario: Defaults put back
- **WHEN** the owner chooses to put back the defaults
- **THEN** the projections' assumptions return to 4.5%, 7.5%, 9.5%, 3.5%, 2.5% and in cash, and the tax rates are unchanged

### Requirement: 14.20 Projections are worked out on the PC and not kept
The app SHALL work out the projections on each request from the data the open profile holds, storing none of their figures and making 0 requests outside the PC.

**Rationale:** Figures worked out fresh follow every refresh and every change the owner makes, and nothing about the owner's plans leaves the PC.
**Traces to:** 14, 2, 11.8
**Verified by:** Test: `tests/test_projections_api.py::test_projections_stay_local`

#### Scenario: Both views are asked for
- **WHEN** the screen asks for the Monthly and the Long term figures
- **THEN** the engine answers from the open profile, writes nothing, and contacts nothing outside the PC

### Requirement: 14.21 The cash chart marks the months with bills beyond the usual by their total
The Monthly cash chart SHALL mark each month with bills beyond the usual month by a dot sized by their total, and name those bills, with their amounts and total, only in the box that follows the pointer.

**Rationale:** Names beside the line ran into each other (#67; round 9, option C).
**Traces to:** 14, 14.10, 7.23
**Verified by:** Test: `ui/src/charts/charts.test.tsx::marks the months with bills beyond the usual by their total`

#### Scenario: Two bills in one month
- **WHEN** August 2027 holds a tuition payment of 3,200.00 USD and a cabin booking of 950.00 USD, and the cash at the end of August is 77,066.00 USD
- **THEN** the chart writes neither name, and pointing at August shows the month, cash 77,066.00 USD, both bills with their amounts, and "Beyond the usual month -4,150.00 USD"

#### Scenario: Dots sized by the month's total
- **WHEN** January, April, July and October each hold a water bill of 186.00 USD and August holds bills of 4,150.00 USD
- **THEN** August's dot is the largest, the four water months' dots are the same size, and no dot is smaller than the smallest dot of the style guide

#### Scenario: Many long names close together
- **WHEN** 5 bills with names of over 20 characters fall in 3 months next to each other
- **THEN** no text on the chart overlaps other text
