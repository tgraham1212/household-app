# Tasks

## 1. Branch and plan

- [x] 1.1 Commit this change's planning files to the branch `frame-cash-flow` (made from an up-to-date `main`); verify `git branch --show-current` prints `frame-cash-flow`, `git status` is clean and `openspec validate frame-cash-flow --strict` passes

## 2. The owner's records

- [x] 2.1 Write `engine/household/storage/migrations/003_cash_flow.sql` (design Decision 1: the five tables, `transactions.owner_category_id`, the 16 starting groups and 77 categories of requirement 11.3, and the starting label matches and explicit "To sort" labels of Decision 2); add `tests/test_categories.py::test_starting_categories` (both scenarios of requirement 11.3, a layout 2 profile keeping every transaction value) and extend `tests/test_layout.py` for layout 3; verify they pass
- [x] 2.2 Write `engine/household/cashflow/records.py` (add, rename and reorder groups, change what a group counts as, add and rename categories, set and clear a transaction's change, set and remove vendor rules, set and clear label matches, set and forget recurring decisions; names unique with case ignored); add `tests/test_categories.py::test_choices_stay_in_the_profile` (requirement 11.8, the stand-in counting 0 requests, choices read back after lock and open) and a test for the duplicate-name refusal of groups and of categories; verify they pass
- [x] 2.3 Carry `owner_category_id` from a pending row to its posted row in `engine/household/connections/refresh.py`; add `tests/test_refresh.py::test_owner_category_is_kept` (both scenarios of requirement 11.7) and describe the carry-over in `docs/connected-accounts.md`; verify the test and `tests/test_feature_docs.py` pass
- [x] 2.4 Add layout 3 to "How the database layout changes over time" in `docs/profiles.md`; verify the table there names `003_cash_flow.sql` and the five tables, and `uv run pytest tests/test_feature_docs.py` passes

## 3. Vendors and categories

- [x] 3.1 Write `engine/household/calculations/vendors.py` (design Decision 4) with `tests/test_categories.py::test_vendor_names` (both scenarios of requirement 11.5, plus the processor tags) and "Calc 4: Vendor names" in `docs/calculations.md`; verify `uv run pytest tests/test_categories.py tests/test_calculations_doc.py` passes
- [x] 3.2 Write `engine/household/calculations/categories.py` (the first category that applies, detailed label before primary label, its group and what that counts as) with `tests/test_categories.py::test_first_category_that_applies` (the four scenarios of requirement 11.1), `::test_counts_as` (both scenarios of 11.2) and `::test_starting_label_matches` (both scenarios of 11.4, every row of the Decision 2 table, and the three explicit "To sort" labels), and "Calc 5: The category of a transaction"; verify they pass
- [x] 3.3 Add `tests/test_categories.py::test_vendor_rule_applies_every_time` (the three scenarios of requirement 11.6, including the reach counted before saving); verify it passes

## 4. Recurring

- [x] 4.1 Write `engine/household/calculations/recurring.py` (design Decision 5) with `tests/test_recurring.py::test_steady_vendor_is_recurring` (the four scenarios of requirement 11.10, one case for each rhythm, and every-two-weeks tried before twice-a-month) and `::test_varying_bill_is_recurring` (11.11), and "Calc 6: Recurring items"; verify they pass
- [x] 4.2 Add the owner's decisions and the to-sort list with `tests/test_recurring.py::test_unsure_vendors_wait_for_the_owner` (the three scenarios of requirement 11.12) and the next date and ended items with `::test_next_date_and_ended_items` (both scenarios of 11.13, and a month-end date such as 31 January going to 28 February); verify they pass

## 5. Periods and sums

- [x] 5.1 Write `engine/household/calculations/periods.py` with `tests/test_overview.py::test_period_dates` (requirement 11.23, every period on 13 December 2026 and on 31 January 2027), `tests/test_cash_flow.py::test_usual_month` (the three scenarios of 11.14) and `tests/test_overview.py::test_usual_for_a_period` (11.24), and "Calc 7: Periods and the usual"; verify they pass
- [x] 5.2 Write `engine/household/calculations/cash_flow.py` (spending and income by category, month, day and source; so far, still to come and left at month end; transfers left out) with tests in `tests/test_cash_flow.py` and `tests/test_overview.py::test_still_to_come` (both scenarios of requirement 11.25), and "Calc 8: Cash flow sums", stating that every total is an exact sum of minor units; verify they pass
- [x] 5.3 Write `engine/household/calculations/net_worth.py` with `tests/test_overview.py::test_net_worth` (both scenarios of requirement 11.26) and "Calc 9: Net worth"; verify they pass

## 6. The demo profile

- [x] 6.1 Move the demo's last day to 2026-12-13 with no data after it, charge each subscription on a fixed day of the month, give the demo's shops detailed bank labels (hardware, books, pharmacy, sporting goods, and the gym for Fit Club) and keep one shop on a superstore label so that the demo has "To sort" transactions, and have the engine use the demo's last day as today for the demo profile (design Decision 6); update `tests/test_demo_profile.py` and add a test that the demo shows at least 1 recurring item of each of the rhythms every month and twice a month, 1 vendor to sort, and 1 "To sort" transaction; verify `uv run pytest tests/test_demo_profile.py` passes
- [x] 6.2 Update "The demo profile" in `docs/profiles.md`; verify the dates and counts it states match a built demo profile

## 7. The engine's requests

- [x] 7.1 Write `engine/household/cashflow/views.py` and add the read requests of design Decision 7 to `engine/household/api/__init__.py` (open profile required, refusals in the existing form), extending the transactions answer with category, where it came from, vendor, bank label, repeats, the `show` filter and the to-sort count; add API tests in `tests/test_cash_flow_api.py` against the demo profile; verify they pass and `tests/test_connected_api.py` still passes
- [x] 7.2 Add the six local-record requests of design Decision 7, add `/api/recurring` to `LOCAL_RECORD_PATHS` in `tests/test_app_shell.py`, and list every new request in `docs/local-api.md`; add API tests for each change and its refusals; verify they pass along with `tests/test_app_shell.py::test_changing_routes_are_local_only` and `tests/test_feature_docs.py`
- [x] 7.3 Write `docs/cash-flow.md` (what it does; Code, Runs, Tests; where the data comes from and is stored; the category order; the recurring rules; Calc 4 to 9; where each figure shows) and register it in `docs/feature-docs.toml` with the calculation modules, `cashflow/` and `003_cash_flow.sql`; verify `uv run pytest tests/test_feature_docs.py tests/test_calculations_doc.py` passes

## 8. The frame: header, every tab and view

- [x] 8.1 Restyle `AppHeader` to the round 3 menu bar (design Decision 8) and draw the views row only for 2 or more views or when controls are given; update `ui/src/components/AppHeader.test.tsx::marks the current section and the current view` to the three scenarios of requirement 7.11, the story, and the AppHeader row of `docs/style-guide.md`; verify `npm --prefix ui test` passes and a headless-Edge picture of the story matches the frame mock-up's header
- [x] 8.2 Build `NotBuilt`, `PeriodChoice`, `Switch`, `FigureRow` and `CategorySelect` (groups as headings with their categories beneath, and an option to choose a whole group) with stories, tests and style-guide rows; verify `npm --prefix ui test` and `npm --prefix ui run build-storybook` pass
- [x] 8.3 Replace the section list in `ui/src/SignedIn.tsx` with the one table of design Decision 8 (Overview; Cash flow with Year grid, Calendar, By category, Income, Recurring, Register; Investments with Holdings, Performance, Activity; Assets with Accounts, Net worth, Debts; Projections with Outlook; Settings with Connections, Categories, Account kinds, Status), open on Overview, add the `useEngine` hook, and pass a refresh counter down; add `ui/src/App.test.tsx::lists every section and view, and unbuilt views say so` (both scenarios of requirement 7.19) and keep the locked-engine test; update `ui/src/fixtures/sample.ts` and `docs/screen-map.md` (the header, every tab and view with its state, Overview without a views row, the round 2 and 3 choices and the frame mock-up link); verify `npm --prefix ui test` and `uv run pytest tests/test_feature_docs.py` pass

## 9. The views

- [ ] 9.1 Add client functions for every request of design Decision 7 to `ui/src/api/client.ts` and invented sample answers to `ui/src/fixtures/sample.ts`, with tests in `ui/src/api/client.test.ts`; verify `npm --prefix ui test` passes and `tests/test_app_shell.py::test_ui_has_single_data_client` passes
- [ ] 9.2 Write `ui/src/screens/cashFlowColours.ts` with `ui/src/screens/cashFlowColours.test.ts::colours follow the owner's order and fold the rest into Other` (both scenarios of requirement 11.18: 14 groups, and the 9 categories of one group); verify it passes
- [ ] 9.3 Build `OverviewScreen` (MTD and longer periods, design Decision 9) with its story, style-guide row and `ui/src/screens/OverviewScreen.test.tsx::shows the period at a glance` (both scenarios of requirement 11.27, and MTD chosen on opening for 11.23); verify the test passes
- [ ] 9.4 Build `YearGridScreen` (a row for each group, opening to its categories), `CalendarScreen` and `ByCategoryScreen` (a group or a single category) with stories, style-guide rows and the tests named by requirements 11.15, 11.16 and 11.17, covering every scenario of each; verify they pass
- [ ] 9.5 Build `IncomeScreen` with its story, row and `ui/src/screens/IncomeScreen.test.tsx::shows each source by month` (requirement 11.19); verify it passes
- [ ] 9.6 Build `RecurringScreen` with its story, row and `ui/src/screens/RecurringScreen.test.tsx::groups items by how often they come` (the three scenarios of requirement 11.20, the Recurring and One-time buttons calling the engine); verify it passes
- [ ] 9.7 Extend `TransactionsScreen` with the filters, the Repeats column and `TransactionPanel`, with stories, rows and `ui/src/screens/TransactionsScreen.test.tsx::filters by to sort, recurring and one-time` (requirement 11.21) and `::changes a category beside the list` (the three scenarios of 11.22); keep the 10.14 test passing; verify the suite passes
- [ ] 9.8 Build `CategoriesScreen` in Settings with its story, row and `ui/src/screens/CategoriesScreen.test.tsx::lists groups, categories, vendor rules and bank labels` (the four scenarios of requirement 11.9, including moving a group); verify it passes
- [ ] 9.9 Compare headless-Edge pictures of each new screen on the demo profile with the frame mock-ups (rounds 2 and 3) and the look mock-ups for Year grid, Calendar and By category; run the keyboard check on each new view; add "Where it shows on the screen" to `docs/cash-flow.md`; verify the "Keyboard focus ring" row of `docs/inspection-checklist.md` is dated and names the new views, and `uv run pytest tests/test_visual_style.py tests/test_feature_docs.py` passes

## 10. Integration

- [ ] 10.1 Extend `tests/test_window_e2e.py` so a real start and sign-in to the demo profile shows the Overview with MTD chosen, and assert the start made no outside connection; verify `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1` passes with none skipped
- [ ] 10.2 Run `uv run ruff check`, `npm --prefix ui test`, `npm --prefix ui run build`, `npm --prefix ui run build-storybook`, `cargo fmt --check`, `cargo clippy` with warnings as errors, `cargo test`, `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1`, and `pre-commit run --all-files`; verify all exit 0, including the named-test-exists check for every requirement of this change
- [ ] 10.3 Confirm the change's boundaries: no file in the change holds a real account name, vendor, amount or label from the owner's profile; the test run sent 0 requests to Plaid; the owner's Credential Manager entries are as they were; `git status` lists no data file; verify by the four outputs
- [ ] 10.4 Demonstrate with the owner on the real profile and the branch's build. The profile upgrades to layout 3 after a safety copy. The owner opens Overview, each Cash flow view and Settings › Categories; sorts one transaction once and one vendor every time; marks one vendor in Recurring's To sort; then refreshes and confirms all three choices are kept. Add the row "Cash flow on real data" to `docs/inspection-checklist.md` with the date and the result, recording counts only; verify the row is present
- [ ] 10.5 Run `openspec validate frame-cash-flow --strict`, push the branch and open the pull request; verify the CI run is green and record it in the "CI run on pull request" and "CI secret scan" rows of `docs/inspection-checklist.md`

## Workflow follow-up

- Archive the change once the pull request is merged, adding its requirements to the main specs.
- Then run the mock-up rounds for change 2 (Investments, Assets and Projections).
