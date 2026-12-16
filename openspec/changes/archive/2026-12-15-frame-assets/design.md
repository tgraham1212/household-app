# Design

## Context

See proposal.md for why. The state this design starts from (branch `frame-investments`, change
2a, not yet merged):

- **What is stored already** (layouts 2 to 4):
  - `balances`: one record per account per refresh day. The real profile has only a few
    days of them.
  - `transactions`: up to 24 months, amounts in minor units, money out negative (Calc 3).
  - `card_details`: statement balance and date, minimum payment, due date, last payment,
    purchase rate.
  - `loan_details`: rate (exact text, percent a year), next payment amount and date,
    maturity date, last payment. Layout 6 adds the original amount and the term
    (Decision 3).
  - `settings`: the owner's settings by name (layout 4), holding the tax rates.
  - Change 2a's rebuilt investment history: `holdings_history.rebuild` gives each
    investment account's value on each day; `returns.money_put_in` gives money put in.
- **Net worth today** is Calc 9 (`calculations/net_worth.py`): each account's latest
  balance, cards and loans owed. The Overview's line calls `month_ends`, which reads only
  recorded balances, so it is flat before the first refresh.
- **The network rules.**
  - `net.py` sends GET to allowed hosts and POST to 9 listed Plaid addresses.
  - `net.get` reads the whole answer into memory, through the one hook `net.send`, which
    `tests/conftest.py` replaces so no test reaches an outside service.
  - `allowed_hosts.py` holds Plaid and Tiingo.
- **The refresh** (`connections/refresh.py`) reads every connection, then Tiingo, into
  memory, then makes one safety copy and stores everything in one save. It checks
  `profile.closed` between steps, so a PC lock stops it cleanly.
- **Per-PC settings.** `ProfileStore.setting()` and `set_setting()` keep a small JSON file
  beside the profiles (`settings.json`, written through `protection/saving.py`). It holds the
  last profile used.
- **Zillow's files** (checked 2026-12-14):
  - **ZIP file:** `Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`, 125 MB.
    - Its columns are RegionID, SizeRank, RegionName (the ZIP code, with leading zeros),
      RegionType, StateName, State, City, Metro and CountyName, then one column per month
      end from 2000-03-31.
    - Some cells are empty.
  - **Metro file:** `Metro_...` beside it, 4.5 MB.
    - It has the same month columns, and its first row is the United States.
    - It names metro areas briefly ("Houston, TX"), while the ZIP file's Metro column
      names them in full ("Houston-The Woodlands-Sugar Land, TX").
- **The screen.**
  - `ui/src/menu.ts` lists Assets › Accounts (built), Net worth and Debts (not built).
  - Settings has Connections, Categories, Account kinds, Assumptions and Status.

## Goals / Non-Goals

**Goals:**

- Every figure on the three views comes from tested Python functions, each with a Calc
  section.
- Worked-out figures are worked out again on each request and never stored:
  - past balances;
  - loan schedules;
  - past home values;
  - growth stretches.

  The new data kept is limited to:
  - the properties;
  - RentCast's estimates;
  - Zillow's index rows for the properties' areas.
- The app stays useful with no RentCast key and no Zillow data:
  - a property can take the owner's own value;
  - its past values are then held at today's value, and the view says so.
- The RentCast bill stays at 0 by construction: the count is written before each request
  is sent.

**Non-Goals:**

- **Rentals:** rent, costs and a rental's own figures (issue #13).
- **Projections, and its assumptions** (issue #15). This change only works out the growth
  stretches that it will use.
- **Loans other than fixed-rate and fully amortizing.** Adjustable rates, interest-only
  loans and extra principal payments are worked out as if fixed. Each loan is put right at
  every recorded balance.
- **History older than the transactions held.** That waits for the later file-import
  change.
- **A home value for a property with neither an estimate nor an own value.** Such a
  property is named and left out.

## Decisions

### 1. RentCast, read with GET, as the home value source

`engine/household/sources/rentcast.py` defines a `HomeValueSource` with
`fetch_value_estimate(address, details)` (built on `sources/base.py`, fetch-only, checked by
`tests/test_read_only.py`). It sends one request:

- `GET https://api.rentcast.io/v1/avm/value`, with the key in the `X-Api-Key` header.
- Query:
  - `address`: "street, city, state ZIP";
  - `bedrooms`, `bathrooms` and `squareFootage` when given;
  - `suppressLogging=true`.
- **Left out on purpose:**
  - `propertyType`, `compCount` and latitude and longitude: they are not needed;
  - the `/v1/properties` endpoint: it returns owners' names.
- **Reading the answer:** JSON is read with exact decimals. `price`, `priceRangeLow` and
  `priceRangeHigh` become whole cents by Calc 3's rule.

| RentCast answers | The app |
|---|---|
| 200 with a price | Stores the estimate (13.17) |
| 200 with no price, or 404 | "RentCast has no estimate for <property>"; earlier estimates kept |
| 403 with RentCast's code `billing/subscription-inactive` | "RentCast's API plan is not active. Turn it on in RentCast's API dashboard."; no more requests this refresh |
| Any other 401 or 403 | "RentCast refused the key"; no more requests this refresh |
| 429 | "RentCast asked the app to slow down"; no more requests this refresh |
| Anything else | "Refused by RentCast (<status>)" for that property |
| No answer | "RentCast could not be reached"; no more requests this refresh |

**The key:**
- It is a new secret, `rentcast-key`, in Credential Manager.
- `tools/set_rentcast_key.py` copies `tools/set_tiingo_key.py`: it asks for the key without
  showing it and stores it.
- The app only reads it.

**The count of requests sent (13.6, 13.7):**
- It is kept per PC in `settings.json` as `{"rentcast_requests": {"2026-12": 3}}`, through
  `ProfileStore.set_setting`. Months before the current one are dropped.
- The count goes up and is saved **before** each request is sent. A crash or a lost answer
  can then only over-count.
- Every request sent counts, even though RentCast bills only answers with a body.
- *Why per PC, not per profile:* one key serves every profile on the PC, and RentCast
  bills the key.
- *Why not RentCast's own usage page:* reading it would need another endpoint and key
  scope. A local count that can only over-count is enough at a limit of 10.

**Which properties are asked:**
- Properties are asked in order of the oldest estimate first.
- A property is asked when its value source is RentCast and its latest estimate is more than
  30 days old, or is for an address other than its current one (13.4).
- Properties left over after the 10th request of the month are named in the result
  (13.6).

*Alternatives:*
- *Estimating from Zillow alone*: rejected. The ZIP index is an area's typical home, not
  this house.
- *Asking on a schedule*: rejected. Nothing is sent unless the owner asks (13.8).

### 2. Zillow's index, downloaded whole and filtered on the PC

`engine/household/sources/zillow.py` defines an `IndexSource` with `fetch_zip_index(zips)`
and `fetch_metro_index(names)`.

**Reading the file:**
- Each method GETs the whole national file, with no query and no key (13.10).
- It reads the file a line at a time, keeping only the rows asked for.
- The 125 MB file is never held in memory whole.

**What `net.py` gains:** `get_lines(url, headers, timeout)`.
- It yields decoded lines through a second hook, `net.open_stream`.
- The allow-list check is the same as for `get`.
- `tests/conftest.py` refuses `open_stream` as it refuses `send`.
- `tests/test_read_only.py` keeps networking in `net.py` alone.
- *Why not `net.get`:* holding 125 MB, then its text, then its rows would use some hundreds
  of MB for a few hundred numbers.

**Which rows are kept (13.12):**
- **The ZIP code's own row.** ZIP codes are compared as 5-digit text, and the file keeps
  leading zeros.
- **A metro row,** when a property's ZIP code is missing from the file or lacks months:
  - The metro is named by the property's own ZIP row when it has one. Otherwise it is named
    by the first ZIP row with the same City and State.
  - That full name is matched to the metro file's short name: the short name's city must
    begin the full name's city part, up to a "-" or the end, and its state must be the
    first state of the full name.
  - Examples:
    - "Houston-The Woodlands-Sugar Land, TX" matches "Houston, TX".
    - "Winston-Salem, NC" matches "Winston-Salem, NC".
  - The metro file is read only in a refresh that needs it.
- **Each ZIP code's chosen metro** is kept, so the join is the same on every request.

**When the file is read (13.11):**
- The file is read during a refresh when:
  - a property's ZIP code has no index held; or
  - it is on or after the 17th, and the newest month held ends before the previous month.
- It is read at most once a day. The last read date is in the profile's `settings` table
  as `zillow.read_on`.
- The 17th, not the 16th, leaves a day for Zillow's update to finish. A file that still
  lacks the month is asked for again the next day.
- **The address lives in one constant** (Risk: Zillow moves its files).

**The credit (13.16):** "Home values: Zillow" is shown under the views that use the index.
This follows Zillow's terms for its research data, which ask for credit.

*Alternatives:*
- *The FHFA price index:* rejected for now. It is yearly, and its ZIP-level series is
  labelled experimental.
- *Zillow's 1-year forecast file:* not needed. Projections uses the past 10-year stretches
  (issue #15).

### 3. Layout 5: `005_real_estate.sql`

Three tables are added:

| Table | Columns | Notes |
|---|---|---|
| `properties` | `id`, `name`, `use` (`primary` or `second`), `street`, `city`, `state` (2 letters), `zip` (5 digits), `beds`, `baths` (exact text, such as `2.5`), `square_feet`, `bought_in` (`YYYY-MM`), `value_source` (`rentcast` or `own`), `own_value_minor`, `loan_account_id`, `currency` | Written only by the owner's requests |
| `home_estimates` | `property_id`, `on_date`, `address`, `value_minor`, `low_minor`, `high_minor`, `currency`; key (`property_id`, `on_date`) | `address` is the text sent, so a changed address is seen (13.4) |
| `home_index` | `area` (`zip` or `metro`), `region`, `month_end`, `value` (exact text); key (`area`, `region`, `month_end`) | 13.13 |

Two more things are added:
- `zip_metros` (`zip`, `metro`) keeps the chosen join.
- Each property's estimates are removed with it (13.1). The engine removes them itself,
  so the layout needs no foreign-key cascade.

All of this sits inside the encrypted profile: the address says where the owner lives.

**Layout 6, `006_loan_terms.sql`** (added on 2026-12-15, after the owner's demo found a
lender that gives Plaid no maturity date):
- `loan_details` gains `original_minor` and `term_months`.
- They are read from Plaid's `origination_principal_amount` and `loan_term`. A term reads
  "N year" or "N month"; "30 year" becomes 360. Any other form is kept as not known.
- It adds columns only, so no existing value changes.
- The start date is not kept: nothing works from it.

### 4. Bank and card balances worked back (Calc 17, 13.18, 13.19)

`calculations/net_worth_history.py` finds each account's balance at the end of a day D
like this:

- **The anchor** is the first balance recorded on or after D. Each recorded day is an
  anchor, so any error is put right at the next refresh day, and it builds up only before
  the first one.
- **Working back:**
  - checking, savings, other: `balance(D) = anchor − Σ amount`;
  - credit cards: `owed(D) = anchor + Σ amount`;

  over the transactions posted after D and on or before the anchor's day. Money out is
  negative (Calc 3), and a card charge is money out, so the owed figure rises with it.
- **Pending transactions are left out.** Plaid's current balance counts only posted ones.
- **Before an account's earliest transaction,** its balance is held at its worked-back
  balance on that day (13.19), and the account is named (13.28).
- **After the last recorded day,** the balance is the last recorded one, as in Calc 9.

### 5. Loans (Calc 15, 13.20 to 13.23)

`calculations/loans.py` uses exact decimals throughout, and cents are rounded half to even,
as in Calc 1:

- **Monthly rate:** `r = rate ÷ 100 ÷ 12`.
- **Payments left (n):** monthly payment days from `next_payment_on` to `maturity_on`,
  both included.
- **Principal and interest:** `P = B·r ÷ (1 − (1+r)^−n)`, to the cent. At a rate of 0 it
  is `B ÷ n`.
- **With no maturity date, but the original amount A and the term m in months:**
  - `P = A·r ÷ (1 − (1+r)^−m)` to the cent, the lender's own payment; `A ÷ m` at a rate of 0.
  - The payments left are counted by running the schedule below with that P from today's
    balance until the balance is cleared. The last one's month is the payoff month, and
    stands in for `maturity_on` in the schedule and the working back.
  - When a month's interest on the balance is P or more, the figures are not known: the
    original terms do not fit the balance, for example after a rate change.
  - *Why not the start date plus the term:* the first payment falls a month or two after
    the start, so that end date can be a month off, which puts P off by a few dollars. The
    original terms give the payment the lender actually charges.
- **Escrow:** `next_payment − P`, when that is above 0.
- **Schedule:** each month, the interest is `B·r` to the cent, the principal is `P` less
  the interest, and the last payment clears the balance. The months are then summed by
  calendar year.
- **Past balance:** the anchor is the first recorded balance after D. Going back one
  payment for each payment day between D and the anchor, `before = (after + P) ÷ (1 + r)`
  to the cent.
- **Payment days** fall on the day of the month of `next_payment_on`, clipped to the
  month's length.
- **Without a rate or a balance, or without both a maturity date and the original terms,**
  the payment split, the schedule and the working back are "not known". Before its first
  record, the loan is held at its first recorded balance and named (13.28).

*Why not work back from the loan account's own transactions:* Plaid gives loan accounts
few or none. The payment shows in checking as a transfer that does not say how much was
principal.

### 6. Home values (Calc 16, 13.3, 13.14, 13.15)

`calculations/home_values.py`:

- **Today's value (13.3):** the latest estimate when the value source is RentCast, and
  otherwise the owner's figure.
- **The index for a property:**
  - its ZIP code's series;
  - for months the ZIP series lacks, its metro's series times `zip(F) ÷ metro(F)`, where F
    is the ZIP series' first month;
  - with no ZIP row at all, the metro series alone.
- **Past month end m:** `value(m) = today × index(m) ÷ index(newest)`, to the cent.
  - Months after the newest index month use the newest.
  - Months before `bought_in` do not count.
- **Growth stretches (13.15):** for every month `s` with `s + 120` held,
  `g = (index(s+120) ÷ index(s))^(1/10) − 1`. Slowest, typical and fastest are the lowest,
  the median and the highest `g`. For an even count, the median is the mean of the two
  middle values. They are shown to 0.1%.
- **Actual dollars.** No inflation is taken out, because issue #15 projects in future
  dollars.

*Why anchor on today's value, not on the month of the estimate:* the owner sees the value
they chose, unchanged, on Real estate, on Net worth and on the Overview. A new estimate
each month redraws the past, which is right: the past was only ever this estimate moved
along the index.

### 7. Net worth over time and what moved it (Calc 17, Calc 9, 13.24, 13.25, 11.26)

**Month ends:** `net_worth_history.month_ends(start, today)` gives, for each month end
(and today for this month):
- the parts by kind: bank and other accounts, investments, each property, credit cards,
  each loan;
- the total.

**Investments:** each account's value on the day comes from change 2a's rebuilt history.
- With no rebuilt value that day, the account is held at its earliest recorded balance and
  named.
- It is rebuilt once per request for all accounts. Performance already does the same work.

**What moved it, each month:**
- **Markets:** the investment accounts' change less money put in, from change 2a's
  `money_put_in` over the month.
- **Home values:** the change of properties held at both month ends. A property's first
  month counts in saved, with the loan and the cash that paid for it, so that buying a
  house is not a gain.
- **Saved:** the rest. It covers income less spending, loan principal paid down, and money
  that moved between accounts, which nets to 0.

**Calc 9 and 11.26:** today's figure adds each property's value. A property with no value
known is named like an account with no balance.

**The Overview's line:** it calls the same `month_ends`, so the Overview and Assets agree.
The month ends before the first refresh are now worked out, not missing.

### 8. Requests

**New read requests:**
- `GET /api/assets/net-worth?period=1Y|2Y|All`:
  - the figures, the month ends, the parts of each month and the table;
  - the parts held at an earliest balance;
  - whether the Zillow credit is shown.
- `GET /api/assets/debts`: loans with their split and years, then cards with their total.
- `GET /api/properties`:
  - each property with its figures (13.2) and the 3 growth rates;
  - the loan accounts that can be linked.

**New local-record requests:** `POST /api/properties`, `PUT /api/properties/{id}` and
`DELETE /api/properties/{id}`.
- They are added to the list in `docs/local-api.md` and to the test of requirement 5.3.
- The engine checks the ZIP code (5 digits), the state (2 letters) and the value source.
  An own value is required when the source is the owner's own. A linked loan must be an
  account of kind `loan`.

**The status answer** gains `rentcast: {this_month, free: 50, stop_at: 10}`.
- It is read from `settings.json`, so it shows on a locked or signed-out screen too, and
  it does not depend on the profile.

### 9. Screens and charts

All screens use the existing tokens, charts and table components. No new colour is added,
except one chart colour for "home values" taken from the fixed category list.

- **`NetWorthScreen`** (round 5 A):
  - **Figures across the top:** net worth, change and percentage, saved, markets and
    home values.
  - **Line:** the month-end line, with an axis that starts near the lowest value (13.27).
    It uses the existing `roundTicks` in `ui/src/charts/theme.ts`, given the lowest and
    highest values rather than 0, when every value is above 0.
  - **Bars:** the parts of each month, with a net-change mark.
  - **Table** by kind.
  - **Names and credit:** the parts held at an earliest balance are named under the chart,
    with the Zillow credit line.
- **`DebtsScreen`** (round 4 B):
  - **A section for each loan:** owed, rate, payment, next due and paid off, with one
    principal bar and one interest bar for each year.
  - **The cards table** below.
  - **Missing figures:** a figure not given reads "–", as in 10.9.
- **`RealEstateScreen`** (round 6 B, without the rental parts):
  - **One section per property,** with RentCast estimate or My own value as a switch.
  - **Figures:** value, estimate, owed, equity and typical growth.
  - **The rest:** the address and details, the loan, Add a property, and Save. Remove asks
    once to be sure.
- **`StatusScreen`** gains the line "RentCast this month: N of 50, the app stops at 10".
- **Menu:**
  - Net worth and Debts are marked built.
  - Real estate is added to Settings after Account kinds.
  - Projections › Outlook stays "Not built yet." (7.19).

### 10. The demo profile

The demo's existing Home Loan (with loan details) and Rewards Card are used. New invented
data is added:

| Data | What is added |
|---|---|
| Properties | "Home" (primary residence, RentCast estimate, linked to Home Loan) and "Cabin" (second home, own value, no loan, bought in March 2026, which tests 13.14) |
| Estimates | One for Home, 12 days before the demo's last day, so a demo refresh would not ask; two for Cabin |
| Index | An invented ZIP code, `00000` (not a real one), with values from November 2014, which gives more than 120 months |
| A second card | A card with a different due date, so Debts lists two |
| RentCast count | None: the demo never sends a request, and its count reads 0 |

`tests/test_demo_profile.py` checks that the demo holds no real ZIP code and that a demo
refresh sends 0 requests (13.8).

### 11. Documents

- **`docs/assets.md`** is new. It follows the feature-doc shape:
  - what it does; Code, Runs and Tests;
  - where the data comes from: Plaid, RentCast and Zillow;
  - where it is stored: layout 5;
  - how it is worked out: Calc 9 and 15 to 17;
  - where it shows on the screen.

  It is registered in `docs/feature-docs.toml` with:
  - `net_worth.py`, `net_worth_history.py`, `loans.py` and `home_values.py`;
  - `sources/rentcast.py` and `sources/zillow.py`;
  - `real_estate/`, the three screens, `005_real_estate.sql` and `006_loan_terms.sql`.
- **`docs/calculations.md`:** Calc 9 is updated, and Calc 15 (Loans), 16 (Home values) and
  17 (Net worth over time) are added.
- **`docs/privacy.md`:** what RentCast is sent (the address), that Zillow is sent nothing,
  `rentcast-key`, and the per-PC count file entry.
- **`docs/read-only.md`:** the two new sources, `get_lines`, and still 9 POST addresses.
- **The other docs:**
  - `docs/connected-accounts.md`: the refresh's new steps.
  - `docs/local-api.md`: the new requests.
  - `docs/profiles.md`: layouts 5 and 6.
  - `docs/style-guide.md`: the home values chart colour.
  - `docs/screen-map.md`: Net worth, Debts and Real estate rows, with their rounds and
    dates.

## Risks / Trade-offs

- **[Worked-back balances drift from the truth]** Some changes leave no transaction behind:
  interest, fees, or pending items that later post with a different amount. These make the
  worked-back balance drift.
  → Every recorded balance is an anchor, so the error is limited to the days before the
  first refresh.
  → A check on the owner's profile prints only counts: how many accounts have transactions
  that explain the change between two recorded balances to within 1%.
- **[Card balance and pending charges]** If an institution's current balance includes
  pending charges, the card's worked-back figure is off by those charges for the days
  before. → It is put right at the next anchor. The rule is noted in Calc 17.
- **[A loan that is not fixed-rate]** An adjustable rate or extra payments make the
  worked-back balances wrong. → They are put right at each recorded balance. The past
  balances are worked out, not stored, so a corrected rule changes them all.
- **[Original terms that no longer hold]** With no maturity date, a loan whose rate or
  terms were changed after it began gets a payment from terms it no longer has. → A
  payment that cannot cover a month's interest is shown as not known. A smaller mismatch
  shows as a payoff month the owner can check against a statement (task 10.4).
- **[Zillow moves or renames its files]** Zillow has changed these paths before.
  → The address is one constant.
  → A 404 reads "Zillow's file was not found" and leaves the index as it is, with past
  values held at the last index.
  → The fix is a one-line change.
- **[A 125 MB download makes one refresh a month slower]** It takes roughly 10 to 60
  seconds on a home connection. → The progress line says "Reading Zillow's home values".
  It happens at most once a day, and normally once a month.
- **[RentCast's billing month is not the calendar month]** → At 10 a month per PC, even two
  calendar months inside one billing period come to 20, well under 50.
- **[The same RentCast key on two PCs]** The counts do not add up across PCs. → Each PC
  stops at 10, so 5 PCs would be needed to reach 50. `docs/privacy.md` says to keep the
  key on one PC.
- **[The address leaves the PC]** RentCast receives the street address. The owner accepted
  this on 2026-12-13, it is the only personal detail sent, and RentCast's own log is turned
  off with `suppressLogging`.
- **[Metro names do not match]** The two files name metros differently (Context). → The
  prefix-and-state rule is tested on both forms. A property that matches nothing is held at
  today's value and named.

## Migration Plan

1. Layouts 5 and 6 are applied when an older profile is opened, inside the usual safety
   copy. They add tables and columns only, so no existing value changes.
   `tests/test_layout.py` checks that a layout 4 profile, and a layout 5 one, keep every
   value. The owner's profile is already at layout 5 from the demo, so it takes layout 6
   alone.
2. The owner's steps, written in `docs/assets.md`:
   - Create a free RentCast account and an API key on its Developer plan, and turn the
     plan on. RentCast asks for a card even for the free plan; the key is refused until
     the plan is on.
   - Run `uv run python -m tools.set_rentcast_key`.
   - Add the home in Settings › Real estate, link the mortgage, and refresh.
3. **Rollback:** a profile at layout 5 or 6 does not open in an older build, as with every
   layout step. The safety copy taken before the layout step is the way back.
4. Merge order: change 2a's pull request merges and is archived first. This branch is then
   moved onto `main`. Its deltas for 2.6 and 7.19 replace 2a's wording.

## Open Questions

- **Does RentCast answer an address it cannot value with 404, or with 200 and no price?**
  Both are handled the same way (Decision 1). The first real request will show which, and
  `docs/assets.md` records it.
- **Will RentCast's Developer plan ask for a card?** If it does, the app's stop at 10 keeps
  the bill at 0. This does not change the build.
