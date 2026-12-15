# Assets

The Assets tab shows what you own and what you owe over time: your net worth month by month
and what moved it (Net worth), your mortgage and cards with how each loan is paid off
(Debts), and in Settings › Real estate, the homes you own with their values. Home values come
from RentCast, an estimate for your own address, moved through the past by Zillow's index of
typical home values in your area. Nothing here can change anything at a bank or lender
(`docs/read-only.md`).

- **Code:** `engine/household/sources/rentcast.py` (reading an estimate from RentCast),
  `engine/household/sources/zillow.py` (reading Zillow's home value index),
  `tools/set_rentcast_key.py` (adding the RentCast key)
- **Runs:** home values are read during a refresh you start; every other figure is worked
  out each time a view is opened, on what the profile holds then
- **Tests:** `tests/test_real_estate.py`, `tests/test_home_values.py`, `tests/test_privacy.py`, `tests/test_read_only.py`,
  `tests/test_secrets.py`

## What leaves your PC

RentCast is sent a property's address, and Zillow is sent nothing. The details are in
"What leaves your PC" in `docs/privacy.md`.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
