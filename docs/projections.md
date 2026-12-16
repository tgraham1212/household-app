# Projections

The Projections tab shows where the household is heading. Monthly shows a usual month: what
comes in, what goes out by kind, what is left over, how many months the cash would last, and
cash over the next 12 months. Long term shows net worth and each of its parts over 5, 10 or
20 years, with a low and a high range and the figures in today's dollars. The assumptions
behind them are in Settings › Assumptions. Nothing here is stored: every figure is worked out
when a view is opened, and nothing here can change anything at a bank or lender
(`docs/read-only.md`).

- **Code:** `engine/household/projections/__init__.py` (a refused projections request),
  `engine/household/projections/settings.py` (the assumptions and each category's settings),
  `engine/household/projections/views.py` (the answers for Monthly and Long term),
  `engine/household/calculations/usual_month.py` (a usual month and cash ahead, Calc 18),
  `engine/household/calculations/long_term.py` (the long term, Calc 19),
  `ui/src/screens/MonthlyScreen.tsx`, `ui/src/screens/LongTermScreen.tsx`
- **Runs:** each time a view is opened, on what the profile holds then
- **Tests:** `tests/test_usual_month.py`, `tests/test_long_term.py`, `tests/test_projections_api.py`,
  `tests/test_categories.py`, `tests/test_layout.py`

## Monthly

`GET /api/projections/monthly` answers what a usual month looks like and what the next 12
months hold. It is worked out from the open profile each time (Calc 18,
`calculations/usual_month.py`; the answer is put together in `projections/views.py`).

- **Kinds.** Each posted spending transaction is Scheduled when its vendor's money out is
  recurring (Calc 6, the owner's marks included), otherwise Everyday when its category is
  Everyday, otherwise One-time. A payment with no category yet is One-time and Discretionary.
  Essential or Discretionary comes from the category's setting in Settings › Categories.
- **A usual month.** Income is the recurring money in and Scheduled spending the recurring
  money out, each at its amount over a year divided by 12. Everyday is each Everyday
  category's usual month (the median of up to 12 whole months, as on the Overview). The
  set-aside for one-time costs is the One-time spending of those months divided by their
  number. Left over is income less all three; to investments is the money put into Brokerage
  accounts over the same months (Retirement contributions do not count), and cash grows by
  what is left after that. `months_used` says how many whole months all this rests on; with
  none, these figures are not known and the answer leaves them empty.
- **Loan payments.** A loan whose payment matches no recurring money out to within 1% is
  added as a monthly Scheduled Essential bill, and named in `added_loans`, so a payment
  counted twice or missed can be seen.
- **Cushion.** The checking and savings balances divided by a usual month's Essential
  spending, in months; `line` is three months of it.
- **Each month.** The 12 whole months before this one (fewer when history is shorter) with
  their Scheduled, Everyday and One-time spending and income as posted, then this month and
  the next 5 with the bills and income due, the usual everyday spending and the set-aside,
  marked as ahead.
- **Cash ahead.** Cash today, then at each of the next 12 month ends: the one before plus
  income due and less bills due after today, less everyday spending, set-aside and money to
  investments (the first month's share is the days left over the days in the month). Bills
  every three months or every year are named where they fall.
- **One-time costs.** Each One-time cost of 250.00 or more, then the smaller ones grouped by
  category, with a total that equals all the One-time spending of the months used.

Amounts are whole minor units with a currency, and percents and months are rounded to 0.1.

On the screen (Projections › Monthly), from the top:

- Five figures: income in a usual month, spending with its Essential part, what is left over
  with its percent of income, the one-time set-aside a month, and the cushion in months.
- **Each month:** a column for each of the last 12 whole months and this month with the 5 after
  it, split into Scheduled bills, Everyday and One-time, with income as a line across them. The
  months ahead are fainter and marked "ahead".
- **A usual month:** steps from income down to what the cash grows by: the three essential
  kinds, what that leaves ("Essentials covered"), the three discretionary kinds, "Left over",
  "Moved to investments" and "Cash grows by". Steps or Table switches between the chart and
  the same rows as a table. A loan whose payment was added as a bill is named under it.
- **Cash, the next 12 months:** a line from today, a dashed line at 3 months of essentials, and
  the bills paid every three months or every year named where they fall due.
- **Cushion:** a bar of the months cash covers against the usual 3 to 6 months. Past 9 months
  the scale grows in steps of 3, so a large cushion is not cut short.
- **One-time costs:** each cost of 250.00 or more, largest first, then the smaller ones grouped
  by category with their count, and the total.

With no whole month of history the view says so in one line and shows nothing else.

## Long term

Long term answers where net worth is heading: its value today and at the end of each of the
next 20 years (21 points), and each of its parts (cash, investments, retirement, homes,
debts and other). Every figure comes in three runs, expected, low and high, and with its
value in today's dollars. It is worked out when the view is opened (Calc 19) and nothing is
kept.

**Where each part starts.** Cash is the checking and savings balances, investments the
Brokerage accounts and retirement the Retirement accounts (as set in Settings), other the
accounts that are none of these, and debts the loans and cards owed, shown as negative.
Today's figures are those of net worth (Calc 9), so the first point equals the Assets view.

**How each part moves, month by month.**

- *Investments and retirement* grow at the yearly market return, taken as a monthly rate, and
  the money put in each month is added: the Brokerage money comes out of cash, the
  Retirement money does not, as it comes straight from pay. Both continue at the level of
  the usual month (the last 12 whole months).
- *Cash* adds the usual month's income, raised by the yearly raise, and takes away its
  other spending and each loan's escrow, raised by inflation, each for every whole year
  passed. Each loan's principal and interest are fixed and stop when it is paid off; the
  escrow goes on. If Settings › Assumptions says money left over goes to investments, each
  month's growth in cash goes to Brokerage instead.
- *Homes* grow at the typical yearly growth of their area (Calc 16).
- *Loans* follow their schedule (Calc 15) to nothing. *Cards*, *other accounts*, and any
  loan without a schedule stay at today's figure.

**The range.** Low uses the low market return and each area's slowest growth; high the high
return and fastest growth. Income, spending, cash, debts and other are the same in all
three, so the range is the market's and the housing market's alone.

**Today's dollars.** A figure ahead is shown in the dollars of its day, and beside it its
value in today's dollars: the figure divided by (1 + inflation) for each year ahead.

**What the answer also holds.** The assumptions used, the usual month's income and spending,
what goes into investments and retirement in a year, the month the mortgage is paid off, the
first year cash falls below zero, and the parts held level and why: a loan without a
schedule, or a home whose area has no growth figures. With no whole month of history there is
no usual month: cash is held and nothing is put into investments, and the answer's usual
month is empty.

Figures are before tax, and steady from year to year, so the range is the only sign that
markets rise and fall.

On the screen (round 5 B), the view opens on 20 years; a choice of 5Y, 10Y or 20Y cuts the
charts to that many years, while the figures and the table keep their fixed columns (today,
5, 10 and 20 years). From the top:

- **Figures:** net worth today, then in 5, 10 and 20 years each with its low to high range,
  the year the mortgage is paid off, and, only when it happens, the year cash first falls
  below zero.
- **Net worth:** the expected line with a low line, a high line and the band between them,
  and a marker on the year the mortgage is paid off. Pointing at a year gives the year, the
  expected, low and high figures and the expected in today's dollars.
- **Assumptions:** one line of what the answer used (market return low, expected and high,
  raises, inflation, spending held level, what is put into investments and retirement, and
  where money left over goes), with a link to Settings › Assumptions.
- **Each part:** cash, investments, retirement, homes and loans, each on its own small chart
  and all on one scale. Loans are drawn as the amount owed, so the mortgage falls to the
  baseline when it is paid off. The panel says once that investments and retirement are
  before tax.
- **By part:** a table of every part today and in 5, 10 and 20 years with the expected
  figure and its value in today's dollars beneath it, and net worth under the parts. Other
  appears only when it is not nothing. Parts held level are named under the table, as is
  Zillow when a home's growth follows its index.

## The settings

Two kinds of setting are kept in the profile on this PC. Nothing about them is sent
anywhere.

**Each category's Essential and Everyday settings** (Settings › Categories). A spending
category is Essential or Discretionary, and Everyday or not; the starting values and how they
are changed are in `docs/cash-flow.md`. Both views read them through `category_flags`.

**The assumptions** (Settings › Assumptions), each a percent a year to 2 decimal places, kept
as exact text like the tax rates:

| Assumption | Starts at | Accepted |
|---|---|---|
| Market return, low | 4.5 | -20 to 30 |
| Market return, expected | 7.5 | -20 to 30 |
| Market return, high | 9.5 | -20 to 30 |
| Income raises | 3.5 | -10 to 20 |
| Inflation | 2.5 | 0 to 20 |
| Money left over | stays in cash | cash or investments |

The low return must not be above the expected, and the expected must not be above the high.
A value out of range, with more than 2 decimal places, or out of order is refused with a
plain message and nothing is changed. A value left out of a change stays as it was. "Put back
the defaults" returns all six to the starting values and does not touch the tax rates; the
tax rates' own defaults do not touch these. Both views read them through `assumptions`.

## Where it shows on the screen

| View | What it shows |
|---|---|
| Projections › Monthly | A usual month's income, spending, left over, set-aside and cushion; each month by kind against income, with 5 months ahead; the usual month as steps or a table; cash for the next 12 months with a line at 3 months of essentials; the cushion against the usual 3 to 6 months; and the one-time costs of the last 12 months with their total |
| Projections › Long term | Net worth today and in 5, 10 and 20 years with its low and high range, and when the mortgage is paid off, for 5, 10 or 20 years chosen; net worth as a line with its range, the year and today's dollars on hover; the assumptions used in one line, with a link to Settings › Assumptions; each part on its own small chart on one scale, before tax for investments and retirement; each part by year as a table with today's dollars; the parts held level named under it |

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
