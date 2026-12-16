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

To be written by piece A of #15: each category's Essential and Everyday settings, and the
assumptions in Settings › Assumptions with their defaults and limits.

## Where it shows on the screen

To be written by pieces D and E of #15.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
