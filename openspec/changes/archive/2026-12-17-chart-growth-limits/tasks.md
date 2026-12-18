# Tasks

One branch, `chart-growth-limits`, and one pull request, under the epic #51, for card #69. Claude does every task; there are no helper pieces. In each group the tests come first and are seen failing before the code changes.

## 1. Branch and plan

- [x] 1.1 Commit this change's planning files on `chart-growth-limits` (started from the archive of screen-fill-check, #68; rebased on `main` once #68 merges). Open a card for it under #51, written to the card rule, and set it In progress with a status comment pointing at the plan. Verify:
  - `openspec validate chart-growth-limits --strict` passes;
  - the card is on the board, In progress.

## 2. The check (design Decisions 4 to 7)

- [x] 2.1 Add `overlaps(boxes)` to `ui/e2e/fill-math.ts`, with Vitest tests in `fill-math.test.ts`: two boxes touching side by side, one line under another, two crossing, one inside another, and the 3-pixel and 20% edges. Verify `npm --prefix ui test -- e2e/fill-math` passes.
- [x] 2.2 Change `ui/e2e/measure.ts`:
  - read text drawn in charts, and only text that is shown;
  - read each chart box's kind and largest height.

  Change `ui/e2e/screen-fill.spec.ts`:
  - the 7.21 test for row and window charts;
  - the 7.22 band rule;
  - a new test, "no text overlaps other text";
  - `rule` in `known-gaps.json`, with the 14 entries marked `"empty"`.

  Verify on today's screens that the 7.21 test fails and names the Overview's Net worth at 2560 × 1440 (not level with its table) and Performance's Return (over its largest height). Record the failing run.

  Failing run (2026-12-17): on today's screens the 7.21 test fails at both sizes on every view with charts, "no chart grows, with its row or with the window", because the boxes don't yet say how they grow. The named failures (Overview's Net worth, Performance's Return) are seen in 3.2, after the screens choose a kind and before the layout changes. The overlap test first flagged Performance's line-end labels, a false finding: React writes a label as several pieces of text in one element, and each piece took the element's box. Each piece is now measured on its own, and the demo shows no overlap.
- [x] 2.3 Update "Filling the window" in `docs/style-guide.md`:
  - the two ways to grow;
  - the cap;
  - each chart's largest height beside its smallest;
  - the band rule;
  - the overlap rule;
  - how to read each new failure.

  Verify `uv run pytest tests/test_feature_docs.py tests/test_requirements.py` passes.

## 3. Two ways to grow (design Decisions 1 to 3)

- [x] 3.1 Change `ui/src/charts/ChartBox.tsx`: `grow` becomes `"row"` or `"window"`; add the shared store for the window's spare height, and `GROWTH_LIMIT`. Write Vitest tests in `ChartBox.test.tsx`:
  - a window chart is given an equal share of the spare height, never past its largest height and never below its smallest;
  - two window charts share it;
  - a page taller than the window keeps them at their smallest;
  - a row chart takes its box's height less what it draws besides.

  Update the story (`ChartBox.stories.tsx`) with one entry for each way. Verify `npm --prefix ui test` passes, including `ui/src/stories.test.tsx`.
- [x] 3.2 Change the layout: remove the page's `min-height` and the `flex-grow` chain from `ui/src/App.module.css`; keep stretching and the panel column for row charts only. Give each chart in design Decision 1's table its kind. Verify:
  - the check's 7.20 and 7.21 tests pass at both sizes;
  - screenshots at 2560 × 1440 show the Overview's Net worth level with the table beside it and Performance's Return at 450 pixels;
  - at 1280 × 800 every chart is the height it had before this change.

  Run (2026-12-17): with each chart given its kind but the old layout kept, the 7.21 test failed at 2560 × 1440 on the Overview (Net worth 523 to 786 pixels and Spending by month 520, "taller than its row"), on Trades (497) and on Long term (481). The Year grid's chart could not grow at all ("the screen ends 847 pixels above the window's foot"), because the page's `min-height` made it as tall as the window. The 7.22 test also named Debts at 1280 × 800 (23% empty). After the layout change all 9 tests pass at both sizes. Screenshots at 2560 × 1440: the Overview's Net worth ends level with Spending by group beside it; Performance's Return is 450 pixels, then its table. Monthly is at 420, Net worth at 390, Debts at 330. At 1280 × 800 each page is as tall as before (Overview 914, Performance 993, Trades 1409, Net worth 1227, Monthly 1273), so every chart is the height it had.

## 4. Known gaps and overlaps (design Decisions 5 to 7)

- [x] 4.1 Run the whole check. Update `ui/e2e/known-gaps.json`:
  - take off the entries the band rule now passes;
  - add any overlap the demo shows, each with its issue (the cash chart's names under #67).

  Post on #67 whether the demo shows its overlap. Verify:
  - `npm --prefix ui run test:fill` passes, naming the known gaps;
  - with a deliberate overlap in a scratch copy (a chart label moved onto its neighbour), the check fails and names both texts.

  Run (2026-12-17): the whole check passes at both sizes. All 14 known gaps are still more than 20% empty with the band rule (they are empty areas beside the content, not the band below it), so none came off; the demo shows no overlapping text, so none were added. Posted on #67: the demo's cash chart has no overlap; the likely cause is in `placeNames`. With Performance's label spreading turned off for one run (`spread` in `ReturnChart.tsx`, restored afterwards), the 7.23 test failed at both sizes, naming each pair, such as "Retirement Account" and "Brokerage Account", and "+13.1%" and "+13.3%".

## 5. All checks, the owner's look, and the pull request

- [x] 5.1 Run every check: `uv run ruff check`, `uv run pytest`, `npm --prefix ui test`, `npm --prefix ui run build` and `npm --prefix ui run test:fill`. Verify all pass.

  Run (2026-12-17): ruff clean; pytest 469 passed, 14 skipped (the window tests, with the owner's app open); Vitest 720 passed; the build passes; the screen-fill check 9 passed. Neither run touched the owner's data folder.
- [x] 5.2 In-person check (the owner): open the app maximized on the owner's 4K window and look at Overview (MTD and 1Y), Performance, Monthly, Net worth and Trades. Verify:
  - charts beside a table line up with it;
  - charts alone across the width are taller than before #66 but not oversized;
  - the window at a smaller size looks as in the owner's second screenshot.

  Result (2026-12-17): the owner checked on the 4K window and reported all checks good.
- [x] 5.3 Push `chart-growth-limits` and open one pull request that closes #69 and names #51 and #67. Verify Checks, Window and Secret scan are green, and post the status on the card and #51.

  Result (2026-12-17): pull request #70, CI green (Checks, Window, Secret scan); status posted on #69 and #51. The owner merged #68 and #70.

## Workflow follow-up

- After the owner merges the pull request, archive the change on its own branch and pull request, syncing 7.21 to 7.23 into `openspec/specs/visual-style/spec.md`.
- Then the mock-up round for the known gaps (#22, #23, #24, #65) and #67, with #34 and #18 in the same session.
