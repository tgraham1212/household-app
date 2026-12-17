# Tasks

This change is the project's second epic (design Decision 1). Group 1 and group 2 (wave 1)
are done by Claude on the branch `statement-import`. Groups 3 to 6 are the pieces A to D,
each a sub-issue of #50, each built by a helper agent in its own copy of the project on its
own branch started from group 2's last commit; all four start at once. Group 7 (wave 3) is
done by Claude. A helper ticks only its own group's boxes.

## 1. Branch and plan

- [x] 1.1 Commit this change's planning files on the branch `statement-import`, started from an up-to-date `main`; verify `git log origin/main..HEAD` lists only this change's commits, `git status` is clean and `openspec validate statement-import --strict` passes
- [x] 1.2 Open the four sub-issues of #50 (pieces A to D), each written to the card rule from its group below and design Decisions 1 and 11, labelled and on the board; verify each shows under #50's sub-issues and on the board in Next

## 2. Wave 1: the shared files

- [x] 2.1 Write `engine/household/storage/migrations/008_statement_import.sql` (design Decision 2); extend `tests/test_layout.py` with a layout 7 profile gaining `imports` and `transactions.import_id`, every other value kept; add layout 8 to `docs/profiles.md`; verify `uv run pytest tests/test_layout.py tests/test_feature_docs.py` passes
- [x] 2.2 Add `engine/household/imports/` with `ofx.py` (the output types and exceptions of design Decision 3; `read` raising not built) and `history.py` (`history`, `import_file`, `remove` refusing with 501), and `calculations/imported.py` with its docstring and the signatures of design Decision 4; add `USUAL` and `Choices.usual` (empty by default) to `calculations/categories.py`; verify `uv run ruff check` and `uv run pytest tests/test_categories.py` pass
- [x] 2.3 Write `tests/ofx_samples.py`: a builder of OFX 1 and OFX 2 text, as bytes, from invented accounts, rows and balances, with a test that each form starts as its header says and holds what was given; verify `uv run pytest tests/test_ofx_samples.py` passes and `git check-ignore tests/ofx_samples.py` reports nothing
- [x] 2.4 Add the three requests of design Decision 6 to `engine/household/api/__init__.py` (the base64 body with its 20 MB limit, the 413 and 422 refusals) and their rows in `docs/local-api.md`; verify `uv run pytest tests/test_app_shell.py` passes, with `test_changing_routes_are_local_only` counting the POST and DELETE as local
- [x] 2.5 Add every type and request function of design Decision 7 to `ui/src/api/client.ts` (the import with `SLOW_TIMEOUT_MS`, the file read as bytes and sent as base64), and write `ui/src/fixtures/history.ts` with sample `History` and `ImportResult` answers from round 8 C revised's invented figures; extend `ui/src/api/client.test.ts` with the three paths; verify `npm --prefix ui test -- src/api` and `npm --prefix ui run build` pass
- [x] 2.6 Add the two colour tokens of design Decision 8 to `ui/src/tokens/tokens.ts` with their pairings, run the palette validator on them against the dark surface, and name them in `docs/style-guide.md`; verify `npm --prefix ui test -- src/tokens` passes (contrast, sRGB range, colour blindness)
- [x] 2.7 Add History after Connections in Settings (`built: false`) to `ui/src/menu.ts`; add `HistoryScreen.tsx` taking its answer and showing its title, and wire it in `ui/src/SignedIn.tsx` to its requests; verify `npm --prefix ui test` passes
- [x] 2.8 Write the skeleton of `docs/statement-import.md` (what it does; Code, Runs, Tests; sections for the file, the days added, categories, the balance check, the History view) and the heading and Module line of "Calc 20: What a bank's file adds" in `docs/calculations.md`; register the document in `docs/feature-docs.toml`; verify `uv run pytest tests/test_feature_docs.py tests/test_calculations_doc.py` passes
- [x] 2.9 Run every check (`npm --prefix ui test`, `npm --prefix ui run build`, `uv run ruff check`, `uv run pytest`) and commit; verify all pass and the commit is the one the helpers start from
  - All pass but `tests/test_requirements.py::test_requirement_format`, which names the 12 tests the plan gives the pieces and wave 3 to write (`Verified by:` lines). It passes once they are joined in wave 3; each piece makes its own names disappear.

## 3. Piece A: the OFX reader

- [x] 3.1 Write the tag reader of design Decision 3 in `imports/ofx.py` for OFX 1 and OFX 2, with the five entities, and the text encodings from the header with UTF-8 then Windows-1252; add `tests/test_statement_import.py::test_reads_both_forms` (10.18's first three scenarios, through `tests/ofx_samples.py`) and reader tests for a Windows-1252 description, an OFX 2 file with no closing tag on a value, and an address in the header that is never kept; verify `uv run pytest tests/test_statement_import.py tests/test_ofx_reader.py` passes and `uv run ruff check` raises no `S` finding
- [x] 3.2 Read amounts with `Decimal` into whole cents, dates from the first 8 digits, the description from NAME, PAYEE or MEMO, and the last 4 digits of ACCTID only; raise `NotOfx` and `InvestmentsOnly`; add the reader tests for a missing amount (left as None), `-45.10`, `2850.00`, a masked ACCTID, a file that is not OFX and one with investment accounts only (10.18's last two scenarios at the reader); verify they pass
- [x] 3.3 Write the section on the file in `docs/statement-import.md` (what is read, both forms, encodings, what is never kept); verify `uv run pytest tests/test_feature_docs.py` passes
- [x] 3.4 Run every check in the piece's copy and commit on branch `statement-import-a-reader`; verify all pass

## 4. Piece B: Calc 20 and carrying out an import

- [x] 4.1 Write `match`, `plaid_begins`, `to_add` and `balance_check` in `calculations/imported.py` (design Decision 4), working on hand-built `Statement` values; add `tests/test_statement_import.py::test_accounts_matched_by_last_digits` (10.19), `::test_only_days_before_plaid` (10.20), `::test_amounts` (10.22) and `::test_balance_check` (10.23), each with its requirement's scenarios and a card balance of each sign; verify `uv run pytest tests/test_statement_import.py` passes
- [x] 4.2 Make `imports/history.py` carry out an import (design Decision 4's seven steps, with the safety copy before the first write) and its removal, and answer `History` and `ImportResult` (design Decision 7); add `::test_imported_once` (10.21), `::test_list_and_remove` (10.24) and `::test_safety_copy_before_import` (9.4's two new scenarios); verify they pass
- [x] 4.3 Answer the three requests from `imports/history.py`; add tests in `tests/test_statement_import.py` that the requests on an invented profile answer every field with amounts in whole minor units, refuse each case of 10.18, 10.19 and 10.20 with its message and status, and refuse a body over 20 MB with 413; verify they pass
- [x] 4.4 Write Calc 20 in `docs/calculations.md` (module, formula, data sources, description with a worked example, assumptions) and the sections on the days added, the balance check and removing in `docs/statement-import.md`; verify `uv run pytest tests/test_calculations_doc.py tests/test_feature_docs.py` passes
- [x] 4.5 Run every check in the piece's copy and commit on branch `statement-import-b-import`; verify all pass

## 5. Piece C: the vendor's usual category

- [x] 5.1 Build `Choices.usual` in `cashflow/records.py:read_choices` from the posted rows not from a file, sorted by the first three steps, with a tie going to the latest; add the `USUAL` step to `sort` for imported rows only (design Decision 5); add `tests/test_categories.py::test_imported_vendor_usual_category` (11.1's three new scenarios) and keep `::test_first_category_that_applies` passing; verify `uv run pytest tests/test_categories.py tests/test_cash_flow.py` passes
- [x] 5.2 Show the new step's source wherever the categories view names a step today, with a test in its screen's test file; verify `npm --prefix ui test` passes
- [x] 5.3 Write Calc 5's new step in `docs/calculations.md`, the categories section of `docs/statement-import.md`, and where the older months come from in `docs/cash-flow.md`; verify `uv run pytest tests/test_calculations_doc.py tests/test_feature_docs.py` passes
- [x] 5.4 Run every check in the piece's copy and commit on branch `statement-import-c-usual-category`; verify all pass

## 6. Piece D: the History screen

- [ ] 6.1 Build the `HistoryBar` chart (two series on a shared month scale, a 2px gap, a legend, month labels every 6 months, a tooltip on each segment, a table view), with stories for Plaid only, Plaid and one import, and two imports; verify `npm --prefix ui test -- src/charts src/stories` passes
- [ ] 6.2 Build `HistoryScreen` from round 8 C revised (design Decision 8) against `ui/src/fixtures/history.ts`: the import button and its message, the accounts with their bars and start days, "Remove the import" with its one question; stories for no imports, an import's message with a balance off, and a refusal; add `ui/src/screens/HistoryScreen.test.tsx::shows each account's history and its imports` (10.25's three scenarios); mark History built in `ui/src/menu.ts`; verify `npm --prefix ui test` passes
- [ ] 6.3 Name the new chart in `docs/style-guide.md` and describe the view in `docs/statement-import.md`'s History section; take screenshots of the screen's stories and compare them with the round 8 board; verify `uv run pytest tests/test_feature_docs.py tests/test_visual_style.py` passes
- [ ] 6.4 Run every check in the piece's copy and commit on branch `statement-import-d-history-screen`; verify all pass

## 7. Wave 3: join, check and demonstrate

- [ ] 7.1 Merge the four piece branches into `statement-import`, resolving any conflict in shared files, with `imports/history.py` reading files through piece A's reader; add an end-to-end test that an OFX 1 and an OFX 2 file from `tests/ofx_samples.py` go through the request into a profile, with imported rows taking their vendor's usual category; verify every check passes on the joined branch
- [ ] 7.2 Add `tests/test_statement_import.py::test_file_not_kept` (2.19: no copy of the file, no full account number in the profile) and `::test_import_stays_local` (10.26: 0 requests leave the PC, no file written but the profile and its safety copy); describe both in `docs/privacy.md`; verify they pass
- [ ] 7.3 Add the demo profile's import (design Decision 9); open Settings › History, Assets › Net worth and Projections › Monthly on the demo profile, screenshot them and compare with round 8 C revised; verify the bar shows both colours, net worth reaches back 6 months further, and `uv run pytest tests/test_demo_profile.py` passes
- [ ] 7.4 Update `docs/screen-map.md` (Settings › History, built, with its mock-up) and run `openspec validate statement-import --strict`; verify `uv run pytest tests/test_feature_docs.py tests/test_requirements.py` passes
- [ ] 7.5 Push `statement-import`, open one pull request closing #50 and its four sub-issues and naming #17, and wait for CI; verify Checks, Window and Secret scan are green
- [ ] 7.6 Demonstration with the owner at the PC: import Bank C's real file (the owner chooses it; only counts are read back), check the message, the bar, the balance check and Monthly's income, try Remove and import again; also the in-person checks still waiting (#53's fixed header and #54's split-adjusted chart in the real window); verify the owner confirms the history and figures make sense

## Workflow follow-up

- After the owner merges the pull request, archive the change on its own branch and pull request, as earlier changes were.
- Record what the second epic taught on #50 and in the project's way of working.
