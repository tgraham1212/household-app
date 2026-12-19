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
  `engine/household/real_estate/records.py` (adding, changing and removing a property),
  `engine/household/real_estate/reading.py` (home values in a refresh),
  `engine/household/real_estate/views.py` (the answers for Net worth, Debts and Real estate),
  `engine/household/storage/migrations/005_real_estate.sql` and
  `engine/household/storage/migrations/006_loan_terms.sql` (where it is stored),
  `engine/household/calculations/loans.py` (a loan's payment, schedule and past balances,
  Calc 15), `engine/household/calculations/home_values.py` (home values and growth, Calc 16),
  `engine/household/calculations/net_worth_history.py` (net worth at each month end and what
  moved it, Calc 17), `engine/household/calculations/net_worth.py` (net worth today, Calc 9)
- **Runs:** home values are read during a refresh you start; every other figure is worked
  out each time a view is opened, on what the profile holds then
- **Tests:** `tests/test_real_estate.py`, `tests/test_real_estate_api.py`, `tests/test_assets_api.py`, `tests/test_home_values.py`, `tests/test_privacy.py`, `tests/test_read_only.py`,
  `tests/test_secrets.py`, `tests/test_layout.py`,
  `tests/test_loans.py`, `tests/test_net_worth_history.py`, `tests/test_overview.py`

## Where the data comes from

- **Your accounts,** from Plaid (`docs/connected-accounts.md`): each refresh records every
  account's balance, and brings in up to 24 months of transactions. A loan also gives its
  rate, next payment and maturity date, and its original amount and term. Some lenders give
  no maturity date; the original amount and term then stand in for it.
- **Your investments' values over time,** rebuilt from their trades and market prices
  (`docs/investments.md`).
- **Each home's value today,** from RentCast's estimate for its address, at most once a month
  per home during a refresh, or your own figure if you chose that.
- **How values in your area moved,** from Zillow's monthly index of typical home values, by
  ZIP code, read once a month during a refresh.

## How it is worked out

Each figure is in `docs/calculations.md`:

- **Net worth today** (Calc 9): every account's latest balance, cards and loans owed, plus
  each home's value. A home or account with no figure known is named, not counted as 0.
- **A loan** (Calc 15): its monthly principal and interest from its balance, rate and
  maturity, or, when the lender gives no maturity date, the lender's payment from its
  original amount and term; the rest of the payment is escrow; principal and interest by year until it is
  paid off; and its past balances, worked back one payment at a time.
- **A home's past values** (Calc 16): today's value moved back along its area's index; and
  the slowest, typical and fastest 10-year growth the area has had.
- **Net worth over time** (Calc 17): bank and card balances worked back from their
  transactions, investments from their rebuilt values, loans and homes as above, at each
  month end; and each month's change split into saved, markets and home values. An account
  or home held at a fixed figure for part of the time is named.

## Setting it up

1. Make a free account at RentCast, create an API key on its Developer plan, and turn the
   plan on in RentCast's API dashboard. RentCast asks for a card even for the free plan,
   and refuses the key until the plan is on; a refresh then says "RentCast's API plan is
   not active". The app stops at 10 requests a month, well inside the 50 free ones.
2. Add the key with `uv run python -m tools.set_rentcast_key`. It asks for the key without
   showing it and keeps it in Windows Credential Manager (`docs/privacy.md`).
3. Add each home in Settings › Real estate, link its loan, and refresh.

## In a refresh

Home values are read only during a refresh, which you start or which starts when you sign
in or unlock, of a profile with at least one connection, after the accounts and market prices (`docs/connected-accounts.md`). Opening a
view or saving a property sends nothing.

- **RentCast** is asked for a property valued by RentCast that holds no estimate for its
  current address from the last 30 days, oldest estimate first. A corrected address is
  asked again. Each request is counted on this PC, in `settings.json`, before it is sent;
  the app stops at 10 a month (RentCast's free tier is 50), and names each property left
  to the next month. Settings › Status shows the count.
- **Zillow's ZIP code file** is read when a property's ZIP code has no index yet, or from
  the 17th of a month when the newest month held ends before the previous month: Zillow
  adds each month around the 16th. It is read at most once a day. Its metro file is read
  too when a ZIP code is missing from the file or lacks the early months.
- **When something fails,** the estimates and index already held are kept, everything else
  the refresh read is stored, and the result says what was not read:

| What happened | The result says | Then |
|---|---|---|
| No RentCast key on this PC | Home values were not read: no RentCast key is held on this PC. | Nothing is sent to RentCast |
| RentCast has no estimate for an address | RentCast has no estimate for <property>. | The next property is asked |
| The key's API plan is not turned on | RentCast's API plan is not active. Turn it on in RentCast's API dashboard. | No more requests this refresh |
| RentCast refuses the key | RentCast refused the key. | No more requests this refresh |
| RentCast asks the app to slow down | RentCast asked the app to slow down. | No more requests this refresh |
| RentCast cannot be reached | RentCast could not be reached. | No more requests this refresh |
| The month's 10 requests are used | The app's limit of 10 RentCast requests this month is reached; <properties> will be read in <next month>. | Asked next month |
| Zillow cannot be reached | Zillow could not be reached. | Asked again at the next refresh |
| Zillow's file is not where it was | Zillow's file was not found. | Asked again at the next refresh; the address is in `sources/zillow.py` |

## Where it is stored

Inside your encrypted profile, in the tables layout 5 adds (`005_real_estate.sql`). An
address says where you live, so none of this is kept anywhere else. Layout 6
(`006_loan_terms.sql`) adds each loan's original amount (in whole cents) and its term (in
months; "30 year" is kept as 360) to `loan_details`, the loan details Plaid gives
(`docs/connected-accounts.md`).

| Table | What it holds |
|---|---|
| `properties` | Each home you add in Settings › Real estate: its name, use (primary residence or second home), street, city, state and ZIP code, the beds, baths, square feet and month bought you gave, where its value comes from (a RentCast estimate or your own figure), your figure, and the loan account it is linked to. Only your own changes write it; a refresh never does. |
| `home_estimates` | Each estimate RentCast gave, with its date, the address it was for (so a corrected address is asked again), and its low and high figures, in whole cents. |
| `home_index` | Zillow's typical home value of each of your ZIP codes, and of a metro area where a ZIP code lacks months, one record per month, as the exact decimal Zillow gives. |
| `zip_metros` | The metro area chosen for each ZIP code, so the same one is used every time. |

Past balances, loan schedules, past home values and growth figures are worked out each time
a view is opened, from what these tables and your accounts hold, and never stored.

## Where it shows on the screen

Every view asks again when a refresh ends or a property is saved.

| View | Filters | What it shows |
|---|---|---|
| Assets › Net worth | 1Y, 2Y or All | Net worth today, its change over the period, and how much of that change was saved, came from markets and came from home values. Net worth at each month end as a line, dashed while some accounts are estimated before their first known figures (held at an earliest balance, or valued at a first known price), with one key naming them. What moved it each month, as bars for each part and a short line at the net change. Each kind of asset and debt at month ends, with net worth below. "Home values: Zillow" when a property's ZIP code has an index |
| Assets › Debts | | Each loan, the one linked to the primary residence first: what is owed, its rate, its payment as principal and interest plus escrow, its next due date and the month it is paid off, over its principal and interest for each year until then. Then each credit card, and the cards' total |
| Settings › Real estate | | Each property's value source, RentCast's estimate or your own; its value, its latest RentCast estimate and that estimate's date, what is owed on its linked loan, its equity and its ZIP code's typical yearly growth; then its fields, with Save and Remove. Add a property opens a blank one below. "Home values: Zillow" when an index is held |
| Settings › Status | | The requests sent to RentCast from this PC this month, beside RentCast's 50 free and the app's stop at 10 |

## What leaves your PC

RentCast is sent a property's address, and Zillow is sent nothing. The details are in
"What leaves your PC" in `docs/privacy.md`.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
