# Tasks

One branch, `screen-fill-check`, and one pull request. It closes #21, #19 and #20 and stays
under the epic #51. Claude does every task; there are no helper pieces. In each group the
tests come first and are seen failing before the code changes.

## 1. Branch and plan

- [x] 1.1 Commit this change's planning files on `screen-fill-check`, started from an up-to-date `main`. Verify:
  - `openspec validate screen-fill-check --strict` passes and `git status` is clean;
  - #21, #19 and #20 are In progress on the board, each with a status comment pointing at the plan.

## 2. The check (design Decisions 1, 2, 3, 6 and 7)

- [x] 2.1 Write `ui/e2e/fill-math.ts` (the largest empty rectangle on a grid of used squares, and a chart's share of its box's width) and its Vitest tests in `ui/e2e/fill-math.test.ts`, with small grids whose answers are worked by hand: an empty grid, a full grid, an L shape, and one used square in the middle. Verify `npm --prefix ui test -- e2e/fill-math` passes, and that the rest of `ui/e2e/` stays out of Vitest (`ui/vite.config.ts`).
- [x] 2.2 Add `@playwright/test` to `ui/` as a development package, without downloading a browser. Write:
  - `ui/playwright.config.ts`: the `msedge` channel; a project for 1280 × 800 and one for 2560 × 1440; the engine started on a fresh demo in a temporary folder with a random start key; one retry on GitHub;
  - the sign-in setup;
  - `ui/e2e/measure.ts`, which measures a page and uses `fill-math.ts`;
  - the `test:fill` script, which builds the screen and then runs the check.

  Verify `npm --prefix ui run test:fill` starts the engine on the demo, signs in, measures the Overview at both sizes, and leaves no engine or Edge running afterwards. Verify the owner's data folder is untouched: its files' times are unchanged.
- [x] 2.3 Write `ui/e2e/screen-fill.spec.ts` with the three tests named by requirements 7.20, 7.21 and 7.22:
  - "every chart fills the width of its space";
  - "the main chart grows with the window";
  - "no screen leaves a large area empty".

  They visit every view of the five tabs from `ui/src/menu.ts`, in every option of its period choice and its Table and Charts switch. Also write `ui/e2e/known-gaps.json`, which refuses an entry without an issue and fails on an entry that now passes. Verify all three fail on today's screens, and name the Overview's two charts and the screens of the proposal's figures: record the failing run.
- [x] 2.4 Add the check to the Checks job in `.github/workflows/ci.yml`, after "Build the screen". Add to `docs/style-guide.md`:
  - "Filling the window": the two window sizes, the 90% and 20% limits, the known-gaps list, and how to read and fix a failure;
  - replace the "Fixed size" rule with the chart box and the smallest heights.

  Update requirement 6.5's row in `docs/inspection-checklist.md` if it lists the checks. Verify `uv run pytest tests/test_feature_docs.py tests/test_requirements.py` passes.

## 3. Every chart fills its width (design Decision 4; #19, #20)

- [x] 3.1 Write `ui/src/charts/ChartBox.tsx` (the `data-chart-box` box, `height` and `grow`), with its Vitest tests and its style-guide entry (`ChartBox.stories.tsx`) for requirement 7.14. Test that it hands its child the fallback size where nothing is measured, and never a height below `height`. Verify `npm --prefix ui test` passes, including `ui/src/stories.test.tsx`, and that `uv run pytest tests/test_visual_style.py` passes.
- [x] 3.2 Move every chart into a chart box:
  - first the fixed-width charts: Overview (Net worth, Spending by month), Year grid, By category, Income and Calendar;
  - then the screens that call `useSize` directly.

  Verify "every chart fills the width of its space" passes at both sizes, the Vitest screen tests pass, and screenshots of the Overview at 1Y at both sizes show both charts reaching across their space.

## 4. The main chart grows (design Decision 5)

- [x] 4.1 Pass the window's height down the layout: `SignedIn`'s `main`, each screen's outer box, `Panel`'s new `grow`, and the chart box. Give each screen in design Decision 5's table its growing chart and smallest height. Verify:
  - "the main chart grows with the window" passes;
  - at 1280 × 800 every chart is its smallest height, checked against screenshots taken before the change;
  - at 2560 × 1440, Performance's Return chart is taller than 300 pixels.
- [x] 4.2 Run the whole check. Write `ui/e2e/known-gaps.json` from what still breaks rule 7.22, each entry with its issue. Open one card under #51 for the screens with no card yet (Recurring, Accounts, Holdings, Register, if they are still on the list), written to the card rule. Verify:
  - `npm --prefix ui run test:fill` passes, naming the known gaps;
  - with a deliberate break in a scratch copy (a chart set back to 560 wide), it fails and names that chart.

## 5. All checks, the owner's look, and the pull request

- [ ] 5.1 Run every check: `uv run ruff check`, `uv run pytest` (window tests included), `npm --prefix ui test`, `npm --prefix ui run build` and `npm --prefix ui run test:fill`. Verify all pass.
- [x] 5.2 In-person check (the owner): open the app on the owner's 4K window, close to maximized, and look at Overview (1Y), Performance, Monthly and Net worth. Verify the charts reach across, grow taller, and the bottom of the window isn't left empty. Then open the window at its first size and confirm the screens look as before.

  Result (2026-12-17, after merge):
  - The charts reach across, but they grow too freely. Maximized, the Overview's Net worth chart takes the window's height while the table beside it stops halfway. With the window smaller, chart and table line up, which the owner prefers.
  - The owner chose: a chart beside a table is as tall as that table, and a chart alone across the width grows only up to a cap. That is a follow-up change.
  - The cash chart's overlapping names went to #67. The follow-up also adds a check for overlapping text.
- [x] 5.3 Push `screen-fill-check` and open one pull request that closes #21, #19 and #20 and names #51. Verify Checks (with the new step), Window and Secret scan are green, and post the status on #51, #21, #19 and #20.

## Workflow follow-up

- After the owner merges the pull request, archive the change on its own branch and pull request, syncing 7.20 to 7.22 into `openspec/specs/visual-style/spec.md` and 6.5 into `openspec/specs/project-standards/spec.md`.
- Then the mock-up round for the screens on the known-gaps list (Cash flow: #22, #23, #24; the new card), with #34 and #18 in the same session.
