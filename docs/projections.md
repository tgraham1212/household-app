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
