# Proposal

## Why

The app can show each account's balance today, but it can't yet answer three questions:

- What does the household own and owe, the house included?
- How has that changed over time?
- Where does each debt stand?

The Overview's net worth line has only a few days behind it, because balances are recorded
once per refresh. The house is missing from net worth altogether.

This is change 2b-1 of the whole frame (GitHub issue #14), and it records the decisions made
on 2026-12-14. The views were chosen in the frame mock-ups
(https://claude.ai/artifact/VFXvoACL9rKNpVuYQ1u4pa):

- Net worth: round 5 A;
- Debts: round 4 B;
- Settings › Real estate: round 6 B.

Change 2b-2, Projections (issue #15), comes next. It needs this change's house values,
growth band, net worth history and loan schedules.

## What Changes

- **Settings › Real estate** (new). Each property has its own section:
  - **Name and use:** primary residence or second home.
  - **Address,** plus optional beds, baths, square feet and the month it was bought.
  - **Value:** either the RentCast estimate or the owner's own figure.
  - **Linked loan:** one of the loan accounts, or none.
  - **Figures:** value, estimate, owed, equity, and typical yearly growth.

  The owner can add and remove properties. Rentals are not part of this change (issue #13).
- **Today's value from RentCast.** RentCast is a free service that estimates a home's value.
  - **When it is asked:** during a refresh the owner asks for, and only for a property whose
    latest estimate is more than 30 days old.
  - **What is sent:** the address and the optional details only. Requests are sent with
    GET, with the key in a header and RentCast's request log turned off.
  - **Limit:** RentCast bills every request past 50 a month instead of refusing it, so the
    app stops itself at 10 a month on this PC.
  - **Counter:** Settings › Status shows "RentCast this month: N of 50, the app stops
    at 10".
- **Past values and growth from Zillow.** Zillow publishes a free monthly index of home
  values for each ZIP code.
  - **The download:** once a month, after Zillow updates it on the 16th, the app downloads
    the whole national file. Nothing about the owner is sent.
  - **What is kept:** only the rows for the properties' ZIP codes. When a ZIP code's data is
    missing, the app uses the index for its metro area.
  - **How it is used:**
    - a property's past values follow the index back from today's value;
    - the ZIP code's slowest, typical and fastest 10-year stretches are worked out for
      change 2b-2.
  - **Credit:** "Home values: Zillow" is shown wherever these figures appear, as Zillow's
    terms require.
- **Net worth over 2 years.** Each month end is worked out from:
  - **investment accounts:** the rebuilt history from change 2a;
  - **bank and card balances:** worked back from 24 months of transactions;
  - **loans:** worked back from each loan's rate, payment and balance. When the lender gives
    no maturity date, the payment comes from the loan's original amount and term;
  - **properties:** today's value, moved back along the Zillow index.
- **Assets › Net worth:**
  - **Line chart:** net worth at each month end, on an axis close to the figures, so changes
    are visible.
  - **Bars:** what moved net worth each month, split into saved, markets and home values.
  - **Table:** each kind of asset and debt at 5 month ends.
  - **Periods:** 1Y, 2Y and All.
- **Assets › Debts:**
  - **Each loan first,** the home's mortgage at the top:
    - owed, rate and next due date;
    - the payment, split into principal and interest plus escrow;
    - the month it is paid off;
    - principal and interest for each year until then.
  - **The cards below:** owed, statement balance, minimum payment, due date and rate.
- **Net worth includes property values.** This applies on the Overview too, and the
  Overview's net worth line uses the same 2-year history.
- **Read-only stays true:**
  - RentCast and Zillow are read with GET requests only, and no POST address is added.
  - Properties are kept in the owner's profile only.

Not in this change: rentals (issue #13), and the Projections views and their assumptions
(issue #15).

## Capabilities

### New Capabilities

- `real-estate`: the properties the owner records, and their values:
  - the RentCast estimate: when it is asked for, what is sent, the limit and the counter;
  - the Zillow index: when it is read, what is kept, and the metro fallback;
  - past values, and the 10-year growth stretches;
  - the source line;
  - the Settings › Real estate view.
- `assets`: what the household owns and owes over time:
  - bank and card balances worked back from transactions;
  - each loan's payment, schedule and past balances;
  - net worth at each month end, and what moved it;
  - the Net worth and Debts views.

### Modified Capabilities

- `needs`: a new top-level need, 13: what the household owns and owes.
- `overview`: requirement 11.26 now counts each property's value in net worth.
- `data-privacy`: requirement 2.6, the allow list, now holds 4 hosts:
  - Plaid's and Tiingo's;
  - `api.rentcast.io`;
  - `files.zillowstatic.com`.
- `visual-style`: requirement 7.19's example of a view not built yet moves from Assets ›
  Net worth to Projections › Outlook.

## Impact

- **Engine:**
  - **Data sources:**
    - `engine/household/sources/rentcast.py` and `engine/household/sources/zillow.py`,
      both read with GET only.
    - Both hosts are added to `allowed_hosts.py`, each with its reason.
    - `net.py` gains a way to read a large file a line at a time, so the 125 MB Zillow file
      is never held in memory whole.
  - **Key:** a new secret, `rentcast-key`, added with `tools/set_rentcast_key.py` in the
    same way as Tiingo's key.
  - **Counter:** the RentCast count is kept per PC in the app's settings file. It goes
    through the existing `ProfileStore.set_setting`, so no new file writer is added.
  - **Layout step:** a new profile layout step, `005_real_estate.sql`, holding:
    - properties;
    - RentCast estimates;
    - the Zillow index rows.

    A second step, `006_loan_terms.sql`, keeps each loan's original amount and term. It
    was added after the owner's demo found a lender that gives no maturity date.
  - **Calculations:**
    - Calc 9 (net worth) gains property values.
    - New sections Calc 15 (loans), Calc 16 (home values) and Calc 17 (net worth over
      time), each with a new module in `engine/household/calculations/`.
  - **Refresh:** `connections/refresh.py` reads RentCast and Zillow after Tiingo.
  - **Requests:**
    - new read requests for Net worth, Debts and properties;
    - local-record requests to add, change and remove a property;
    - the RentCast count in the status answer.
- **Screen:**
  - **New screens:** `NetWorthScreen`, `DebtsScreen` and `RealEstateScreen`.
  - **Status:** `StatusScreen` gains the RentCast counter.
  - **Overview:** its net worth line uses the new history.
  - **Menu:**
    - Net worth and Debts are marked built.
    - Real estate is added to Settings, after Account kinds.
- **Demo profile:**
  - gains 2 invented properties: a home with a stored RentCast estimate, linked to the
    demo's Home Loan, and a second home with the owner's own value;
  - gains an invented ZIP code with 12 years of index values, so it never contacts RentCast
    or Zillow.
- **Documents:**
  - `docs/assets.md` is new and registered.
  - `docs/calculations.md` gains Calc 15 to 17 and an updated Calc 9.
  - These are updated: `docs/privacy.md`, `docs/read-only.md`,
    `docs/connected-accounts.md`, `docs/local-api.md`, `docs/screen-map.md` (with the chosen
    mock-ups), `docs/profiles.md` and `docs/style-guide.md`.
- **Cost:** none.
  - RentCast: at most 10 requests a month, against 50 free.
  - Zillow's research files are free with credit to Zillow.
- **Before this can merge:**
  - change 2a's pull request (frame-investments) must merge and be archived first, because
    this branch is built on it;
  - the owner needs a RentCast account and its key on this PC before real estimates are
    read.
