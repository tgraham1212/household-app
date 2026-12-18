# Proposal

## Why

PR #66 made each screen's main chart grow with the window. On the owner's maximized 4K window that went too far:
- The Overview's Net worth chart took the whole height while the table beside it stopped halfway.
- The full-width charts grew far beyond what they need.

With the window a little smaller, chart and table lined up, and the owner prefers that (owner's in-person look, 2026-12-17). The owner chose to have charts beside a table line up with it, and to cap the growth of charts alone across the width.

The same look found bill names overlapping on the cash chart (#67). The owner asked for a check that catches overlapping text.

## What Changes

- **A chart beside another panel lines up with its row.**
  - When a screen's main chart shares its row with another panel, it is as tall as that row: no taller, and never shorter than its smallest height.
  - It no longer takes the window's height.
  - This applies to the Overview's Net worth and Spending by month, Trades' Each trade, and Long term's Net worth.
- **A chart alone across the width grows up to a cap.**
  - It takes the height left in the window, up to 1.5 times its smallest height.
  - Any height left after that is left below the screen's content.
  - This applies to Year grid, By category and Income in Charts, Performance's Return, Net worth's Net worth, Debts' loan charts, and Monthly's Each month.
- **The empty-area rule (7.22) stops counting the band below a screen's content** when each of the screen's growing charts is lined up or at its cap. That band is the window being taller than the screen needs.
- **A new rule, 7.23: no text overlaps other text.**
  - The screen-fill check reads every piece of visible text, chart labels included, and fails when two overlap.
  - As with empty areas, a known overlap may be listed with the issue that fixes it.
- **The screen-fill check changes to match.**
  - 7.21's test checks the line-up and the cap.
  - 7.22's test leaves out the band below the content.
  - A fourth test checks 7.23.
  - The known-gaps list gains a rule name for each entry.
- **The style guide's "Filling the window"** gains:
  - the cap and the line-up rule;
  - each chart's largest height beside its smallest;
  - the overlap rule;
  - how to read the new failures.

## Capabilities

### New Capabilities
- None.

### Modified Capabilities
- `visual-style`:
  - 7.21 changes from "take the height left in the window" to "line up with the row, or grow up to a cap".
  - 7.22 leaves out the band below the content of a screen whose charts are lined up or at their cap.
  - 7.23 is added: no text overlaps other text.

## Impact

- **Screen (`ui/`):**
  - `ui/src/charts/ChartBox.tsx` gains two ways of growing: with its row, or with the window up to a cap.
  - The page's layout rules (`ui/src/App.module.css`, `ui/src/components/Panel.module.css`) stop sharing the window's height through every box.
  - The screens that use a growing chart choose which way it grows.
- **The check (`ui/e2e/`):**
  - `measure.ts` also reads text drawn in charts.
  - `fill-math.ts` gains the overlap arithmetic, tested by Vitest.
  - `screen-fill.spec.ts` changes its 7.21 and 7.22 tests and adds a 7.23 test.
  - `known-gaps.json` entries name their rule.
- **Docs:** `docs/style-guide.md` ("Filling the window"), and the ChartBox story in the living style guide.
- **Issues:**
  - One new card under the epic #51 for this change.
  - #67 (the cash chart's names) stays its own card. If the demo shows its overlap, it becomes a known gap of 7.23.
- **Not changed:** the engine, stored data, the window program and the smallest heights.
