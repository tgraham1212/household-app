# Tasks

Waves (see design.md, Decision 8):
1. Group 1 is done first, by me.
2. Groups 2, 3, 4 and 5 run side by side, each in its own worktree and each test-first.
3. Group 6 joins them and checks the whole.

This plan merges on its own. The build goes in a new branch and pull request once the owner says to apply it.

## 1. Shared shapes, state and pieces (wave 1)

- [x] 1.1 Widen `ui/src/api/client.ts`:
  - `listTransactions` takes an options object with `q`, `categories`, `sort` and `order` beside the current ones;
  - `TransactionPage` gains `of`;
  - `getTrades` takes `q` and `gain`;
  - `Trades` gains `of`.

  Make both transaction routes and the trades route accept the new parameters (design Decisions 1 and 4), check their values, ignore them, and answer `of` equal to `total`. A bad value answers 400 with a plain message. Verify that `npm run build` and `uv run pytest` pass.
- [x] 1.2 Add `of` to the sample answers in `ui/src/fixtures/sample.ts`. Add enough invented transactions and trades to show each state from the mock-ups:
  - a word that matches several vendors;
  - an amount;
  - two groups' categories;
  - three sales of one symbol, two at a loss.

  Done with the trades already in the sample (two AAPL sales; five losses), which `tradesView` now narrows as the engine does: three more INTC sales would have changed every Trades test's counts. The Register gains `marketPage`, "market" across three groups.

  Verify that the existing stories and tests still pass with `npm test`.
- [x] 1.3 Test first, then build `ui/src/components/SearchBox.tsx` and `ui/src/components/ColumnHeading.tsx` (Decision 6), with stories. Give `DataTable` an optional `sort` on a column for `aria-sort`. Verify with their tests:
  - the 300 ms pause, Enter and Escape;
  - the arrow and `aria-sort`;
  - the funnel and brighter heading while a filter is on;
  - the menu opening, closing on Escape and on a click outside, staying inside the window, and working by keyboard.
- [x] 1.4 In `ui/src/SignedIn.tsx`, give `registerAt` the fields `q`, `categories` and `sort`, and `tradesAt` the fields `q`, `gain` and `sort` (Decision 7). Pass them, with handlers, to `TransactionsScreen`, `TradesScreen` and `TradesChoice` as new props (`narrow`, `onNarrow`) the screens ignore for now. Changing the search, the categories or the sort sends the Register to page 1. Test first: `SignedIn.test.tsx::keeps the register's search until the app locks` and `::keeps the trades search until the app locks` (requirements 11.44, 12.59). Both are written in full and skipped (`test.skip`) until the search box and Gain menu exist; pieces B and D each turn on their own.
- [x] 1.5 Create the test files the pieces write into. This was done in the plan, so the requirements check passes:
  - `test.todo` entries for every screen test the specs name, in `TransactionsScreen.test.tsx`, `TradesScreen.test.tsx` and `SignedIn.test.tsx`;
  - `tests/test_register_search.py` and `tests/test_trades_search.py`, with a skipped placeholder for each test the specs name.

  Each piece replaces its placeholders with real tests. Group 6 checks that none is left.

## 2. Register engine (wave 2, piece A)

- [x] 2.1 Test first, then add the search (Decision 2) to `cashflow/views.py::transactions`, after account, vendor and Show, keeping the To sort count unsearched. Verify with `tests/test_register_search.py::test_search_finds_words_and_amounts`:
  - "farmers market" matching across words;
  - case ignored;
  - "48.33" and "-48.33" matching one amount;
  - "$48" matching 48.00 to 48.99 in or out;
  - "1,204" read as a number;
  - "7702" found as text;
  - an empty search;
  - text over 100 characters refused.
- [x] 2.2 Test first, then add `categories`, `sort`, `order` and `of` (Decisions 1 and 3). Verify with `::test_category_heading` and `::test_sort_by_column`:
  - the owner's group and category order;
  - To sort last;
  - newest first within ties;
  - amount out first, then in first;
  - paging through 230 matches;
  - `of` counting before the search;
  - an unknown category id refused.
- [x] 2.3 Write the Register's search, sort and filter into `docs/cash-flow.md`. Verify that the feature-docs check passes.

## 3. Register screen (wave 2, piece B)

- [x] 3.1 Test first, then put `SearchBox` in the list's title line and the count with "Clear all" beside the title (requirements 11.40, 11.43). The empty list reads "No transactions match." Verify with `TransactionsScreen.test.tsx::searches descriptions, vendors and amounts` and `::shows how many match and clears them`.
- [x] 3.2 Test first, then make every Register heading a `ColumnHeading` that sorts. The Category heading's menu holds:
  - "Sort by group, then category";
  - the group checklist, where ticking a group ticks its categories;
  - "N categories" and Clear.

  While sorted by category, draw a group row above each group's first row on the page (requirements 11.41, 11.42). Verify with `::sorts by group and filters by category` and `::sorts by any heading`.
- [x] 3.3 Update `TransactionsScreen.stories.tsx` with a search on, a category filter on with the menu open, and sorted by amount. Verify with `npm test`.

## 4. Trades engine (wave 2, piece C)

- [x] 4.1 Test first, then add `q`, `gain` and `of` to `investments/views.py::trades` (Decision 4). Verify with `tests/test_trades_search.py::test_search_narrows_the_view` and `::test_gain_choice`:
  - "intc" matching symbol, "intel" matching name, "rollover" matching account;
  - the figures, groups and list narrowed;
  - taxes and Long term soon unchanged;
  - a trade with no cost kept under any only;
  - a break-even trade counted as a loss;
  - `of` counting before the search.
- [x] 4.2 Write the Trades search and gain choice, and why taxes stay whole, into `docs/investments.md`. Verify that the feature-docs check passes.

## 5. Trades screen (wave 2, piece D)

- [x] 5.1 Test first, then put `SearchBox` in the views row after the Sold choice, and the count with "Clear all" beside "Trades sold" (requirements 12.55, 12.58). Verify with `TradesScreen.test.tsx::searches symbols, names and accounts` and `::shows how many match and clears them`.
- [x] 5.2 Test first, then make every Trades sold heading a `ColumnHeading` that sorts in the screen (Decision 5). The Gain heading's menu offers Gains, Losses and Any, and Largest gain first and Largest loss first (requirements 12.56, 12.57, 12.40). Verify with `::filters gains or losses`, `::sorts by any heading` and `::lists each trade sold`.
- [x] 5.3 Update `TradesScreen.stories.tsx` with a search on and the Gain menu open on Losses. Verify with `npm test`.

## 6. Join and check (wave 3)

- [x] 6.1 Merge the four pieces into the build branch. Verify that every test passes:
  - `uv run pytest`;
  - `uv run ruff check` and `ruff format --check`;
  - `npx vitest run`;
  - `npm run build`.
- [x] 6.2 Run the screen-fill check (`npm run test:fill`) at both sizes with a search on and a heading menu open on each screen. Verify that it passes with no new known gaps.
  - Note: the check makes a choice in each heading menu and closes it before measuring. An open menu covers the rows on purpose, which the overlap rule would flag, so the open menus were checked in the screenshots (6.4).
- [x] 6.3 Update the docs (done in wave 1, with the shared files; check them again after the join):
  - the Register and Trades rows in `docs/screen-map.md` (round 10, option C);
  - the new parameters and `of` in `docs/local-api.md`;
  - `SearchBox` and `ColumnHeading` in `docs/style-guide.md`.

  Verify that the feature-docs and requirements checks pass.
- [x] 6.4 Take screenshots of both screens on the demo profile with a search and a filter on, for the pull request.
- [x] 6.5 Remind the owner of the in-person check, on the demo profile and then their own:
  - search a vendor and an amount;
  - tick a group;
  - sort by each heading;
  - choose Losses on Trades;
  - move away and back;
  - lock and sign in again.
