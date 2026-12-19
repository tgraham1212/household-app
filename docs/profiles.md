# Profiles

A profile is one complete, separate set of financial data. The app opens one profile at a
time and shows only that profile's data. You might keep one profile for your household and
another for someone else's finances, and the built-in `demo` profile holds invented data for
trying things out.

- **Code:** `engine/household/profiles.py` (list, create, open, set a new password),
  `engine/household/storage/__init__.py` (the profile's database, held in memory),
  `engine/household/storage/migrations/001_initial.sql`,
  `engine/household/storage/migrations/002_connected_accounts.sql`,
  `engine/household/storage/migrations/003_cash_flow.sql`,
  `engine/household/storage/migrations/004_investments.sql`,
  `engine/household/storage/migrations/005_real_estate.sql`,
  `engine/household/storage/migrations/006_loan_terms.sql`,
  `engine/household/storage/migrations/007_projections.sql`,
  `engine/household/storage/migrations/008_statement_import.sql`,
  `engine/household/storage/migrations/009_last_refresh.sql` and
  `engine/household/storage/migrations/010_fund_kinds.sql` (the database layout),
  `engine/household/demo.py` (the demo data), `tools/seed_demo.py`
- **Runs:** at sign-in, and from the `household profile` and `household demo` commands
- **Tests:** `tests/test_profiles.py`, `tests/test_layout.py`, `tests/test_demo_profile.py`,
  `tests/test_launcher.py`

## Where the data is stored

Each profile is a single encrypted file named after the profile, in
`%APPDATA%\HouseholdApp\profiles\`. The profile `home` is the file `home.household`. It
opens only with the profile's password or its recovery key; how it is protected is
described in `docs/profile-protection.md`. Copies of it, restoring one, and moving a profile
to another PC are described in `docs/backups.md`.

Two small files sit beside the profiles folder, in `%APPDATA%\HouseholdApp\`:

| File | Holds |
|---|---|
| `settings.json` | The name of the profile used last, so the sign-in screen offers it first. |
| `attempts.json` | For each profile, how many wrong passwords were typed in a row and when the last one was. This is what the wait after a wrong password is counted from. |

Neither holds a password, a key or a figure. None of this is inside the project folder. See
`docs/privacy.md`.

## Commands

Run these from the project folder.

```powershell
uv run household profile list                   # list profiles; the one used last is marked
uv run household profile create home            # create an empty profile named "home"
uv run household profile new-recovery-key home  # replace the recovery key of "home"
uv run household demo                           # rebuild the demo profile
```

`profile create` asks for the new password twice, without showing it, and then prints the
profile's recovery key. The key is shown that once and kept nowhere by the app, so write it
down before closing the terminal. `profile new-recovery-key` asks for the profile's password
and prints a new key; the earlier key stops working.

A profile is chosen and opened on the sign-in screen, with its password. The earlier
`profile open` command was removed, and says so if it is run.

A profile name is 1 to 40 characters: letters, digits, hyphen and underscore. Other
characters are refused because the name becomes a file name. Names differing only in
capital letters count as the same profile.

## Files from before profiles were encrypted

Earlier versions of the app kept each profile as an ordinary database file ending in `.db`.
The app no longer opens those. `uv run household profile list` names any that are still in
the profiles folder and says they were not opened. Only the demo profile ever existed in
that form, and rebuilding the demo removes its old `demo.db`.

## The demo profile

The demo profile is invented data, down to the names of its institutions and securities:

| Account | Kind | Institution | Holds |
|---|---|---|---|
| Everyday Checking | checking | Lakeshore Bank | 18 months of pay, mortgage payments, bills and card payments, and the 6 months before them as one import from a bank's file, so Settings › History shows both colours and Remove the import can be tried (`docs/statement-import.md`) |
| Rainy Day Savings | savings | Lakeshore Bank | A monthly transfer in, and interest |
| Rewards Card | credit card | Summit Card Services | Subscriptions on fixed days of the month, groceries, a weekly market, dining, fuel and shopping, paid in full each month; this month's payment is still to come; statement details |
| Retirement Account | investment, reported as `ira` | Northfield Investments | 5 positions (4 funds and a money market fund for its cash); each month a contribution that buys each fund, a dividend every third month, 3 sales and 1 transfer of shares in |
| Home Loan | loan | Lakeshore Bank | A mortgage that is paid down each month; its rate and next payment |
| Brokerage Account | investment, reported as `brokerage` | Northfield Investments | 7 positions (`NFTSX`, 5 invented stocks and the money market fund); a deposit each month, 12 buys of 6 stocks and 14 sales |
| Store Card | credit card | Pine Credit | 186.40 owed at every month's record, with no transactions; its own due date (8 January) and statement details, so Debts lists two cards |

It also holds two homes, in Settings › Real estate (`docs/assets.md`), in the invented ZIP
code `00000` of the invented city Exampleton, state `ZZ`:

| Property | Use | Value | Loan |
|---|---|---|---|
| Home | primary residence, bought May 2018 | RentCast's estimate of 431,500.00 from 1 December 2026, 12 days before the last day, so a refresh would not ask again | Home Loan |
| Cabin | second home, bought March 2026 | Its own value of 245,000.00; RentCast estimates of 232,000.00 (June 2026) and 238,000.00 (November 2026) beside it | None |

The ZIP code's home value index runs monthly from November 2014 to November 2026, 145
months: an invented walk from the seed, rising 8% a year to 2016, about 4 1/2% after, and
falling in 2023, so its 10-year stretches differ. The demo has never sent a request to
RentCast, so its count on Settings › Status stays as it is.

Every transaction has a bank label. The shops have detailed labels (hardware, books,
pharmacy, sporting goods), Fit Club is labelled a gym, and one superstore has a label with no
starting match, so the demo always has transactions in "To sort". The weekly market is on a
rhythm but varies in amount, so it waits under Recurring › To sort. Every account has a
balance record on the 20th of each of the 18 months (on the last day for the last month), and
the investment accounts have their positions for each of those days too, so there is history
to show.

The investment accounts are built for the Investments tab (`docs/investments.md`):

- Both held shares before the 18 months began, so each has a "before" lot. `NFTSX` is in
  both.
- The 14 Brokerage sales are short and long term, with gains and losses in 2025 and 2026.
  One sale takes from two lots, and one lot bought in January 2026 turns long term within
  90 days of the last day.
- The 25 `NFINX` moved into the Retirement Account keep no cost, as shares moved in from
  another broker do.
- Daily prices for the 10 symbols held and for `SPY` cover the 730 days up to the last
  day, on weekdays: an invented walk from the seed. `GRNS` splits 3 for 1 on 15 April 2026,
  reported only by the prices, as Tiingo would.
- Every share and every cent that moves is in the activity, so the values worked back from
  each month's positions agree exactly with the recorded balances. The demo has no connection to Plaid or anything else, and it can
take none (`docs/connected-accounts.md`).

It is produced by a generator from a seed number, and the same seed always produces exactly
the same data, so tests and screenshots stay stable. It holds nothing after 13 December 2026,
regardless of when it is built. While the demo is open, the app takes 13 December 2026 as
today, so its current month always has spending so far and bills still to come.

Its password is `household-demo`. The password is published on purpose: the sign-in screen
shows it when `demo` is chosen, and `uv run household demo` prints it. Because anyone may
know it, the demo profile uses a lighter password setting than a real profile and has no
Windows lock (see `docs/profile-protection.md`).

The first time the app starts with no profiles, it builds the demo profile. It is not opened
until its password is typed, like any profile. For development there is a shortcut:

```powershell
uv run household --demo                  # start with the demo profile already open
```

The app started from the Start menu never uses that shortcut.

All development, tests and screenshots use the demo profile. Real data is never needed to
work on the app.

## How the database layout changes over time

The layout of a profile's database (its tables and columns) is defined by numbered files in
`engine/household/storage/migrations/`. Each profile records which number it has reached.
When the app opens a profile made by an older version, it first makes a safety copy of the
file (`docs/backups.md`), then applies the newer files in order
and saves the profile, so old profiles are brought up to date without losing data. A change
that needs new tables adds the next numbered file; existing files are never edited.

| Layout | File | Tables |
|---|---|---|
| 1 | `001_initial.sql` | `accounts` (checking, savings, credit card) and `transactions` |
| 2 | `002_connected_accounts.sql` | Adds `connections`, `balances`, `securities`, `positions`, `investment_activity`, `card_details` and `loan_details`. `accounts` gains the kinds investment, loan and other, and columns for the connection it came from. `transactions` gains pending, merchant, category and the institution's own id. |
| 3 | `003_cash_flow.sql` | Adds `category_groups`, `categories`, `vendor_rules`, `label_matches` and `vendor_repeats`, with the 16 starting groups, their 77 categories and the starting bank-label matches. `transactions` gains `owner_category_id`, the owner's own category for it. |
| 4 | `004_investments.sql` | Adds `prices` (one market price per symbol per trading day), `price_reads` (when each symbol was last asked for) and `settings` (the owner's settings, starting with the tax rates 22%, 15% and 5%). `accounts` gains `investment_type`, Retirement or Brokerage as the owner set it. |
| 5 | `005_real_estate.sql` | Adds `properties` (the homes the owner records, with their addresses), `home_estimates` (each RentCast estimate, with the address it was for), `home_index` (Zillow's typical home value of a ZIP code or metro area, one per month) and `zip_metros` (the metro area chosen for each ZIP code). |
| 6 | `006_loan_terms.sql` | `loan_details` gains `original_minor` and `term_months`, each loan's original amount and term. |
| 7 | `007_projections.sql` | `categories` gains `essential` and `everyday` (each 0 or 1), started from the written list of 38 Essential and 10 Everyday categories by name. `settings` gains the six projections' assumptions, at their defaults. |
| 8 | `008_statement_import.sql` | Adds `imports` (each import of a bank's file into one account: the days it added, how many, when, and its balance check). `transactions` gains `import_id`, the import it came from, empty for a transaction from Plaid. |
| 9 | `009_last_refresh.sql` | Adds `last_refresh` (one row: what the latest refresh said, so Settings › Connections can show it after the app is closed or locked). |
| 10 | `010_fund_kinds.sql` | Adds `fund_kinds` (the kind the owner set for each fund, or its split by shares; a fund with no rows follows the bank's kind). |

Layout 2 rebuilds `accounts` and `transactions`, because SQLite cannot add an allowed kind
to an existing table: a new table is made, every row is copied, the old table is dropped and
the new one takes its name. Every account and transaction of a layout 1 profile is kept
(`tests/test_layout.py`). What each table holds is described in
`docs/connected-accounts.md`.

Layout 3 only adds tables and one empty column, so every row is kept as it was. What its
tables hold is described in `docs/cash-flow.md`.

Layout 4 also only adds tables, one empty column and the starting tax rates. What its
tables hold is described in `docs/investments.md`.

Layout 5 only adds tables, so every row is kept as it was. What its tables hold is
described in `docs/assets.md`.

Layout 6 only adds two empty columns, so every row is kept as it was. What they hold is
described in `docs/assets.md`.

Layout 7 adds two columns and six settings rows, so every row is kept as it was. A profile
made before it takes the written list's values for the categories it started with, matched
by name; a category the owner renamed or added is Discretionary and not Everyday. What the
columns and rows hold is described in `docs/cash-flow.md` and `docs/projections.md`.

Layout 8 only adds a table and one empty column, so every row is kept as it was, and every
transaction already stored reads as from Plaid. What they hold is described in
`docs/statement-import.md`.

Layout 9 only adds a table, so every row is kept as it was. What it holds is described
in `docs/connected-accounts.md`.

Layout 10 only adds an empty table, so every row is kept as it was, and every fund starts
at the bank's kind. What it holds is described in `docs/investments.md`.

## How amounts are stored

Every amount is a whole number of minor units (cents) with a currency code. See Calc 1 in
`docs/calculations.md`. An amount an institution did not give is stored as empty, never as
0 (Calc 3).

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The commands shown must run exactly as written.
