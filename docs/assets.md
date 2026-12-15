# Assets

The Assets tab shows what you own and what you owe over time: your net worth month by month
and what moved it (Net worth), your mortgage and cards with how each loan is paid off
(Debts), and in Settings › Real estate, the homes you own with their values. Home values come
from RentCast, an estimate for your own address, moved through the past by Zillow's index of
typical home values in your area. Nothing here can change anything at a bank or lender
(`docs/read-only.md`).

- **Code:** `engine/household/sources/rentcast.py` (reading an estimate from RentCast),
  `engine/household/sources/zillow.py` (reading Zillow's home value index),
  `tools/set_rentcast_key.py` (adding the RentCast key),
  `engine/household/storage/migrations/005_real_estate.sql` (where it is stored),
  `engine/household/calculations/loans.py` (a loan's payment, schedule and past balances,
  Calc 15), `engine/household/calculations/home_values.py` (home values and growth, Calc 16),
  `engine/household/calculations/net_worth_history.py` (net worth at each month end and what
  moved it, Calc 17)
- **Runs:** home values are read during a refresh you start; every other figure is worked
  out each time a view is opened, on what the profile holds then
- **Tests:** `tests/test_real_estate.py`, `tests/test_home_values.py`, `tests/test_privacy.py`, `tests/test_read_only.py`,
  `tests/test_secrets.py`, `tests/test_layout.py`,
  `tests/test_loans.py`, `tests/test_net_worth_history.py`

## Where it is stored

Inside your encrypted profile, in the tables layout 5 adds (`005_real_estate.sql`). An
address says where you live, so none of this is kept anywhere else.

| Table | What it holds |
|---|---|
| `properties` | Each home you add in Settings › Real estate: its name, use (primary residence or second home), street, city, state and ZIP code, the beds, baths, square feet and month bought you gave, where its value comes from (a RentCast estimate or your own figure), your figure, and the loan account it is linked to. Only your own changes write it; a refresh never does. |
| `home_estimates` | Each estimate RentCast gave, with its date, the address it was for (so a corrected address is asked again), and its low and high figures, in whole cents. |
| `home_index` | Zillow's typical home value of each of your ZIP codes, and of a metro area where a ZIP code lacks months, one record per month, as the exact decimal Zillow gives. |
| `zip_metros` | The metro area chosen for each ZIP code, so the same one is used every time. |

Past balances, loan schedules, past home values and growth figures are worked out each time
a view is opened, from what these tables and your accounts hold, and never stored.

## What leaves your PC

RentCast is sent a property's address, and Zillow is sent nothing. The details are in
"What leaves your PC" in `docs/privacy.md`.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
