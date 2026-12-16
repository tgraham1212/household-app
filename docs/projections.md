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

To be written by piece A of #15: each category's Essential and Everyday settings, and the
assumptions in Settings › Assumptions with their defaults and limits.

## Where it shows on the screen

| View | Where | Screen |
|---|---|---|
| Long term | Projections › Long term | `ui/src/screens/LongTermScreen.tsx`, drawn with `ui/src/charts/RangeLine.tsx` |

Piece D of #15 adds the Monthly row.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
