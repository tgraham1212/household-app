# Design

## Context

See proposal.md, Why. What #66 built:

- `ui/src/charts/ChartBox.tsx` measures its space and hands the chart its width. With `grow`, the chart is placed over the box, and the box's height comes from the layout.
- `ui/src/App.module.css` makes the page at least the window's height. One `:has()` rule gives every box under `main` that holds a growing chart `flex-grow: 1` and `align-self: stretch`. `Panel.module.css` makes a panel holding one a column.
- So every growing chart, beside a table or alone, takes all of the window's spare height. Nothing caps it.
- The screen-fill check (`ui/e2e/`) measures each view at 1280 × 800 and 2560 × 1440:
  - Its 7.21 test wants the content to reach within 20% of the window's foot.
  - It allows a chart on a long page to grow only to be level with what is beside it.
  - `measure.ts` reads text lines but skips text inside charts (`svg`).

## Goals / Non-Goals

**Goals:**
- Two ways for a chart to grow, chosen per chart: with its row, or with the window up to a cap.
- A check for overlapping text, chart labels included.
- At 1280 × 800 the screens look as they do now.

**Non-Goals:**
- Fixing the cash chart's labels (#67) or redrawing the known-gap screens (#22, #23, #24, #65).
- Changing a smallest height.

## Decisions

### 1. Two ways to grow, chosen by the screen

`ChartBox`'s `grow` becomes `"row"` or `"window"`; leaving it out means no growth.

| Screen | Chart | Grows | Smallest | Largest |
|---|---|---|---|---|
| Overview | Net worth | row | 260 | the row |
| Overview | Spending by month | row | 230 | the row |
| Year grid, Charts | Spending by group | window | 340 | 510 |
| By category, Charts | a group's chart | window | 320 | 480 |
| By category, Charts | a category's chart | window | 300 | 450 |
| Income, Charts | Income by source and month | window | 260 | 390 |
| Performance | Return | window | 300 | 450 |
| Trades | Each trade | row | 451 | the row |
| Net worth | Net worth | window | 260 | 390 |
| Debts | each loan's chart | window | 220 | 330 |
| Monthly | Each month | window | 280 | 420 |
| Long term | Net worth | row (beside Assumptions) | 300 | the row |

- The cap is one constant, `GROWTH_LIMIT = 1.5`, in `ChartBox.tsx`, so it can be tuned in one place.
- The box writes its kind and its largest height onto the page (`data-chart-grow`, `data-chart-largest`) for the check.

*Alternative: decide automatically whether a chart shares its row.* The layout can tell, but only after drawing, and a chart that changes kind as the window narrows (two columns become one under 1100 pixels) would jump. The screen knows its own layout; saying it once is simpler and testable.

### 2. Row: the layout stretches the chart to its row

- A grid or a row stretches its items to the row's height, so no window height is involved.
- A panel holding a row chart is a column (`Panel.module.css`, as now). It is stretched in its row (`align-self: stretch`, as now, but only for row charts).
- The box fills the rest of the panel (`flex: 1`). The chart is drawn at the box's height less what it draws besides its drawing (as now).
- The box's smallest height still holds. When the chart's smallest height is taller than the panel beside it, the chart sets the row's height.
- Removed: `flex-grow` on every box up the page and the page's `min-height`. A screen no longer stretches to the window.

### 3. Window: one shared measure of the window's spare height

- Each window chart registers with a small shared store in `ChartBox.tsx`.
- On a window resize, or when the page's height changes (a `ResizeObserver` on the page), the store works out:
  - the page's height without growth: the page's height less every window chart's growth;
  - the spare height: the window's height less that;
  - each window chart's growth: an equal share of the spare height, between 0 and its largest height less its smallest.
- The box is given that height. The chart is drawn at it, less what it draws besides its drawing.
- Working from the page's height *without* growth gives the same answer however often it runs, so boxes don't chase each other. Several window charts on one screen (two loans) share the spare height.
- On a page already taller than the window, the spare height is below 0, so every window chart stays at its smallest height: rule 7.21's "never below".

*Alternative: keep the flex layout and give the box a `max-height`.* The box would stop at its cap, but the panels above it would still take the window's height, leaving gaps inside them. CSS has no way to say "grow only as far as the chart can use", so the arithmetic is done in script, in one place.

### 4. The check's 7.21 test

For each growing chart, read from its box:
- **Every chart:** never below its smallest height (as now).
- **Row:**
  - the chart is at its smallest height, or its space's foot is within 16 pixels of the foot of content beside it;
  - it is never taller than both its smallest height and its row;
  - it is not required to reach the window's foot.
- **Window:**
  - never taller than its largest height, plus 1 pixel;
  - on a page taller than the window, at its smallest height;
  - otherwise at its largest height, or the content reaches within 20% of the window's foot.
- A view whose charts include none that grows fails, except Calendar (#23) and Holdings, whose chart sits inside a table row.

### 5. The check's 7.22 test: the band below the content

- When every growing chart on a page is a row chart or at its largest height, the area judged ends at the foot of the page's lowest content, not the window's.
- Otherwise it runs to the window's foot (or the page's, when longer), as now. A view with no growing chart is judged to the window's foot, so a short list on a big window is still found (Accounts, Recurring).

### 6. Overlapping text (7.23)

- `measure.ts` also collects text drawn in charts (`svg text`, each line of `tspan`).
- Only text that is shown counts. It is left out when:
  - an ancestor has `display: none`, `visibility: hidden` or `opacity: 0`;
  - it is clipped to 1 pixel (text for screen readers only);
  - it is in a box that follows the pointer.
- Two boxes overlap when they share at least 3 pixels across and 3 down, and the shared part is at least 20% of the smaller box's height. So:
  - words side by side on a line, and lines one under another, only touch;
  - a label run into another does not.
- The arithmetic, `overlaps(boxes)`, is in `fill-math.ts` and tested by Vitest with hand-worked boxes: touching, crossing, one inside another, and the 3-pixel edge.
- A failure names the view, the choice, the size, and the first 30 characters of each text. The demo data is invented, so nothing private is printed.

### 7. Known gaps name their rule

- Each entry of `known-gaps.json` gains `rule`: `"empty"` (7.22) or `"overlap"` (7.23). An overlap entry also names the texts.
- The existing 14 entries become `"empty"`. Entries that the band rule (Decision 5) makes pass are taken off, as the check demands.

## Risks / Trade-offs

- **[A big window can show empty space below the content again]** That is what the owner chose: line-up and caps over filling every pixel. The band is no longer blamed (Decision 5), and the check still finds screens with too little across the screen.
- **[The shared store could misjudge the page's height]** For example, a font arriving late, or a table drawing after its answer. → It recomputes whenever the page's height changes. The check measures only once the page has stopped changing.
- **[Overlap rule too strict on tight lines or accents]** → The 3-pixel and 20% margins. The Vitest cases and a first run on all views confirm no false finding before the list is written.
- **[The demo may not show #67's overlap]** Then the rule passes today, and #67 adds a demo bill pattern that reproduces it, as its card says.

## Migration Plan

- Nothing is stored. Revert the pull request to go back to #66's growth.

## Open Questions

- Whether 1.5 is the right cap is for the owner's in-person look. Changing it is one constant and the style guide's table.
