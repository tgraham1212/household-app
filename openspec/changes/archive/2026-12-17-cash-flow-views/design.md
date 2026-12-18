# Design

## Context

See proposal.md for why. The views are built today as follows:

- **Year grid, By category and Income** each switch between a table and charts with `TableOrCharts`, held as `showAs` in `ui/src/SignedIn.tsx`.
- **The engine's view builders** are in `engine/household/cashflow/views.py`:
  - `year_grid` gives spending by group and month;
  - `income` gives income by source and month, with the latest month's deposits;
  - `by_category` gives one group or category.
- **The calendar endpoint** gives only each day's spent total (`calendar`, requirement 11.16). The day's split by group, its transactions, its money in, the bills due and the usual month are all missing.
- **The usual month** (Calc 7, `cash_flow.usual_months`) exists for spending categories only.
- **Bills to come in the month** (`cash_flow.month_ahead`, Calc 8) already exists for the Overview.
- **The screen-fill check** (`ui/e2e/screen-fill.spec.ts`, `ui/e2e/measure.ts`) steps through the views-row button groups "Period" and "Show as". It cannot see a choice made in a drop-down.

## Goals / Non-Goals

**Goals:**

- Each answer from the engine carries everything its screen shows, so a screen makes one request and adds up nothing that the engine already sums.
- Every new sum is exact in minor units and has a Calc entry.
- The eight #22, #23 and #24 gaps leave `known-gaps.json`, and no new gap is added.

**Non-Goals:**

- The other round 9 picks: Recurring, Register, Holdings, Accounts (#65, #72), the Cash and Net worth charts (#67, #34), and the Overview (#18). They come in the next three changes.
- Changing a category from the calendar's day list. Its rows are read only, as in By category; the Register is where a category changes.
- A usual month for each income source. Income has one usual month in all.

## Decisions

### 1. The calendar answer carries the whole month

`GET /api/cash-flow/calendar?month=` keeps its address and its fields, and gains:

- **On each day:**
  - `groups`: `[{group_id, spent}]`, the spending groups with any spending that day;
  - `to_sort`: spending not yet in a category;
  - `income`: the money that came in;
  - `due`: the count of recurring bills next due that day: the items that count as spending, the same ones `still_to_come` adds up, so a paycheck to come is not a bill. It is set only on days after today in the current month, and is 0 otherwise.
- **For the month:**
  - `transactions`: every transaction in the month, in the Register's row shape, plus `counts_as` and `group_id`.
  - `groups`: the spending groups' names, positions and colours, in the owner's order.
  - `usual_month` and `usual_rests_on`.
  - `usual_to_day`: the usual month added up evenly by day, one figure for each day.
  - `through`: the last day counted. That is today in the current month and the last day in a past month.
  - `still_to_come`: Calc 8's spending to come, set in the current month only.

The screen picks the chosen day's rows from `transactions`, so choosing a day needs no request.

*Alternative:* a second endpoint for one day's transactions. It was not chosen: a month is at most a few hundred rows on this PC, and each click would wait on the engine.

### 2. The usual line is spread evenly, by whole cents

`usual_to_day[d] = round(usual_month × d ÷ days_in_month)`, worked in `Fraction` and rounded half away from zero to the cent. The last day therefore equals the usual month exactly.

"Usual by now" on screen is `usual_to_day[through]`. It is not worked out again in the screen. The rule goes in Calc 8 with a worked example: on 13 December, 3,100.00 × 13 ÷ 31 = 1,300.00.

*Alternative:* the median spending added up to each day of past months. It follows the shape of a month (rent on the 1st), but it needs much more history and is harder to explain. The owner chose the even line on the board.

### 3. Income's usual month uses 11.14's rule

`cash_flow.usual_months` gains a twin for income: the median of each whole month's income before the current one, using up to the 12 most recent. It is one figure, not one per source.

`income` gains:

- `usual_month` and `usual_rests_on`;
- `deposits` widened from the latest month to the 12 months, newest first, with `latest_month` kept for the Year grid's "so far" line.

### 4. The Year grid's answer includes income

`year_grid` gains `income`, the same `sources` and `total` that `income` builds, from one shared helper over the same 12 months. It also gains `latest_deposits` for the line "December so far: 1 deposit, $2,850.00 on 1 Dec".

The Year grid screen therefore keeps one request.

*Alternative:* the screen calls both endpoints. It was not chosen because it is two loads, and two places that could each fail.

### 5. Income is a choice in By category, not a view

- `ByCategoryPick` gains `{ income: true }`.
- `ByCategoryChoice` puts "Income" first in its drop-down, above the spending groups. It is an option of its own, not a group from `CategorySelect`, which is shared with the Register.
- `SignedIn` asks `getIncome` when Income is chosen and `getByCategory` otherwise.
- The view `cash-flow/income` leaves `views.tsx`, `IncomeScreen` becomes `ByCategoryIncome`, and its tests and story move with it.
- An old address `#cash-flow/income` is treated as any unknown view: the tab opens on its first view.

### 6. One layout for By category

For every choice:

- the figures across the top;
- a row with the chart (about two thirds) beside a column holding "Shares" (for a group, or Income) over "Each month";
- the transactions, or deposits, beneath.

`TableOrCharts`, the `ShowAs` type and `showAs` state are removed with their tests. A group's categories by month stay reachable in the Year grid.

The chart is a `ChartBox` with `grow="row"`, so it grows to the side column's height and no further (requirement 7.21).

### 7. The calendar's layout

- Figures across the top.
- A row with the month at about three fifths and the chosen day's list beside it. Under that row, across the full width, is the "Added up by day" chart. On the board it sat under the month alone, but a quiet day's short list then left the column beside it empty, which the screen-fill check measured at 26% of the screen.
- Day cells are a fixed height, about 88 px: enough for the day, its spending, its group bar and one more line. The "Added up by day" chart is a `ChartBox` with `grow="window"`, from about 190 px, so it takes the height left (requirement 7.21). Growing the cells instead would leave the view with no growing chart.
- Each day's thin bar is split by group, in the colours of requirement 11.18. To sort uses the To sort colour that the Year grid chart already uses.
- Choosing a day is a button in the cell. The chosen day is marked with an outline, not a fill, so its bar stays readable.
- No legend: each group heading in the day list carries its swatch.

`TrendChart` gains an optional `reference` line: a quiet dashed line with a label at its end. It is separate from `projection`, which continues a line rather than running beside it.

### 8. The screen-fill check measures By category's Income choice

`measure.ts` replaces `"Show as"` in `CHECKED_CHOICES` with a drop-down step:

- on `cash-flow/by-category` it also selects "Income" in the drop-down labelled "Group or category";
- it names that measure "Group or category Income".

The rule text (7.22, 7.23) changes to say so. `known-gaps.json` loses its eight #22, #23 and #24 entries, including the `Show as Table` one.

### 9. Docs move with the code

- `docs/screen-map.md`:
  - the Year grid, Calendar and By category rows give the new layouts, "Round 9, 2026-12-17";
  - the Income row moves to "Set aside", with the reason;
  - the round 9 options not chosen for these views are set aside;
  - the old line "Category charts as a view of its own … Table and Charts switch" changes, because the switch is gone.
- `docs/cash-flow.md`: the screen descriptions.
- `docs/calculations.md`, Calc 8: spending by day and group, a day's bills due, the even usual line, and income's usual month.
- `docs/style-guide.md`: drop the Table and Charts example from `Switch`.

## Risks / Trade-offs

- **[A month of every transaction makes a bigger answer]** → It is a few hundred rows over the local link. If a month ever passes about 2,000 rows, the day list gains its own endpoint, with no change to the spec.
- **[The even usual line runs below the spending early in a month with rent on the 1st]** → This is accepted on the board. The figure says "usual by now", and the line ends at the usual month.
- **[Removing the switch hides a group's categories as a chart]** → The Year grid opens a group to its categories, and By category shows a group's shares. The owner chose this layout.
- **[Owner habit: the Income view is gone]** → "Income" is the first option in By category's drop-down, and the Year grid shows income by source too.
- **[The fill check grows by one measure for each size]** → It is about 2 seconds a run.

## Migration Plan

Nothing is stored differently. Roll back by reverting the PR. The engine's answers only gain fields, except `TableOrCharts`, which the UI drops in the same PR.

## Open Questions

None. The layouts were chosen on the board, and the sums follow existing rules.
