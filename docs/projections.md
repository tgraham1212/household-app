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
- **Tests:** `tests/test_categories.py`; each piece of #15 adds its own

## Monthly

To be written by piece B of #15: the kinds of spending, a usual month, the set-aside, the
cushion, months by kind and cash ahead (Calc 18).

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

## The settings

To be written by piece A of #15: each category's Essential and Everyday settings, and the
assumptions in Settings › Assumptions with their defaults and limits.

## Where it shows on the screen

To be written by pieces D and E of #15.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
