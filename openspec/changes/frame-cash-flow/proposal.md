# Proposal

## Why

The app can show accounts, balances and transactions, but nothing yet says where the money
goes. The owner also wants the whole menu in place now, so that screens do not have to be
moved around as each part is built. The mock-ups for the menu, the Overview and the Cash flow
views were chosen over three rounds on 2026-12-13
(https://claude.ai/artifact/VFXvoACL9rKNpVuYQ1u4pa, rounds 2 and 3).

This is the first of two changes for the whole frame. The second will cover Investments,
Assets and Projections.

## What Changes

- **The menu bar.** The header takes the round 3 look from the look mock-ups: the tabs are
  plain words, and the current one is underlined in the accent colour above a double rule.
  This replaces the index tabs (Menu B).
- **Every tab and view is in the menu.** All five tabs are shown with all their views:
  Overview, Cash flow, Investments, Assets and Projections, and Settings behind the gear. A
  view that is not built yet opens on one line: "Not built yet." The app opens on Overview.
- **Spending is renamed Cash flow.** Its views are Year grid, Calendar, By category,
  Income, Recurring and Register.
- **Overview.** It has no views row. In that row's place is a period choice written as words:
  MTD, 3M, 6M, YTD, 1Y. The default is MTD (this month so far). It shows:
  - figures across the top;
  - net worth over time;
  - spending by category against a usual period;
  - Coming up: recurring items still due this month;
  - the latest transactions.
- **Categories in two tiers.** Categories sit in groups, adapted from a common household
  budget list: 14 spending groups such as Housing, Utilities, Food and Transportation, plus
  Income and Transfers, holding 77 categories in all. Each transaction gets one category,
  taken from the first of these that applies:
  1. the owner's change to that transaction;
  2. the owner's "every time" rule for its vendor;
  3. the bank's label, matched to one of the owner's categories;
  4. otherwise, "To sort".

  Each group counts as spending, income or not counted (transfers, including money moved to
  savings and card payments). Charts colour the first 7 spending groups in the owner's
  order and draw the rest as "Other".
- **Recurring.** The app finds money that comes and goes regularly from its own history.
  An item is recurring when it comes from the same vendor at least 3 times, at a regular gap,
  for a similar amount. A yearly item needs only 2 times. Vendors that repeat, but whose
  amounts vary too much to be sure, wait in a "To sort" list. The owner marks each one
  Recurring or One-time, and the list goes away once it is empty.
- **Cash flow views.**
  - Year grid (a row for each group, opening to its categories), Calendar and By category
    (a group or a single category), each with a switch between Table and Charts.
  - Income by source, with the same switch.
  - Recurring, grouped by how often each item comes.
  - The Register gains a To sort filter and a Repeats column. A panel beside the list lets
    the owner change a transaction's category, once or every time for that vendor.
- **Settings › Categories.** This lists:
  - the owner's groups in order, what each counts as, and their categories;
  - the vendor rules, each with Remove;
  - the bank's labels, each matched to one of the owner's categories.
- **Read-only stays true.** Category and recurring choices are notes in the owner's own
  profile. Nothing is sent to a bank, and no new outside service is contacted.

## Capabilities

### New Capabilities

- `categories`: how a transaction's category is chosen, the owner's groups and categories and
  what each group counts as, vendor rules, the bank-label matching, and keeping the owner's choices across
  refreshes.
- `recurring`: finding recurring money in and out, the owner's Recurring or One-time
  decisions, and when each item is next due.
- `cash-flow`: the Cash flow tab's views (Year grid, Calendar, By category, Income,
  Recurring, Register) and the sums behind them.
- `overview`: the Overview page, its period choice, the usual period, and what is still to
  come this month.

### Modified Capabilities

- `needs`: a new top-level need, 11, to see where the money comes from and goes.
- `visual-style`: requirement 7.11 (navigation has two levels) now names Cash flow and allows
  a section with a single view and no views row. A new requirement lists every planned tab
  and view in the menu, and has a view that is not built yet say so.

## Impact

- **Engine:**
  - a new profile layout step, `003_cash_flow.sql`, adding the owner's groups and categories, vendor
    rules, bank-label matches, single changes and recurring decisions;
  - new calculation modules in `engine/household/calculations/`;
  - a new `engine/household/cashflow/` package;
  - new read requests, and new local-record requests for the owner's choices, in
    `engine/household/api/__init__.py`;
  - `connections/refresh.py` keeps the owner's choice when a pending transaction posts.
- **Screen:**
  - `AppHeader` gets the new look;
  - `SignedIn.tsx` gets every tab and view;
  - new components: the period words, the Table/Charts switch, "Not built yet" and the
    transaction panel;
  - new screens for Overview, the Cash flow views and Settings › Categories;
  - stories for each.
- **Documents:**
  - `docs/calculations.md`, new Calc sections;
  - `docs/cash-flow.md`, new and registered in `docs/feature-docs.toml`;
  - `docs/screen-map.md`, `docs/local-api.md`, `docs/style-guide.md`,
    `docs/connected-accounts.md` and `docs/profiles.md`, all updated.
- **Demo profile:** the demo's "today" is its last day, 2026-11-30, so that its periods show
  data.
- **No new outside service, package or secret.** The local requests that change records are
  added to the documented list checked by `tests/test_app_shell.py`.
