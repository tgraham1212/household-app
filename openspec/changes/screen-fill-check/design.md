# Design

## Context

- **How charts get their size today.** Charts draw at the width and height they are given
  (`docs/style-guide.md`, "Fixed size").
  - The newer screens measure a box with `ui/src/charts/useSize.ts` and pass its width
    in: Performance, Trades, Holdings, Net worth, Debts, Monthly, Long term.
  - The older screens pass a number:
    - Overview: 760 and 560;
    - Year grid: 1040;
    - By category: 1040;
    - Income: 1100;
    - Calendar: 420.
  - Every chart's height is a fixed number. `useSize` reports the box's height, but the box
    takes its height from the chart inside it, so the height never grows.
- **How the window is laid out.** The window opens at 1280 × 800 and can't be made smaller
  than 1100 × 700 (`window/src-tauri/src/main.rs`). The owner's screens are 3840 × 2160 at
  150% scaling: 2560 × 1440 in screen pixels.
- **How the screen is served.** The engine serves the built screen from `ui/dist`. Each
  piece of the layout grows only as tall as its content: `SignedIn.tsx`'s `main`, each
  screen's outer box, and each `Panel`.
- **Starting the engine for tests.** The engine takes:
  - `HOUSEHOLD_DATA_DIR`: the data folder;
  - `HOUSEHOLD_START_KEY`: a start key chosen by whoever starts it;
  - `--demo`: opens the demo profile without typing its password.

  The demo is built with a fixed last day, so its screens are the same on every run.
- **Measurements on 2026-12-17.** A scratch script measured every screen this way. The
  check is built on the same method, so its results match the figures in the proposal.
- **Where the tests run.** CI's Checks and Window jobs both run on GitHub's Windows
  machines, which have Edge installed.

## Goals / Non-Goals

**Goals:**

- The check runs the real app on the demo, as the owner sees it, and gives the same
  result on the PC and on GitHub.
- A failure says which view, which choice (period, Table or Charts), which window size and
  which rule. For a chart, it says which chart and its share of the width; for an empty
  area, its share of the screen.
- Charts that fill and grow work the same way everywhere, through one piece of the
  screen, so a new screen gets it right by using that piece.

**Non-Goals:**

- Redrawing the screens that have too little on them. That needs mock-ups: change 3 of the
  epic, after the mock-up round.
- Checking Settings, the screens before sign-in, or window sizes between the two checked.
  A layout that is right at 1280 × 800 and at 2560 × 1440 is assumed right in between:
  widths and heights grow smoothly.
- Checking with the owner's real data. Only the demo is used, so nothing personal is
  read or written.

## Decisions

### 1. Playwright Test, in `ui/`, driving the installed Edge

- The check is a Playwright test file, `ui/e2e/screen-fill.spec.ts`, run by
  `npm --prefix ui run test:fill`.
- Playwright's configuration (`ui/playwright.config.ts`) chooses the `msedge` channel, so
  it uses the Edge already installed, on the PC and on GitHub. No browser is downloaded.
- One Playwright project per window size: 1280 × 800 and 2560 × 1440.
- `ui/vite.config.ts` leaves `ui/e2e/` out of the Vitest screen tests, so
  `npm --prefix ui test` stays as it is.

Alternatives considered:

- *Python's Playwright in `tests/`, next to the window tests.* The project's other browser
  work is there, but the page measurements are TypeScript run inside the page. Playwright
  Test's own runner gives per-size projects, retries and a readable report.
- *Vitest's browser mode on the style guide's entries.* Those draw each screen with sample
  data and without the header and window around it. The check would not see what the
  owner sees.

### 2. The check starts its own engine on a fresh demo

- Playwright's `webServer` setting runs `uv run household --demo --no-browser --port 8791`
  from the project folder. Its settings:
  - `HOUSEHOLD_DATA_DIR` is a new folder under the system's temporary folder, deleted
    before each run;
  - `HOUSEHOLD_START_KEY` is a random key the configuration makes.
- A setup step opens `/enter?key=…` once and saves the signed-in state. Every test reuses
  it, as the start key works only once.
- Before a run, the screen is built with `npm --prefix ui run build`. The `test:fill`
  script does this, so a check never measures an old build.

*Alternative: run against the Vite development server.* It would need the engine anyway,
for its answers, and it doesn't measure what the owner runs.

### 3. What is measured, and how

The measuring code is one module, `ui/e2e/measure.ts`. It runs inside the page, the same
way as the scratch script of 2026-12-17.

- **Charts:**
  - A chart is any outermost `svg` at least 120 × 60 pixels, so small marks such as the
    figure row's sparkline don't count.
  - Each chart must sit in a chart box (Decision 4), which marks its space.
  - Rule 7.20: the chart is at least 90% of its box's width.
  - A chart outside a chart box fails, with a message pointing to the chart box.
- **Empty area:**
  - The area under the header, down to the foot of the window or of the page, whichever
    is lower, is laid out as a grid of 8-pixel squares.
  - A square counts as used when any of these covers it: a line of text, a chart, an
    image, a field, a button or a rule.
  - Rule 7.22: the largest rectangle of unused squares is at most 20% of the area.
- **Which pages:**
  - Every view of the five tabs, read from `ui/src/menu.ts`, so a new view is checked
    without anyone adding it.
  - In each view, every option of the views row's period choice (role `group`) and its
    Table and Charts switch.
  - The text, charts and buttons stay as drawn: nothing is hovered or opened.
- **The pure arithmetic** (the largest empty rectangle and the share of width) is
  `ui/e2e/fill-math.ts`. It is tested by Vitest with small grids (`fill-math.test.ts`),
  so the rules are proved without a browser.

### 4. One chart box: width from its space, height that may grow

A new component, `ui/src/charts/ChartBox.tsx`, replaces the screens' direct use of
`useSize`.

- It draws a `div` marked `data-chart-box` and measures it.
- It hands its child the width and height to draw at.
- It takes:
  - `height`: the chart's smallest height, today's figure;
  - `grow`: true for a screen's main chart;
  - `fallbackWidth`: the width to draw at where nothing is measured.
- Without `grow`, the box is `height` tall and only the width follows the space.
- With `grow`:
  - The box takes the height its column gives it, and never less than `height`.
  - The chart inside is placed over the box, so the box's height comes from the layout,
    not from the chart. Otherwise the box and the chart would each wait for the other.
- In tests, where nothing is measured, the box gives the fallback size, as `useSize` does
  today.

*Alternative: work out the height in script, from the window's height less everything
else on the screen.* That needs every screen to know what is above and below its chart,
and breaks as soon as one row changes. Letting the page's layout share out the height does
it in one place.

### 5. The height is shared out by the page's layout

- Each piece between the window and the main chart passes the window's height down:
  - `SignedIn`'s `main` fills the window under the header;
  - each screen's outer box is a column that fills `main`;
  - the main chart's `Panel`;
  - its chart box.
- Each piece takes its share with flex. A screen whose content is already taller than the
  window gets no extra height, so its main chart stays at its smallest height. That is
  rule 7.21's "never shorter".
- As built: one rule in `ui/src/App.module.css` finds every box under `main` that holds a
  growing chart box (CSS `:has()`) and lets it grow in a column or stretch in a row or
  grid; `Panel.module.css` makes a panel holding one a column. So no screen or panel
  needed a new setting. The window program's Edge engine supports `:has()`.
- As built: a chart in a grid row stretches with its row. On a page taller than the window
  it may so grow to the height of the panel beside it, which doesn't lengthen the page:
  Trades (designed so) and the Overview's Spending by month at 3M to 1Y (230 to 257 pixels
  at 1280 × 800, beside the Transactions table). The check allows a growing chart level
  with content beside it.

The main chart on each screen:

| Screen | Grows | Smallest height |
|---|---|---|
| Overview | Net worth, and Spending by month in its row: the two rows share the extra height equally | 260 and 230 |
| Year grid, Charts | Spending by group | 340 |
| By category, Charts | the group's or category's chart | 320 for a group, 300 for a category |
| Income, Charts | Income by source and month | 260 |
| Calendar | none: the calendar is redrawn in the mock-up change (#23); its chart only fills its width | 240 |
| Holdings | none: its chart is drawn inside the opened row of the table, so it only fills its width | 230 |
| Performance | Return | 300 |
| Trades | Each trade | 451, its present height |
| Net worth | Net worth (What moved it keeps 200) | 260 |
| Debts | the loan's chart | 220 |
| Monthly | Each month | 280 |
| Long term | Net worth (each part's small chart keeps 150) | 300 |

These smallest heights go into the style guide's chart rules, replacing "Fixed size".

### 6. Known gaps: a list that only shrinks

- `ui/e2e/known-gaps.json` lists:
  - each view, choice and window size allowed to break rule 7.22;
  - the rule's measure when the entry was added;
  - the issue that will fix it.
- The check passes a listed page and names it in its report, so the gaps stay visible.
- It fails when a listed page now passes, with "take it off the list".
- An entry without an issue number is refused.
- Rule 7.20 has no list: every chart fills its width once group 3 is done.

What goes on the list:
- The list is written from the check's first full run after groups 3 and 4, so it holds
  only what the mock-ups must fix.
- Those, from the measurements: Calendar (#23); Income and Year grid in Table (#22, #24);
  Recurring, Accounts, Holdings and Register.
- Recurring, Accounts, Holdings and Register have no card yet. One card is added under the
  epic (#51) for them, and the list names it.

### 7. CI

The Checks job runs the check (`npx playwright test` in `ui/`) after "Build the screen",
which has already built it, and before the engine tests. The job already has uv, the engine's packages and the built screen, and
its Windows machine has Edge.

## Risks / Trade-offs

- **[Unsteady runs]** A page measured before it finishes drawing could fail by chance.
  → Each page waits for the engine's answers to finish, for the fonts, and for two quiet
  animation frames before measuring. Playwright retries a failed test once on GitHub, and
  reports a pass after a retry as "flaky", so it is seen and not hidden.
- **[The demo isn't the owner's data]** A screen that passes on the demo can still look
  empty with fewer of the owner's rows. → The 20% limit has a margin: healthy screens
  measure 4–15%. The mock-up round looks at the owner's own screens as well.
- **[Time on GitHub]** About 15 views, each with up to 5 choices, at 2 sizes, is roughly
  80 pages: 2 to 3 minutes. → Acceptable next to the 7-minute window job. Both sizes run
  in parallel.
- **[Growing charts change how the screens look on the owner's window]** Taller charts
  are what option A chose. At 1280 × 800 every chart stays at its present height, so the
  window at its first size is unchanged.
- **[The grid can miss thin content]** A 1-pixel rule or a faint line could fall between
  squares. → Rules and charts count as used by their whole box, not by their ink.

## Migration Plan

- Nothing is stored. The check and the layout come in one pull request.
- To go back, revert it. The known-gaps list goes with it.

## Open Questions

- The exact first contents of `known-gaps.json`. They are decided by the check's first
  full run after groups 3 and 4, as Decision 6 says, and don't change the approach.
