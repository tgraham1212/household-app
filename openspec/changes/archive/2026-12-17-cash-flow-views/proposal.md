# Proposal

## Why

Three Cash flow views use only part of the window, so the screen-fill check lists them as known gaps:

- Year grid: 22% empty at 1280 × 800 and 59% at 2560 × 1440 (#22).
- Calendar: 43% and 70% (#23).
- Income: 38% and 67% (#24).

By category also leaves 20% to 32% empty on a large screen (#22).

On 2026-12-17 the owner chose new layouts for these views from the round 9 mock-ups on the design canvas (page "Round 9"). This change builds those layouts. It is the first of four changes that build round 9 (epic #51).

## What Changes

- **Year grid (option B).**
  - The table of spending by group and month stays on top.
  - Below it, two panels sit side by side:
    - "Spending by group": stacked columns by month, with a legend.
    - "Income by source": columns by month, with each source's 12-month total and share, and a line for the current month's deposits.
  - The Table and Charts switch goes, because the table and the charts show together.
- **Income moves into By category (option C).**
  - The group-or-category list in the header gains "Income". Choosing it shows:
    - income by source as columns, beside a "Shares" table of each source's 12 months;
    - an "Each month" table of income against a usual month;
    - the deposits of the last 12 months below.
  - **BREAKING** (for the owner's habits, not for data): the separate Income view leaves Cash flow's views row. Cash flow's views become Year grid, Calendar, By category, Recurring, Register.
- **By category uses the same layout for every choice.**
  - The chart sits beside an "Each month" table, which gives each month against the usual month.
  - "Shares" also sits beside the chart when the choice is a whole group.
  - The transactions are listed below.
  - The Table and Charts switch goes. A group's categories by month stay in the Year grid, where the group opens.
- **Calendar (option B, revised as "Busy 1").**
  - Figures across the top: spent so far, usual by now, the biggest day, and still to come.
  - The month, with each day showing:
    - what it spent;
    - a thin bar split by spending group;
    - money in, when some came in;
    - for days still ahead this month, how many recurring bills are due.
  - Beside the month: the chosen day's transactions, grouped by spending group with a subtotal for each. Money in and transfers (not counted) come last, then the day's total.
  - Under the month and the day list: the spending added up by day, against a dashed line for a usual month.
  - There is no colour legend under the calendar: the day list names the groups.
- The eight known gaps for #22, #23 and #24 come off `ui/e2e/known-gaps.json`, and the screen-fill check passes for these views at both sizes.
- `docs/screen-map.md` records the choices: the rows for Year grid, Calendar and By category change, the Income row moves to "Set aside", and the round 9 options not chosen are set aside too.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `cash-flow`:
  - 11.15: the Year grid shows its table and charts together, with income by source.
  - 11.16: the Calendar splits each day's spending by group.
  - 11.17: By category uses one layout for every choice, adds an "Each month" table, and drops the switch.
  - 11.19: income by source is shown in By category with Income chosen, not in a view of its own, against a usual month of income.
  - New 11.29 to 11.31: the Calendar's day list by group, its money in and bills to come, and its comparison with a usual month.
- `visual-style`:
  - 7.22 and 7.23: the screen checks cover By category with Income chosen in place of the Table and Charts switch, which is gone.

## Impact

- **Engine:**
  - `engine/household/cashflow/views.py`, where `calendar`, `income`, `year_grid` and `by_category` build what the screen is given. The calendar gains each day's split by group, its money in, its transactions, the bills due on later days, and the usual month.
  - `engine/household/calculations/cash_flow.py`: spending by day and group.
  - `engine/household/api/__init__.py`: the calendar and income endpoints keep their addresses.
  - The Cash flow tests in `tests/test_cash_flow.py`.
- **Screen:**
  - `ui/src/screens/YearGridScreen.tsx`, `ByCategoryScreen.tsx` and `CalendarScreen.tsx`, with their styles, stories and tests.
  - `IncomeScreen.tsx` becomes the Income part of By category.
  - `ui/src/SignedIn.tsx`: views, header controls and the switch.
  - `ui/src/screens/cashFlowParts.tsx`: `TableOrCharts` goes.
  - `ui/src/api/client.ts`: data shapes.
  - `ui/src/charts/TrendChart.tsx`: a usual-month line.
  - The view list in `AppHeader`.
- **Checks:** the screen-fill check (`ui/e2e/screen-fill.spec.ts`, `ui/e2e/measure.ts`) and `ui/e2e/known-gaps.json`.
- **Docs:**
  - `docs/screen-map.md`.
  - `docs/cash-flow.md`, the feature doc.
  - `docs/calculations.md`, Calc 8: spending by day and group, a day's bills due, and "usual by now" for the Calendar.
  - `docs/style-guide.md`, wherever it names the Table and Charts switch for Cash flow.
- **Unchanged:** no new outside connection, no stored data changes, and nothing that acts on an account. The app stays read-only.
