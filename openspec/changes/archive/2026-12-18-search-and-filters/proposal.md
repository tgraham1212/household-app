# Proposal

## Why

The Register lists every transaction, 100 to a page, newest first. To find one purchase the owner has to page through it. To see one group's spending, the owner has to read the whole list. Trades sold has the same problem: there is no way to find one stock's sales, or to see only the losses (#25, #29).

On 2026-12-18 the owner chose option C from the round 10 mock-ups on the design canvas (page "Round 10") for both screens: a search box, with filters and sorting in the column headings, like a spreadsheet. This is epic #52.

## What Changes

- **Register (Cash flow › Register).**
  - A search box sits at the right of the list's title line. It finds transactions by description, vendor or amount.
  - Each column heading sorts the list: Date, Account, Description, Category and Amount. Clicking a heading again turns its order around. Newest first stays the starting order.
  - The Category heading opens a menu with two parts:
    - "Sort by group, then category", which follows the owner's own order of groups and categories;
    - a checklist of groups with their categories under them. Ticking a group ticks all of its categories.
  - The list title shows how many match, for example "26 of 649", with "Clear all" beside it while anything is set.
  - Search, filter and sort work with the choices already there: Show (All, To sort, Recurring, One-time), the account picker, and "Show all N in the list" for one vendor.
  - The engine does the work, because the list comes a page at a time.
- **Trades (Investments › Trades).**
  - A search box joins the views row after the Sold choice. It finds trades by symbol, security name or account.
  - The Gain heading opens a menu that shows Gains, Losses or Any, and sorts by largest gain or largest loss first.
  - Every other heading sorts the list, and newest sold stays the starting order.
  - The search and the Gain filter narrow the figures, the dots, By group and the list, as the account, term and year choices do today. Like those choices, they leave "Taxes on trades" and "Long term soon" for all Brokerage trades. A tax estimate for part of a year's sales would not be a tax.
  - "Trades sold" shows how many match, for example "2 of 10", with "Clear all".
- **Both screens.**
  - The search, filters and sort stay set while the owner moves around the app. They clear when the app locks. Nothing about them is written to disk.
  - A shared search box and a shared column heading, with its sort arrow and its menu, are made once and used by both screens.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cash-flow`: new requirements 11.40 to 11.44 for the Register's search, headings, count and memory.
- `investments`: new requirements 12.55 to 12.59 for the Trades search, Gain heading, other headings, count and memory. Requirement 12.40 changes so that the list is newest first only until the owner sorts it.

## Impact

- **Engine:**
  - `engine/household/cashflow/views.py::transactions` takes a search, categories, a sort column and an order, and reports how many matched out of how many.
  - `engine/household/investments/views.py::trades` takes a search and a gain choice, and reports the same counts.
  - The routes in `engine/household/api/__init__.py` pass them through.
  - No new stored data, no migration and no outside service.
- **Screen:**
  - `ui/src/api/client.ts`.
  - `ui/src/SignedIn.tsx`, which holds the choices until the app locks.
  - `ui/src/screens/TransactionsScreen.tsx`, `ui/src/screens/views.tsx` (the Register table) and `ui/src/screens/TradesScreen.tsx`.
  - Two new shared components in `ui/src/components/`: a search box and a column heading with a menu.
- **Docs:**
  - `docs/cash-flow.md`, `docs/investments.md`, `docs/local-api.md` and `docs/style-guide.md`;
  - the Register and Trades rows of `docs/screen-map.md`.
- **Read-only:** searching, filtering and sorting change nothing in the profile.
