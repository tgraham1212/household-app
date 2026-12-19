# Design

## Context

- **Register.**
  - The engine sends the Register 100 transactions at a time (`cashflow/views.py::transactions`). It reads every row into memory, filters them by account, Show and vendor, then cuts out the page.
  - The screen draws the list with the shared `DataTable`. Its headings are plain text.
- **Trades.**
  - The engine sends every trade at once (`investments/views.py::trades`). It filters them by account type, term and year, and builds the figures, the groups and the list from what is left.
  - "Taxes on trades" and "Long term soon" are worked out from every Brokerage trade and lot, whatever the choices.
- **Where the choices live.** Each view's choices are kept in `SignedIn.tsx`: `registerAt` (account, page, Show, vendor) and `tradesAt` (accounts, term, year). They outlive moving between views. `SignedIn` is dropped when the app locks, so they clear then.
- **The look.** The owner chose round 10, option C, for both screens (2026-12-18):
  - On the Register, the search box sits in the list's title line.
  - On Trades, the search box sits in the views row, because it narrows the whole view.
  - Headings are small buttons with a sort arrow. A heading that filters has a funnel, and is drawn brighter and underlined while its filter is on.
  - Only the Category heading (Register) and the Gain heading (Trades) open a menu.

## Goals / Non-Goals

**Goals:**
- Find transactions by description, vendor or amount.
- Filter the Register by group or category, and sort it by any column, including group then category.
- Find trades by symbol, name or account, show gains or losses only, and sort Trades sold by any column.
- Keep the counts right: a page of the Register, and the figures on Trades, always follow the search.

**Non-Goals:**
- Saved searches. No search, filter or sort is written to disk.
- Filters in other headings, such as a date range or an amount range. The Account heading only sorts, because the account picker already filters.
- Changing what "Taxes on trades" or "Long term soon" cover.
- Searching the Holdings or Performance views.

## Decisions

### 1. The Register's search, filter and sort run in the engine

The list comes a page at a time, so only the engine can search and sort every transaction. Both `/api/transactions` and `/api/accounts/{id}/transactions` take four more parameters, each one optional:

| Parameter | Values | Default |
|---|---|---|
| `q` | the typed text, up to 100 characters | none |
| `categories` | category ids, comma separated | every category |
| `sort` | `date`, `account`, `description`, `category`, `amount` | `date` |
| `order` | `asc` or `desc` | `desc` for date, `asc` for the rest |

The answer gains `of`. That is how many transactions the account, Show and vendor choices hold before the search and the category filter. `total` stays the number that match.

The work runs in this order: account → vendor → Show → search → categories → sort → page. The To sort count still counts the account's transactions before the search. The Show switch's "To sort (24)" keeps meaning what needs sorting, not what matches.

Considered: searching in the screen. Rejected, because the screen holds only one page.

### 2. What the search matches

- The text is cut into words at spaces. A transaction matches when **every** word is found, case ignored, in its description, its merchant as the bank gave it, or its vendor's name. So "farmers market" finds "Saturday Farmers Market".
- **Amounts.** A word that is a number, such as `48.33`, `$48.33`, `-48.33` or `1,204`, also matches by amount, with the sign ignored:
  - with cents, it matches that exact amount;
  - without cents, it matches the whole dollar, so `48` matches 48.00 to 48.99.

  The word is still tried as text as well, so "7702" finds a card number in a description. The amount is compared in minor units, never as a float.
- Extra spaces are ignored. An empty search is the same as none.

### 3. Sorting the Register

- **Date:** the posted day, then the id, so ties keep a fixed order.
- **Account:** the account's name.
- **Description:** the vendor's name, case ignored.
- **Category:** the owner's group order (Settings › Categories), then the category order within the group, with uncategorised ("To sort") last.
- **Amount:** signed. `asc` puts the largest amount out first; `desc` puts the largest amount in first.

For every column but Date, equal values are newest first. The screen draws a small group row (the group's name) above each group's first row on a page, only while sorted by category. This matches the mock-up.

### 4. Trades' search and gain choice run in the engine

`/api/investments/trades` gains:
- `q`: the typed text, as in Decision 2 but matching symbol, security name and account name, with no amount rule;
- `gain`: `any`, `gains` or `losses`.

They join the existing `wanted()` test, so the figures, the chart, the groups and the list follow them with no other change. The answer gains `of`, the count before `q` and `gain`.

- `gains` is a gain above 0. `losses` is a gain of 0 or below, the same split "Sold with a gain" already uses, so "0 of 4" adds up.
- A trade with no known cost has no gain. It is kept under `any` and left out of `gains` and `losses`.

"Taxes on trades" and "Long term soon" stay as they are. They already ignore the account, term and year choices, because tax is owed on a whole year's Brokerage sales. A tax figure for INTC's sales alone would not be a tax anyone pays. The owner's answer on 2026-12-18 named "figures, dots, groups and the list". The round 10 mock-up narrowed the tax tables too; this plan follows the answer, and the pull request says so.

### 5. Trades sorts in the screen

The list arrives whole, and sorting it changes no figure, so the screen sorts it. Every heading sorts:
- Symbol, Account and Term from A to Z;
- the dates oldest or newest first;
- the numbers largest or smallest first.

Equal values are newest sold first. The Gain menu's "Largest gain first" and "Largest loss first" are the Gain column's two orders.

### 6. Two shared pieces

- **`SearchBox`** (`ui/src/components/SearchBox.tsx`): a text field with a magnifier and a label for screen readers. It tells its owner the text 300 ms after the last key, and at once on Enter. Escape empties it. The browser's own clear cross is hidden; "Clear all" does that job.
- **`ColumnHeading`** (`ui/src/components/ColumnHeading.tsx`): a heading button with:
  - a sort arrow, ↑ or ↓, on the heading in use, and `aria-sort` on its cell;
  - an optional funnel that shows a filter is on, with the heading brighter and underlined;
  - an optional menu, a small panel under the heading that closes on Escape or a click outside;
  - keyboard reach: Tab, Enter and the arrow keys inside the menu.

  `DataTable` keeps taking any heading. It gains an optional `sort` on a column for `aria-sort`. The Trades tables, which are drawn by hand, use `ColumnHeading` directly.

Colours come from the existing tokens: muted text for headings, strong text for the one in use, and the accent for the funnel. No new colour is needed. If one is, it gets a token and pairings, as the colour rule requires.

### 7. The choices live in `SignedIn` until the app locks

- `registerAt` gains `q`, `categories` and `sort`.
- `tradesAt` gains `q`, `gain` and `sort`.

They sit beside the existing choices, so they outlive moving between views and clear when `SignedIn` is dropped at a lock. Nothing goes to `localStorage` or to the engine's stored settings.

The engine sees the search text only in the request's address. It keeps no copy and logs it nowhere: the engine runs with `log_level="warning"`, so addresses are not logged.

Changing the search, the categories or the sort sends the Register back to page 1. Changing the account, Show or the vendor keeps the search and filters.

### 8. How the work is split

This follows the waves in the project's apply lessons.

- **Wave 1 (lead)** does the shared files, so no two helpers edit the same file:
  - the new parameters and `of` in `client.ts`;
  - engine routes that accept the new parameters and ignore them, with `of` equal to `total`;
  - sample answers;
  - the new state in `SignedIn.tsx`, passed down to the two screens with handlers;
  - `SearchBox` and `ColumnHeading`, with their own tests and stories, and `DataTable`'s `sort`;
  - `test.todo` placeholders for every test the specs name;
  - empty engine test files `tests/test_register_search.py` and `tests/test_trades_search.py`.
- **Wave 2:** four helpers, each in its own worktree, working test-first:
  - **A. Register engine:** search, amounts, categories, sort, `of` and paging (Decisions 1 to 3), plus Calc and `docs/cash-flow.md` text for them.
  - **B. Register screen:** the search box in the title line, every heading, the Category menu with its group checklist, group rows, and the count with Clear all. Stories updated.
  - **C. Trades engine:** `q`, `gain` and `of` (Decision 4), plus the `docs/investments.md` text.
  - **D. Trades screen:** the search box in the views row, every heading, the Gain menu, sorting in the screen (Decision 5), and the count with Clear all. Stories updated.

  A and B, and C and D, meet only at the answer shapes fixed in wave 1. Each screen helper tests against the sample answers, and each engine helper against the engine.
- **Wave 3 (lead):**
  - join the four;
  - run every check: pytest, ruff, vitest, the build, the stories and the screen-fill check at both sizes;
  - docs: `docs/screen-map.md` rows, `docs/local-api.md` and `docs/style-guide.md`;
  - screenshots for the pull request.

### 9. Docs move with the code

| Doc | What it gains |
|---|---|
| `docs/cash-flow.md` | the Register's search, sort and filter, and what counts as a match |
| `docs/investments.md` | the Trades search and gain choice, and why taxes stay whole |
| `docs/calculations.md` | nothing: matching and sorting are not calculations, and the gain split is the one "Sold with a gain" already uses |
| `docs/local-api.md` | the new parameters and `of` |
| `docs/style-guide.md` | `SearchBox` and `ColumnHeading` |
| `docs/screen-map.md` | Register and Trades rows: round 10, option C |

## Risks / Trade-offs

- **[Risk]** The engine reads and sorts every transaction on each keystroke. The owner's profile holds a few thousand, which takes milliseconds in memory. The 300 ms pause keeps requests few. If it ever feels slow, the sorted list can be cached per profile version.
- **[Risk]** A number typed as a search matches by amount and by text, so "48" also finds "Store #48". → This is accepted: the owner sees both, and more words narrow it.
- **[Risk]** The Category menu's checklist is long with many categories → it scrolls inside the menu, as in the mock-up, with the groups as headings.
- **[Risk]** The two heading menus are new kinds of pop-up and could fall outside the window at the right edge → `ColumnHeading` keeps its menu inside the window, and the screen-fill check sees it.
- **[Trade-off]** Taxes on trades and Long term soon do not follow the search (Decision 4). They follow the same rule as today's choices, and the pull request asks the owner to confirm.
