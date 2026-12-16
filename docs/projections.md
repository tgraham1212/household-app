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

To be written by piece C of #15: each part's growth, the range, today's dollars and the parts
held level (Calc 19).

## The settings

To be written by piece A of #15: each category's Essential and Everyday settings, and the
assumptions in Settings › Assumptions with their defaults and limits.

## Where it shows on the screen

| View | What it shows |
|---|---|
| Projections › Monthly | A usual month's income, spending, left over, set-aside and cushion; each month by kind against income, with 5 months ahead; the usual month as steps or a table; cash for the next 12 months with a line at 3 months of essentials; the cushion against the usual 3 to 6 months; and the one-time costs of the last 12 months with their total |

Piece E of #15 adds the Long term row.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
