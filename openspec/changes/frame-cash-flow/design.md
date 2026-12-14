# Design

## Context

See proposal.md for why. The state this design starts from:

- **Screen.**
  - The header (`ui/src/components/AppHeader.tsx`) draws the index tabs of Menu B.
    It shows the views row whenever a section has any views.
  - `ui/src/SignedIn.tsx` lists three sections (Spending, Investments, Assets) and opens on
    Assets. It holds every view's data in its own state.
- **Data.**
  - Transactions carry the bank's label in `category` (Plaid's primary label, such as
    `FOOD_AND_DRINK`) and `subcategory` (its detailed label, such as
    `FOOD_AND_DRINK_GROCERIES`). They also carry `merchant`, `description`, `pending`, and an
    amount in minor units: negative is money out (Calc 1, Calc 3).
  - There are no categories of the owner's own yet.
- **Refresh.** A refresh rewrites a transaction through `_put` in
  `engine/household/connections/refresh.py`. This updates only the columns it is given. When
  a pending transaction posts, the pending row is deleted and the posted one is inserted.
- **Layout upgrades.** These are numbered SQL files in `engine/household/storage/migrations/`.
  They run when a profile is opened, after a safety copy (`protection/opened.py`), and the
  profile is then saved.
- **Changing requests.** Every request that changes something must have a path starting with
  one of `LOCAL_RECORD_PATHS` in `tests/test_app_shell.py`, and must be listed in
  `docs/local-api.md`. `/api/categories` is already on that list.
- **The demo profile** ends on 2026-11-30, and the real clock says December. An Overview of
  "this month" on the demo would be empty.
- **Category colours.** There are 7 tokens, `category-1` to `category-7`, plus `mark-muted`
  for "Other" (`ui/src/tokens/tokens.ts`).

## Goals / Non-Goals

**Goals:**

- Every sum on the Overview and in Cash flow comes from tested Python functions, each with a
  Calc section in `docs/calculations.md`.
- The owner's choices live in the profile and survive refreshes.
- Derived figures are worked out again on each request, never stored, so they are never out
  of date.
- The header and routing take all five sections now, so the second change only fills in
  views.

**Non-Goals:**

- Deleting or merging groups or categories, and moving a category to another group. The
  owner can add and rename both, reorder groups, and change what a group counts as. Deleting
  one needs a rule for its transactions, so it is left for later.
- Splitting one transaction over several categories.
- Budgets or targets. "Usual" is the only yardstick.
- Investments › Performance and Activity, Assets › Net worth and Debts, Projections ›
  Outlook, and the house value. These are change 2. Here they say "Not built yet."
- A projection on the Overview's net worth chart. That comes with Projections.
- Any outside service. Recurring items are found from the app's own history, not from
  Plaid's recurring product.

## Decisions

### 1. Owner's choices: five small tables and one column (`003_cash_flow.sql`)

```
category_groups  id, name (unique, case ignored), counts_as ('spending'|'income'|'not_counted'),
                 position
categories       id, group_id -> category_groups, name (unique, case ignored), position
                 (within its group)
vendor_rules     id, vendor_key (unique), vendor, category_id -> categories, set_on
label_matches    label (primary key), category_id -> categories, or NULL meaning "To sort"
vendor_repeats   vendor_key (primary key), vendor, decision ('recurring'|'one_time'), set_on
transactions     + owner_category_id -> categories   (the owner's change to that transaction)
```

- Two tiers, as the owner asked on 2026-12-13. A transaction, a vendor rule and a label match
  all point at a category. Its group comes with it, and so does what it counts as (11.2). A
  category name is unique across all groups, so a name in a list or a request is never
  ambiguous.
- The same file inserts the 16 starting groups and 77 categories of requirement 11.3, and
  the starting label matches of Decision 2. So a new profile and an older profile end up the
  same.
- `owner_category_id` sits on the transaction, as `kind_set_by_owner` does on accounts. The
  refresh's `_put` never names that column, so a re-read keeps it (11.7).
- When a pending transaction is replaced, `_store` reads the pending row's
  `owner_category_id` before deleting it and writes it onto the posted row. This is the one
  change to `refresh.py`.
- **Alternative considered:** a separate "changes" table keyed by the institution's id of
  the transaction. That would also survive the pending-to-posted swap, but only by
  following the "replaces" link anyway. One column is simpler.

### 2. Starting label matches at two levels

A transaction's bank label is its detailed label, or its primary label when no detailed one
is given. The match is looked up for the detailed label first, then for the primary label.
The labels are Plaid's personal finance categories: 16 primary labels, each with detailed
ones beneath. A label matched at the primary level catches every detailed label under it
that has no match of its own. Starting matches, by group:

| Group | Bank label -> category |
|---|---|
| Housing | `LOAN_PAYMENTS_MORTGAGE_PAYMENT`, `RENT_AND_UTILITIES_RENT` -> Mortgage/rent; `HOME_IMPROVEMENT_REPAIR_AND_MAINTENANCE`, `HOME_IMPROVEMENT_HARDWARE` -> Maintenance & repairs; `HOME_IMPROVEMENT_FURNITURE` -> Furniture & household |
| Utilities | `RENT_AND_UTILITIES_GAS_AND_ELECTRICITY` -> Electricity; `RENT_AND_UTILITIES_WATER`, `RENT_AND_UTILITIES_SEWAGE_AND_WASTE_MANAGEMENT` -> Water & sewer; `RENT_AND_UTILITIES_TELEPHONE` -> Phone; `RENT_AND_UTILITIES_INTERNET_AND_CABLE` -> Internet |
| Food | `FOOD_AND_DRINK_GROCERIES` -> Groceries; `FOOD_AND_DRINK_RESTAURANT` -> Dining out; `FOOD_AND_DRINK_FAST_FOOD`, `FOOD_AND_DRINK_COFFEE` -> Fast food & coffee |
| Transportation | `LOAN_PAYMENTS_CAR_PAYMENT` -> Car payment/lease; `TRANSPORTATION_GAS` -> Fuel; `GENERAL_SERVICES_AUTOMOTIVE` -> Repairs; `TRANSPORTATION_PARKING`, `TRANSPORTATION_TOLLS` -> Parking & tolls; `TRANSPORTATION_PUBLIC_TRANSIT` -> Public transit; `TRANSPORTATION_TAXIS_AND_RIDE_SHARES` -> Taxi & rideshare |
| Health | `MEDICAL_PRIMARY_CARE`, `MEDICAL_DENTAL_CARE`, `MEDICAL_EYE_CARE` -> Doctor & dentist; `MEDICAL_PHARMACIES_AND_SUPPLEMENTS` -> Pharmacy; `PERSONAL_CARE_GYMS_AND_FITNESS_CENTERS` -> Gym |
| Personal care | `GENERAL_MERCHANDISE_CLOTHING_AND_ACCESSORIES` -> Clothing; `PERSONAL_CARE_LAUNDRY_AND_DRY_CLEANING` -> Dry cleaning; `PERSONAL_CARE_HAIR_AND_BEAUTY` -> Salon & barber |
| Entertainment | `ENTERTAINMENT_VIDEO_GAMES` -> Games; `ENTERTAINMENT_SPORTING_EVENTS_AMUSEMENT_PARKS_AND_MUSEUMS` -> Concerts & shows; `GENERAL_MERCHANDISE_BOOKSTORES_AND_NEWSSTANDS` -> Books; `GENERAL_MERCHANDISE_SPORTING_GOODS` -> Sports; `TRAVEL` -> Travel & vacation |
| Subscriptions | `ENTERTAINMENT_TV_AND_MOVIES` -> Streaming TV; `ENTERTAINMENT_MUSIC_AND_AUDIO` -> Music |
| Kids & education | `GENERAL_SERVICES_CHILDCARE` -> Childcare & babysitting; `GENERAL_SERVICES_EDUCATION` -> Tuition & school fees |
| Pets | `GENERAL_MERCHANDISE_PET_SUPPLIES` -> Pet supplies; `MEDICAL_VETERINARY_SERVICES` -> Vet |
| Giving | `GENERAL_MERCHANDISE_GIFTS_AND_NOVELTIES` -> Gifts; `GOVERNMENT_AND_NON_PROFIT_DONATIONS` -> Charity |
| Taxes & advisors | `GOVERNMENT_AND_NON_PROFIT_TAX_PAYMENT` -> Federal tax; `GENERAL_SERVICES_CONSULTING_AND_LEGAL` -> Lawyer; `GENERAL_SERVICES_ACCOUNTING_AND_FINANCIAL_PLANNING` -> Accountant & tax prep |
| Debt payments | `LOAN_PAYMENTS_STUDENT_LOAN_PAYMENT` -> Student loan; `LOAN_PAYMENTS_PERSONAL_LOAN_PAYMENT` -> Personal loan |
| Fees & other | `BANK_FEES` -> Bank fees; `GENERAL_SERVICES_POSTAGE_AND_SHIPPING` -> Postage |
| Income | `INCOME_WAGES` -> Paycheck; `INCOME_INTEREST_EARNED` -> Interest; `INCOME_DIVIDENDS` -> Dividends; `INCOME_TAX_REFUND` -> Refunds; `INCOME` -> Other income |
| Transfers | `TRANSFER_IN_SAVINGS`, `TRANSFER_OUT_SAVINGS` -> To savings; `TRANSFER_IN_INVESTMENT_AND_RETIREMENT_FUNDS`, `TRANSFER_OUT_INVESTMENT_AND_RETIREMENT_FUNDS` -> To investments; `LOAN_PAYMENTS_CREDIT_CARD_PAYMENT` -> Card payments; `TRANSFER_IN`, `TRANSFER_OUT` -> Between my accounts |

Some labels start as explicit "To sort" rows (a match with no category), so that a primary
match does not catch them:
- `TRANSFER_IN_DEPOSIT`: a check paid in may be income;
- `TRANSFER_OUT_WITHDRAWAL`: cash taken out is spent on anything;
- `GENERAL_SERVICES_INSURANCE`: could be home, car, health or life insurance.

Every other label is unmatched and goes to "To sort". Examples are superstores, online
marketplaces, department stores, `LOAN_PAYMENTS_OTHER_PAYMENT` and government fees.
Categories with no starting label, such as Property taxes, Trash or Holidays, are reached by
the owner's rules and changes.

When the owner matches a label in Settings, the match is written for that exact label. A row
whose category is NULL lets the owner send a detailed label to "To sort" even when its
primary label is matched.

**Alternative considered:** matching only primary labels. This is too coarse: groceries and
restaurants share `FOOD_AND_DRINK`, and the vet and the doctor share `MEDICAL`.

### 3. Calculations are plain functions over rows, in `engine/household/calculations/`

Each module is pure. It takes rows and dates, gives back figures, and has its own Calc
section:

| Module | Calc | What it does |
|---|---|---|
| `vendors.py` | 4 | Vendor name and key from merchant or description (11.5) |
| `categories.py` | 5 | The first category that applies (11.1); its group and what that counts as (11.2) |
| `recurring.py` | 6 | Rhythms, steady or varying amounts, to sort, next date, ended (11.10–11.13) |
| `periods.py` | 7 | The five periods' dates (11.23), usual month (11.14), usual period (11.24) |
| `cash_flow.py` | 8 | Sums by category and group, month, day and source; so far, to come, left at month end (11.25) |
| `net_worth.py` | 9 | Net worth on a day and at each month end (11.26) |

- `engine/household/cashflow/records.py` reads and writes the owner's choices.
- `engine/household/cashflow/views.py` reads the profile once per request and calls these
  functions. It hands each screen what it needs: the same shape `connections/views.py`
  follows.
- A profile holds at most about 24 months from Plaid, a few thousand transactions.
  Resolving every transaction in Python on each request takes milliseconds, so no derived
  value is stored.
- **Alternative considered:** storing each transaction's category and recurring flag, and
  updating them on every change. That is faster to read but can go stale, and it adds update
  paths to test. It was rejected.

### 4. Vendor names (Calc 4)

- The vendor is `merchant` when the bank gives one. Otherwise it is the description with
  these removed:
  - a leading card-processor tag (`SQ *`, `TST*`, `PAYPAL *`);
  - `#` and any run of 3 or more digits;
  - trailing punctuation.

  Spaces are then collapsed and the result is put in title case when it was all capitals.
- The vendor key is the vendor folded to lower case.
- Rules and recurring decisions are kept by key, so `CORNER MARKET #0412` and
  `Corner Market #0388` share one.

### 5. Recurring rules (Calc 6)

For each vendor key and direction (in or out), take the posted transactions with an amount,
oldest first:

1. Gaps are the days between consecutive dates.
2. Rhythms are tried in this order. A rhythm fits when at least 80% of the gaps fall in its
   window. "Twice a month" fits when every date lies within 3 days of one of two days of the
   month.

   | Rhythm | Window |
   |---|---|
   | every week | 6 to 8 days |
   | every two weeks | 13 to 15 days |
   | twice a month | two days of the month, each ±3 days |
   | every month | 27 to 33 days |
   | every three months | 85 to 97 days |
   | every year | 355 to 375 days |

3. A vendor needs at least 3 visits for a rhythm to fit, or 2 for every year.
4. With a rhythm that fits, the amount is the median:
   - every amount within 10% of the median: recurring, steady amount;
   - every amount within 35% of the median, at every month or slower: recurring, amount
     shown as "about";
   - otherwise: to sort.
5. The owner's decision overrides all of this for the vendor key. Recurring means recurring
   with an "about" amount. One-time means not recurring.
6. The next date is the last date plus the rhythm. For every month, that is the same day of
   the next month, or its last day when the month is shorter. An item whose last date is
   more than 2 rhythm lengths before today is ended and is not listed.
7. "A year": the median amount times visits per year (52, 26, 24, 12, 4, 1). It shows "not
   counted" for a category in a not-counted group.
8. "Recurring in or out a month": the sum of that yearly figure over counted items, divided
   by 12, rounded half to even.

### 6. "Today" for the Overview

The engine already takes `today` as a function (`create_app(today=...)`). The views receive
the date from it. For the demo profile the engine uses the demo's own last day, so that the
demo always has a current month with data.

To make that month useful, the demo's last day moves from 2026-11-30 to 2026-12-13, and its
data stops on that day. Each subscription is also charged on a fixed day of the month, so
that it reads as recurring. The demo's tests and `docs/profiles.md` are updated to match.

**Alternative considered:** a "today" switch in the screen. This was rejected because it
adds a control the owner never needs.

### 7. Requests

All requests need an open profile and refuse in the existing way.

**Reads (GET):**

- `/api/overview?period=mtd|3m|6m|ytd|1y`
- `/api/cash-flow/year-grid`
- `/api/cash-flow/calendar?month=YYYY-MM`
- `/api/cash-flow/by-category?group=<id>` or `?category=<id>`
- `/api/cash-flow/income`
- `/api/cash-flow/recurring`
- `/api/categories`, which returns the groups in order with their categories, the vendor
  rules with their counts, and the bank labels seen in the last 12 months with their
  matches
- `/api/categories/transactions/{id}/reach?category=<id>`, which says how many other
  transactions an "every time" rule would change (11.6)
- `/api/transactions` and `/api/accounts/{id}/transactions`. These gain
  `?show=all|to_sort|recurring|one_time`. Each row gains `category` and `group`,
  `category_from` (you, rule, bank or none), `vendor`, `bank_label` and `repeats`, and the answer gains the
  `to_sort` count.

**Local-record changes:**

| Method | Path | What it does |
|---|---|---|
| POST | `/api/categories/groups` | Adds a group, last, with what it counts as |
| PUT | `/api/categories/groups/{id}` | Renames a group, changes what it counts as, or moves it to a new place in the order |
| POST | `/api/categories` | Adds a category, last in the group it names |
| PUT | `/api/categories/{id}` | Renames a category |
| PUT | `/api/categories/transactions/{id}` | `{category_id, every_time}`. Once: sets this transaction's change. Every time: sets the vendor's rule and clears this transaction's own change. A null category clears the change. |
| DELETE | `/api/categories/vendor-rules/{id}` | Removes a vendor rule |
| PUT | `/api/categories/bank-labels/{label}` | Sets or clears a label's match |
| PUT | `/api/recurring/vendors` | `{vendor, decision}`, where decision is recurring, one-time, or null to forget it |

A name already used, by a group among groups or a category among categories with case
ignored, is refused with 409.

`/api/recurring` is added to `LOCAL_RECORD_PATHS`, with its line in `docs/local-api.md`. Each
change goes through `profile.change()`, which saves the protected file, as account kinds do
today.

### 8. Header and routing

- **AppHeader look.**
  - The tabs are plain words: 14px, the current one in the text colour at weight 600 with a
    2px accent underline.
  - A 3px double rule runs under the top line.
  - The views are 13px, the current one with a 1px text-colour underline.
  - Only the CSS module and the component's comment change. The props stay the same.
- **Views row.** It is drawn when a section has 2 or more views, or when controls are
  given. A section with 1 view (Overview) shows only its controls there.
- **Sections.** `SignedIn.tsx` names all five, Settings, and every view as one table:
  `{section, view, label, built}`. A view whose `built` is false renders `<NotBuilt />`
  ("Not built yet."). The app opens on Overview.
- **Data loading.** Each new screen loads its own data through a small `useEngine` hook,
  which re-asks when its inputs change and drops the answer when the screen closes.
  `SignedIn` keeps only what spans views: accounts, connections and the refresh line. When a
  refresh ends, a refresh counter is passed down so that open screens ask again.
  - **Alternative considered:** keeping every view's data in `SignedIn`. That already holds
    six pieces of state and would grow to over fifteen.

### 9. New screen parts

| Part | Where | Notes |
|---|---|---|
| `PeriodChoice` | Overview's row | The words MTD to 1Y as buttons with `aria-pressed` and full names for screen readers. The current one has the accent underline. |
| `Switch` | Table/Charts; the Register filters | A boxed group of buttons. The chosen one is filled with the text colour. |
| `FigureRow` | Overview, Recurring | Figures across the top, separated by hairlines. An optional small line chart sits beside a figure. |
| `NotBuilt` | Unbuilt views | One quiet line |
| `CategorySelect` | Register panel, Settings, By category | One select listing each group as a heading with its categories beneath. By category also lets a whole group be chosen. |
| `TransactionPanel` | Register | A category select, an "Every time for X" checkbox with its reach, account, "Bank said", description, repeats, and Save and Cancel |

The screens are `OverviewScreen`, `YearGridScreen`, `CalendarScreen`, `ByCategoryScreen`,
`IncomeScreen`, `RecurringScreen` and `CategoriesScreen`. `TransactionsScreen` is extended.

The charts reuse `StackedColumns`, `ColumnsAgainstUsual` and `TrendChart`. Each new part and
screen gets stories and a row in `docs/style-guide.md` (requirement 7.14). Colours come from
the existing tokens. A group's colour is its position among the spending groups, with
positions 8 and later drawn as "Other" in `mark-muted` (11.18). A chart of one group colours
its categories by their position in the group, the same way. This lives in one helper,
`ui/src/screens/cashFlowColours.ts`. On the Year grid, each group's row opens to its
categories, and the Overview's table lists groups.

### 10. Documents

- `docs/cash-flow.md` is new, registered with the calculation modules, `cashflow/`,
  `003_cash_flow.sql` and the new screens. It covers:
  - where the data comes from;
  - the two tiers and the category order;
  - the recurring rules (Calc 4 to 9);
  - which view shows what.
- `docs/screen-map.md` gets:
  - the new header;
  - every tab and view with its state;
  - Overview with no views row;
  - "unbuilt views say Not built yet";
  - the round 2 and 3 choices and the frame mock-up link.
- `docs/connected-accounts.md` gets the pending-to-posted carry-over.
- `docs/profiles.md` gets layout version 3 and the demo's new last day.

## Risks / Trade-offs

- **[Fourteen spending groups for 7 colours]** Half the groups share "Other" on charts.
  → Tables always name every group. The owner puts the groups that matter most first, and
  By category shows any group on its own.
- **[A new bank label goes to To sort]** If Plaid renames a label, transactions land in To
  sort.
  → The owner sees the count on the Register filter and matches the label once in Settings.
  Nothing is guessed.
- **[Recurring false positives]** An item can look recurring when it isn't, such as a
  coffee every Monday.
  → A varying amount goes to To sort rather than straight to recurring. The owner's
  One-time decision is kept for good.
- **[Recurring misses]** A bill that moves around the month by more than the window is
  missed.
  → The windows allow ±3 days on a 30-day rhythm. The owner can mark any vendor Recurring.
  This needs a regular rhythm to have been seen, which is accepted.
- **[Yearly items with 24 months of history]** These are seen only twice.
  → Two visits are enough for every year (11.10).
- **[Changing the demo's dates moves every demo figure]**
  → The demo tests check shapes and repeatability, not exact amounts. The few that name dates
  are updated in the same task.
- **[More requests to check]** Every new request is listed in `docs/local-api.md` and checked
  by `test_changing_routes_are_local_only`. Only the six above change anything, and each
  touches the profile alone.
- **[SignedIn routing grows]** One table of views and the `useEngine` hook keep it to one
  lookup. The second change adds screens to the table without touching the flow.

## Migration Plan

- The layout version goes from 2 to 3 when a profile is next opened. The safety copy is made
  first, as for version 2.
- Version 3 only adds tables and one empty column. An older version of the app would still
  read a version 3 profile and ignore the additions. Going back fully means restoring the
  safety copy made before the upgrade.
- Nothing needs to be done by hand. The real profile is upgraded the first time the owner
  signs in after the change is merged.
