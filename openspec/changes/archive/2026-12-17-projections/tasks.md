# Tasks

This change is the project's first epic (design Decision 1). Group 1 and group 2 (wave 1)
are done by Claude on the branch `projections`. Groups 3 to 7 are the pieces A to E, each a
sub-issue of #15, each built by a helper agent in its own copy of the project on its own
branch started from group 2's last commit. Group 8 (wave 3) is done by Claude. A helper
ticks only its own group's boxes.

## 1. Branch and plan

- [x] 1.1 Commit this change's planning files on the branch `projections`, started from an up-to-date `main`; verify `git log origin/main..HEAD` lists only this change's commits, `git status` is clean and `openspec validate projections --strict` passes
- [x] 1.2 Open the five sub-issues of #15 (pieces A to E), each written to the card rule from its group below and design Decisions 1 and 11, labelled and on the board; verify each shows under #15's sub-issues and on the board in Next

## 2. Wave 1: the shared files

- [x] 2.1 Add `engine/household/projections/` with `settings.py` (`assumptions(profile)` and `category_flags(profile)` answering the defaults and the written list of design Decision 2, matched by category name) and `views.py` (`monthly(profile, today)` and `long_term(profile, today)` refusing with 501, not built), and empty `calculations/usual_month.py` and `calculations/long_term.py` with their docstrings; verify `uv run ruff check` passes
- [x] 2.2 Add the requests of design Decision 6 to `engine/household/api/__init__.py` (the four new routes; the categories body taking optional `essential` and `everyday`, passed to a function piece A fills in), and their rows in `docs/local-api.md`; verify `uv run pytest tests/test_app_shell.py` passes, with `test_changing_routes_are_local_only` counting the new PUT as local
- [x] 2.3 Add every type and request function of design Decision 7 to `ui/src/api/client.ts`, extend `CategoryGroup`, and write `ui/src/fixtures/projections.ts` with sample `Monthly`, `LongTerm` and `Assumptions` answers from the round 5 B mock-ups' invented figures; extend `ui/src/api/client.test.ts` with the four new paths; verify `npm --prefix ui test -- src/api` and `npm --prefix ui run build` pass
- [x] 2.4 Add the colour tokens of design Decision 8 to `ui/src/tokens/tokens.ts` with their pairings, and name them in `docs/style-guide.md`; verify `npm --prefix ui test -- src/tokens` passes (contrast, sRGB range, colour blindness)
- [x] 2.5 Replace Outlook with Monthly and Long term (`built: false`) in `ui/src/menu.ts`; add `MonthlyScreen.tsx` and `LongTermScreen.tsx` taking their answer and showing their title, and wire both in `ui/src/SignedIn.tsx` to their requests; update `ui/src/App.test.tsx::lists every section and view, and unbuilt views say so` to requirement 7.19 as modified; verify `npm --prefix ui test` passes
- [x] 2.6 Write the skeleton of `docs/projections.md` (what it does; Code, Runs, Tests; one section per view and one for the settings) and the headings and Module lines of "Calc 18: A usual month and cash ahead" and "Calc 19: The long term" in `docs/calculations.md`; register `docs/projections.md` in `docs/feature-docs.toml`; verify `uv run pytest tests/test_feature_docs.py tests/test_calculations_doc.py` passes
- [x] 2.7 Run every check (`npm --prefix ui test`, `npm --prefix ui run build`, `uv run ruff check`, `uv run pytest`) and commit; verify all pass and the commit is the one the helpers start from

## 3. Piece A: the stored settings and the two Settings screens

- [x] 3.1 Write `engine/household/storage/migrations/007_projections.sql` (design Decision 2); extend `tests/test_layout.py` with a layout 6 profile gaining the two columns, the written list's values by name and the six assumption rows, every other value kept; add layout 7 to `docs/profiles.md`; verify `uv run pytest tests/test_layout.py tests/test_feature_docs.py` passes
- [x] 3.2 Make `projections/settings.py` read the flags and assumptions from the profile, and keep the owner's changes to a category's `essential` and `everyday` through `PUT /api/categories/{id}`; add `tests/test_categories.py::test_essential_and_everyday` (the four scenarios of 11.28); describe both settings in `docs/cash-flow.md`; verify `uv run pytest tests/test_categories.py tests/test_feature_docs.py` passes
- [x] 3.3 Keep the assumptions through `GET` and `PUT /api/settings/assumptions` (ranges, 2 decimal places, low ≤ expected ≤ high, defaults put back without touching the tax rates); add `tests/test_projections_api.py::test_assumptions` (the four scenarios of 14.19); write the settings section of `docs/projections.md`; verify `uv run pytest tests/test_projections_api.py tests/test_feature_docs.py` passes
- [x] 3.4 Add the two controls on each spending category row to `CategoriesScreen` (design Decision 8), its stories and `ui/src/screens/CategoriesScreen.test.tsx::changes a category's essential and everyday settings` (the last two scenarios of 11.9); verify `npm --prefix ui test -- src/screens/CategoriesScreen src/stories` passes
- [x] 3.5 Add the projections' assumptions to `AssumptionsScreen` (round 6 plus Inflation), its stories and `ui/src/screens/AssumptionsScreen.test.tsx::holds the projections' assumptions`, keeping the tax rates' test passing; verify `npm --prefix ui test -- src/screens/AssumptionsScreen src/stories` passes
- [x] 3.6 Run every check in the piece's copy and commit on branch `projections-a-settings`; verify all pass

## 4. Piece B: a usual month and cash ahead (Calc 18)

- [x] 4.1 Write the kinds, income, scheduled, everyday, set-aside and loan-payment match in `calculations/usual_month.py` (design Decision 3); add `tests/test_usual_month.py::test_spending_kinds` (14.1), `::test_usual_income_and_scheduled` (14.2), `::test_usual_everyday` (14.3), `::test_one_time_set_aside` (14.4) and `::test_unmatched_loan_payment` (14.5), each with its requirement's scenarios; verify `uv run pytest tests/test_usual_month.py` passes
- [x] 4.2 Add left over, to investments, cash growth and the cushion; add `::test_left_over` (14.6) and `::test_cushion` (14.7); verify they pass
- [x] 4.3 Add the months by kind, cash ahead with its named bills and the one-time costs list (design Decision 4); add `::test_months_by_kind` (14.9) and `::test_cash_ahead` (14.8, all three scenarios); verify they pass
- [x] 4.4 Make `projections/views.py::monthly` answer the `Monthly` shape of design Decision 7 from the demo profile through `projections/settings.py`; add a test in `tests/test_projections_api.py` that `GET /api/projections/monthly` on the demo answers every field with amounts as whole minor units; verify it passes
- [x] 4.5 Write Calc 18 in `docs/calculations.md` (module, formula, data sources, description with a worked example, assumptions) and the Monthly section of `docs/projections.md`; verify `uv run pytest tests/test_calculations_doc.py tests/test_feature_docs.py` passes
- [x] 4.6 Run every check in the piece's copy and commit on branch `projections-b-monthly`; verify all pass

## 5. Piece C: the long term (Calc 19)

- [x] 5.1 Write the monthly steps of `calculations/long_term.py` for investments, retirement, homes, debts and other (design Decision 5); add `tests/test_long_term.py::test_investments_grow` (14.11), `::test_homes_grow` (14.12) and `::test_loans_and_cards` (14.13); verify `uv run pytest tests/test_long_term.py` passes
- [x] 5.2 Add cash, with raises, inflation, P&I until payoff, escrow and the left-over choice; add `::test_cash_carried_forward` (the three scenarios of 14.14); verify it passes
- [x] 5.3 Add the three runs, today's dollars, the parts held level, the mortgage payoff and cash below zero; add `::test_low_and_high` (14.15), `::test_todays_dollars` (14.16) and `::test_parts_held_level` (14.17); verify they pass
- [x] 5.4 Make `projections/views.py::long_term` answer the `LongTerm` shape of design Decision 7 from the demo profile through `projections/settings.py`, taking the usual month from piece B's functions or, until B is merged, from the inputs it needs passed in; add a test in `tests/test_projections_api.py` that `GET /api/projections/long-term` on the demo answers 21 points with low ≤ expected ≤ high; verify it passes
- [x] 5.5 Write Calc 19 in `docs/calculations.md` and the Long term section of `docs/projections.md`; verify `uv run pytest tests/test_calculations_doc.py tests/test_feature_docs.py` passes
- [x] 5.6 Run every check in the piece's copy and commit on branch `projections-c-long-term`; verify all pass

## 6. Piece D: the Monthly screen

- [x] 6.1 Build the `UsualSteps` and `CushionBar` charts, and whatever `StackedColumns` needs for income as a line and months ahead, each with stories and with every series named (7.13); verify `npm --prefix ui test -- src/charts src/stories` passes
- [x] 6.2 Build `MonthlyScreen` from round 5 B (design Decision 8) against `ui/src/fixtures/projections.ts`, with stories for a full year, 3 months of history, no whole month, and an added loan payment; add `ui/src/screens/MonthlyScreen.test.tsx::shows the usual month, the cushion, cash ahead and one-time costs` (the three scenarios of 14.10, the steps switched to Table); mark Monthly built in `ui/src/menu.ts`; verify `npm --prefix ui test` passes
- [x] 6.3 Name the new charts in `docs/style-guide.md` and describe the Monthly view in `docs/projections.md`'s Monthly section (where it shows on the screen); verify `uv run pytest tests/test_feature_docs.py tests/test_visual_style.py` passes
- [x] 6.4 Run every check in the piece's copy and commit on branch `projections-d-monthly-screen`; verify all pass

## 7. Piece E: the Long term screen

- [x] 7.1 Build the `RangeLine` chart (expected line, low and high lines, hover with the three figures and today's dollars, a small form for the parts on a shared scale), with stories and every series named; verify `npm --prefix ui test -- src/charts src/stories` passes
- [x] 7.2 Build `LongTermScreen` from round 5 B (design Decision 8) against `ui/src/fixtures/projections.ts`, with stories for 20 years, 5 years, a part held level and cash below zero; add `ui/src/screens/LongTermScreen.test.tsx::shows net worth ahead with its range, each part and the table` (the three scenarios of 14.18); mark Long term built in `ui/src/menu.ts`; verify `npm --prefix ui test` passes
- [x] 7.3 Name the new chart in `docs/style-guide.md` and describe the Long term view in `docs/projections.md`'s Long term section; verify `uv run pytest tests/test_feature_docs.py tests/test_visual_style.py` passes
- [x] 7.4 Run every check in the piece's copy and commit on branch `projections-e-long-term-screen`; verify all pass

## 8. Wave 3: join, check and demonstrate

- [x] 8.1 Merge the five piece branches into `projections`, resolving any conflict in shared files, with `projections/views.py` answering from pieces B and C; verify every check passes on the joined branch
- [x] 8.2 Add `tests/test_projections_api.py::test_projections_stay_local` (14.20: both views answered, nothing written, nothing contacted outside the PC); verify it passes
- [x] 8.3 Open both views and both Settings screens on the demo profile, screenshot them, and compare with the round 5 B mock-ups; add a yearly bill to `demo.py` if a figure has nothing to show (design Decision 9); verify every figure shows and `uv run pytest tests/test_demo_profile.py` passes
- [x] 8.4 Update `docs/screen-map.md` (Projections' two views and their mock-ups, built; the Assumptions row) and `openspec validate projections --strict`; verify `uv run pytest tests/test_feature_docs.py tests/test_requirements.py` passes
- [x] 8.5 Push `projections`, open one pull request closing #15 and its five sub-issues, and wait for CI; verify Checks, Window and Secret scan are green
- [x] 8.6 Demonstration with the owner at the PC: both views on the real profile, setting a few categories and an assumption, and the in-person checks still waiting (the mouse's back and forward buttons from #16); verify the owner confirms the figures make sense
  - Done 2026-12-17. The owner found the views and the helpers' layout choices good, and #16, #26 and #27 passed. One limit: Monthly's income estimate is weak because Bank C has under a year of history; statements from the planned file-import change should fix it (noted on #17).

## Workflow follow-up

- After the owner merges the pull request, archive the change on its own branch and pull request, as earlier changes were.
- Record what the first epic taught (helper briefs, conflicts met, time taken) on #15 and in the project's way of working.
