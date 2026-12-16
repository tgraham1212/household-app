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

To be written by piece C of #15: each part's growth, the range, today's dollars and the parts
held level (Calc 19).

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

To be written by pieces D and E of #15.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
