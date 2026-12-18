# Tasks

Waves (see design.md): group 1 is done first, by me. Groups 2, 3 and 4 can run side by side in their own worktrees, each test-first. Group 5 joins them and checks the whole.

## 1. Shared shapes and test files (wave 1)

- [x] 1.1 Widen the answer types in `ui/src/api/client.ts`:
  - `CalendarMonth` per design Decision 1;
  - `IncomeView` with `usual_month`, `usual_rests_on` and 12 months of deposits;
  - `YearGrid` with `income` and `latest_deposits`;
  - `ByCategoryPick` with `{ income: true }`.

  Give the engine stubs that return the new fields empty. Verify that `npm run build` (type check and build) and `uv run pytest` pass.
- [x] 1.2 Add sample answers for the new fields to the story and test fixtures, using invented names only, and the demo profile's busy day:
  - a Saturday with 14 transactions in 4 groups and a transfer, inside the demo's existing amount ranges.

  Check it does not move the recurring finder's results. Verify that `uv run pytest tests/test_demo_profile.py tests/test_recurring.py` passes.
- [x] 1.3 Create the test files more than one piece writes into, even if empty:
  - `ui/src/screens/ByCategoryIncome.test.tsx`;
  - new test functions named in the specs' **Verified by** lines.

  Verify that `uv run pytest tests/test_requirements.py` finds every named test.

## 2. Engine sums (wave 2, piece A)

- [x] 2.1 Test first, then add spending by day and group, and income by day, to `engine/household/calculations/cash_flow.py`. Verify with new cases in `tests/test_cash_flow.py`, among them a refund that lowers a group's day.
- [x] 2.2 Test first, then add the even usual line `usual_to_day` (design Decision 2). Verify that its last day equals the usual month, and that 3,100.00 on 13 December of 31 days gives 1,300.00.
- [x] 2.3 Test first, then add income's usual month: the median of whole months before, up to 12 (requirement 11.19, Decision 3). Verify the short-history and no-whole-month cases.
- [x] 2.4 Fill the calendar answer, using `month_ahead` for the bills due and the spending still to come:
  - `days[].groups`, `to_sort`, `income` and `due`;
  - `transactions`, `groups`, `usual_month`, `usual_to_day`, `through` and `still_to_come`.

  Verify that the endpoint tests show `due` only after today in the current month, and no `still_to_come` in a past month.
- [x] 2.5 Fill `income` (usual month, 12 months of deposits) and `year_grid` (`income`, `latest_deposits`) from one shared helper. Verify that both endpoints' tests agree to the cent.
- [x] 2.6 Write up Calc 8 in `docs/calculations.md`: by day and group, bills due on a day, the even usual line, and income's usual month, with worked examples. Verify that the requirements check passes.

## 3. Year grid and By category screens (wave 2, piece B)

- [x] 3.1 Test first, then rebuild `YearGridScreen` (requirement 11.15):
  - the table on top;
  - "Spending by group" and "Income by source" side by side below it, the second with each source's total and share, and the "so far" line.

  Verify that `YearGridScreen.test.tsx` passes and its story shows both panels.
- [x] 3.2 Test first, then put "Income" first in `ByCategoryChoice`, and add `ByCategoryIncome` from `IncomeScreen` (requirement 11.19): figures, chart beside "Shares" over "Each month", deposits beneath. Verify with `ByCategoryIncome.test.tsx::shows each income source by month`.
- [x] 3.3 Test first, then give `ByCategoryScreen` the one layout (requirement 11.17): the chart beside "Each month" (and "Shares" for a group), transactions beneath, the chart `grow="row"`. Verify that `ByCategoryScreen.test.tsx` passes.
- [x] 3.4 Remove `TableOrCharts`, `ShowAs` and `showAs` with their tests; remove the Income view from `views.tsx` and `SignedIn`; fetch `getIncome` when Income is chosen. Verify:
  - an unknown `#cash-flow/income` address opens the first view;
  - `npm test` and `npm run build` pass.
- [x] 3.5 Update `docs/cash-flow.md` (Year grid, By category, Income) and drop the Table and Charts example from `docs/style-guide.md`. Verify that the feature-docs check passes.

## 4. Calendar screen (wave 2, piece C)

- [x] 4.1 Test first, then add an optional `reference` line to `TrendChart`: dashed, quiet, labelled at its end. Verify with a `TrendChart.test.tsx` case and a story.
- [x] 4.2 Test first, then build the month grid (requirements 11.16 and 11.30):
  - taller day cells of a fixed height, about 88 px, with the chart below growing with the window (design Decision 7);
  - each cell with its spent figure, a bar split by group, "+$N in", and "N due" on later days;
  - a day chosen with a button, marked by an outline;
  - no legend.

  Verify with `CalendarScreen.test.tsx::shows each day's spending` and `::marks money in and bills to come`.
- [x] 4.3 Test first, then build the day list beside the month (requirement 11.29):
  - groups in the owner's order, each with a swatch and subtotal;
  - To sort, then money in, then "Not counted" transfers;
  - the day's spending as the total;
  - the latest day with a transaction chosen first;
  - a line for an empty day.

  Verify with `::lists the chosen day by group`.
- [x] 4.4 Test first, then add the figures (spent so far, usual by now, biggest day, still to come) and the "Added up by day" chart against `usual_to_day` (requirement 11.31). Verify with `::compares the month with a usual month`, including a past month and no usual month.
- [x] 4.5 Update the Calendar section of `docs/cash-flow.md`. Verify that the feature-docs check passes.

## 5. Join, checks and look (wave 3)

- [x] 5.1 Merge the three pieces. Verify that `uv run pytest` (the requirements and feature-docs checks included), `npm test` and `npm run build` all pass.
- [x] 5.2 Update the screen-fill check (design Decision 8):
  - `measure.ts` measures By category again with Income chosen, and no longer the "Show as" switch;
  - the eight #22, #23 and #24 entries come off `known-gaps.json`.

  Verify that `npm run test:fill` passes at both sizes with no new gap, and that the overlap rule passes.
- [x] 5.3 Record the choices in `docs/screen-map.md`:
  - the Year grid, Calendar and By category rows, "Round 9, 2026-12-17";
  - the Income row to "Set aside";
  - the round 9 options not chosen for these views set aside;
  - the line about the Table and Charts switch reworded.

  Verify that the feature-docs check passes.
- [x] 5.4 Screenshot the stories and the demo app at 1280 × 800 and 2560 × 1440 (Year grid; By category for a group, a category and Income; Calendar this month and last). Compare them with the round 9 boards and fix any overlap, clipping or empty band. Tab through the calendar's days and the day list. Verify by looking at each screenshot.
- [x] 5.5 Run the window tests that the owner's open app does not block, and the CI checks on the PR (Checks, Window, Secret scan). Verify that all are green.

## Workflow follow-up

- Open one PR that closes #22, #23 and #24, and names epic #51 without closing words. Relay status on each card.
- Remind the owner of the in-person demo check: the three views at their own window size.
- Archive the change after the owner merges, then start the next round 9 change (Recurring, Register, Holdings, Accounts, #65, #72).
