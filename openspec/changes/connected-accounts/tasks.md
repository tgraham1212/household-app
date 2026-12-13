# Tasks

## 1. Branch and plan

- [x] 1.1 Commit this change's planning files to the branch `connected-accounts` (made from an up-to-date `main`); verify `git branch --show-current` prints `connected-accounts`, `git status` is clean and `openspec validate connected-accounts --strict` passes

## 2. The read-only rule

- [x] 2.1 Add `production.plaid.com` with its reason to `ALLOWED_HOSTS` and the nine addresses of design Decision 2 to a new `ALLOWED_POSTS` in `engine/household/allowed_hosts.py`; update `tests/test_privacy.py::test_outbound_hosts_match_allow_list` to both scenarios of requirement 2.6; verify it passes
- [x] 2.2 Add `post_listed` to `engine/household/net.py` (refuses any host or path off the lists before building a request; sends JSON; one replaceable sending function shared with `get`) with `tests/test_read_only.py::test_post_is_refused_off_the_written_list` (an unlisted path on the listed host, a listed path on another host, plain http); verify it passes and nothing was sent
- [x] 2.3 Change `tools/checks/read_only.py` per design Decision 2 (POST and a request body allowed only inside `post_listed` in `net.py`; PUT, PATCH, DELETE fail anywhere; the list check for unlisted hosts, missing reasons and the "never" addresses); rename the engine check to `tests/test_read_only.py::test_engine_sends_read_requests_only` and extend the sample-code tests to a POST outside `post_listed`, a `post_listed` that skips the list check, and a "never" address on the list; verify `tests/test_read_only.py` passes
- [x] 2.4 Add a fixture in `tests/conftest.py` that applies to every test and makes the real sending function raise; verify a throwaway test that calls `net.get` on the listed host fails with that message, then remove the throwaway test
- [x] 2.5 Bring `docs/read-only.md` (layers 2 and 3, the nine addresses, what is left off and why) and the "Read-only" standard in `openspec/config.yaml` in line with requirement 1.2; verify `uv run pytest tests/test_feature_docs.py tests/test_read_only.py` passes and `openspec list --json` parses the config without a warning

## 3. Amounts and the database layout

- [x] 3.1 Add `Money.from_decimal_number` to `engine/household/money.py` and `tests/test_money.py::test_decimal_numbers_become_exact_minor_units` covering the four scenarios of requirement 4.6; verify it passes
- [x] 3.2 Write `engine/household/connections/convert.py` (design Decision 8: sign, balances of debts, quantities and prices as decimal text, dates, "not given", kinds from type and subtype, currencies without a code) with unit tests for each rule, using invented values only; verify they pass
- [x] 3.3 Add "Calc 3" to `docs/calculations.md` describing the rules of 3.1 and 3.2 (module, formula, data sources, plain-English description, assumptions and decisions); verify `uv run pytest tests/test_calculations_doc.py` passes
- [x] 3.4 Write layout 2 as `engine/household/storage/migrations/002_connected_accounts.sql` (design Decision 9, with the `accounts` table rebuilt) and tests: a layout-1 profile with the demo's three accounts and their transactions upgrades with every row intact; a new profile is created at layout 2; a safety copy precedes the upgrade; verify they pass
- [x] 3.5 Update "How the database layout changes over time" and the storage description in `docs/profiles.md` for layout 2; verify the tables named there match the migration file and `uv run pytest tests/test_feature_docs.py` passes

## 4. The Plaid source and its stand-in

- [x] 4.1 Write `tests/plaid_double.py` (design Decision 12): answers for the nine addresses in the recorded shapes, with switches for pending-then-posted, a withdrawn transaction, a missing balance, a missing cost basis, a security without a ticker, a login needing renewal, an error from one institution, history "not ready", and a login with a forbidden product; verify a test of the stand-in itself shows each switch changes the answer
- [x] 4.2 Add `fetch_transaction_changes`, `fetch_investment_activity` and `fetch_liabilities` to `DataSource` in `engine/household/sources/base.py`; verify `tests/test_read_only.py::test_source_interface_is_fetch_only` still passes
- [x] 4.3 Write `PlaidSource` in `engine/household/sources/plaid.py` (design Decision 4: one login per source, every fetch operation, paging, records returned in the app's own terms through `convert.py`, the four kinds of error) with `tests/test_plaid_source.py` driving every operation against the stand-in, including a second page, each error kind, and a record of an unknown shape being skipped and counted; verify it passes and that no request left the stand-in
- [x] 4.4 Start `docs/connected-accounts.md` (what it does; Code, Runs and Tests; where the data comes from; the per-institution findings of the trial) and register it in `docs/feature-docs.toml` with `sources/plaid.py`, `connections/` and `allowed_hosts.py`; verify `uv run pytest tests/test_feature_docs.py` passes

## 5. Connections

- [x] 5.1 Write the connections store in `engine/household/connections/` (rows in the profile, tokens through `engine/household/secrets.py`, keeping `plaid-items` current) with `tests/test_connections.py::test_connections_belong_to_a_profile` and `::test_tokens_reach_no_file` (both scenarios of requirement 2.13, searching the decrypted profile and every file in the data folder), using test-only Credential Manager names that the tests remove; verify they pass and `cmdkey /list` shows none of the test names afterwards
- [x] 5.2 Write the read-login check of design Decision 3 with `tests/test_connections.py::test_only_read_logins_are_accepted` covering the scenarios of requirement 1.3; verify it passes
- [x] 5.3 Write taking over (design Decision 5) with `tests/test_connections.py::test_existing_logins_are_taken_over` covering both scenarios of requirement 10.2 and asserting 0 linking requests reached the stand-in; verify it passes
- [x] 5.4 Write connecting and renewing (design Decision 6: the link request, opening the browser through a function handed in, the background wait with the clock handed in, exchange, the 30-minute limit, stopping when the profile closes) with `tests/test_connections.py::test_connecting_runs_in_the_browser` (three scenarios of requirement 10.3) and `::test_renewal_keeps_the_login`; verify they pass in under 10 seconds and no browser was opened
- [x] 5.5 Write the "needs attention" report with `tests/test_connections.py::test_connections_needing_attention_are_reported` (permission ended, ending within 30 days, refused at the last refresh, not connected on this PC); verify it passes
- [x] 5.6 Add "Connections" to `docs/connected-accounts.md` (taking over, connecting, renewing, the 10 logins, another PC) and the Credential Manager rows and the paragraph on Plaid to `docs/privacy.md` (what is sent, that Plaid keeps a copy); verify the names in the documents match the code and `uv run pytest tests/test_feature_docs.py` passes

## 6. The refresh

- [x] 6.1 Write the refresh in `engine/household/connections/refresh.py` (design Decision 7: per-connection reads held in memory, one safety copy and one save when something differs, the investment activity window, partial history) with `tests/test_refresh.py::test_refresh_reads_every_connection` covering both scenarios of requirement 10.4; verify it passes
- [x] 6.2 Add `tests/test_refresh.py::test_repeated_refresh_holds_each_record_once` (three scenarios of requirement 10.7) and `::test_balances_and_positions_keep_one_record_per_day` (the date handed in); verify they pass
- [x] 6.3 Add `tests/test_refresh.py::test_values_not_given_stay_empty` and `::test_owner_kind_is_kept` (requirements 10.9 and 10.10); verify they pass
- [x] 6.4 Add `tests/test_refresh.py::test_one_failure_does_not_stop_the_rest` (both scenarios of requirement 10.6, and a login that gained a forbidden product) and extend `tests/test_backup.py::test_safety_copy_before_a_bulk_rewrite` with the two refresh scenarios of requirement 9.4; verify they pass
- [x] 6.5 Run the refresh in one background worker with a reported state (idle, running with the institution in hand, finished with a result) that stops when the profile closes, with tests: a second refresh asked for while one runs is refused with a message; closing the profile mid-refresh leaves the file unchanged; verify they pass
- [x] 6.6 Add "The refresh" and "What is stored" to `docs/connected-accounts.md`, citing Calc 3; verify the described order of steps matches `refresh.py` and `uv run pytest tests/test_feature_docs.py` passes

## 7. The engine's requests and commands

- [x] 7.1 Add the requests of design Decision 10 to `engine/household/api/` (signed-in profile required; refusals in the existing form), list them in `docs/local-api.md`, and add `/api/accounts` and `/api/connections` to the local-record paths; add API tests for each request against the stand-in and `tests/test_refresh.py::test_plaid_is_contacted_only_on_request` (both scenarios of requirement 10.5, counting requests at the stand-in through start, sign-in and a refresh); verify they pass along with `tests/test_app_shell.py::test_changing_routes_are_local_only`
- [x] 7.2 Add the `household connections list`, `take-over` and `refresh` commands to `engine/household/launcher.py` with tests in `tests/test_launcher.py` (the open profile is chosen by name and its password is asked for without showing it); document them in `docs/connected-accounts.md` and `README.md`; verify the tests pass and each documented command runs as written on a throwaway data folder with the stand-in

## 8. The demo profile

- [x] 8.1 Extend `engine/household/demo.py` to build an investment account with at least 4 positions, a loan, card details and 12 months of balance records, all generated from the seed, with 0 connections; update `tests/test_demo_profile.py::test_seed_is_repeatable` and `::test_demo_has_accounts_and_history` to the scenarios of requirement 3.5; verify they pass and the existing demo tests still pass
- [x] 8.2 Update "The demo profile" in `docs/profiles.md`; verify the counts it states match a built demo profile

## 9. The views

- [x] 9.1 Publish mock-ups of the four views (two or three arrangements, invented data, checked in headless Edge before publishing) privately for the owner; record the owner's choice and adjustments in this design under Decision 11 and in `docs/screen-map.md`; verify both name the chosen arrangement and the date
- [x] 9.2 Add the client functions for the requests of design Decision 10 to `ui/src/api/client.ts` and invented sample data to `ui/src/fixtures/sample.ts`, with tests in `ui/src/api/client.test.ts`; verify `npm --prefix ui test` passes
- [x] 9.3 Build `AccountsScreen` with its style-guide entry and `ui/src/screens/AccountsScreen.test.tsx::lists every account by kind with its latest balance and date` (both scenarios of requirement 10.13 and "not given" for a missing balance), and `AccountKindsScreen` in Settings for setting an account's kind, tested in `ui/src/screens/AccountKindsScreen.test.tsx`; verify the tests pass and the entries draw
- [x] 9.4 Build `TransactionsScreen` with its entry and `ui/src/screens/TransactionsScreen.test.tsx::lists transactions newest first with date, description, category and amount` (both scenarios of requirement 10.14, and paging); verify the test passes
- [x] 9.5 Build `HoldingsScreen` with its entry and `ui/src/screens/HoldingsScreen.test.tsx::lists each position with symbol, quantity, price, value and cost basis` (both scenarios of requirement 10.15); verify the test passes
- [x] 9.6 Build `ConnectionsScreen` with its entry and `ui/src/screens/ConnectionsScreen.test.tsx::shows each connection with its last refresh and what needs attention` (both scenarios of requirement 10.16, take-over offered when logins are waiting, the 10-login note at Connect, renewal, a failed refresh); verify the test passes
- [x] 9.7 Show the chosen header in `ui/src/App.tsx` as design Decision 11 places the views (Assets, Spending, Investments, and Settings reached from the header, with Status moved into Settings and the refresh line in the header), with tests in `ui/src/App.test.tsx` (each view is reached; a locked engine still discards what the views hold); verify `npm --prefix ui test`, `npm --prefix ui run build` and `npm --prefix ui run build-storybook` exit 0
- [x] 9.8 Compare headless-Edge pictures of the four entries with the chosen mock-ups and run the keyboard check on each view; add the views to `docs/style-guide.md` and "Where it shows on the screen" to `docs/connected-accounts.md`; verify `uv run pytest tests/test_visual_style.py tests/test_feature_docs.py` passes and the "Keyboard focus ring" row of `docs/inspection-checklist.md` is dated and names the four views
- [x] 9.9 Add "All accounts" to the Register, as the owner asked on 2026-12-13: `GET /api/transactions` for every account's transactions together, tested in `tests/test_connected_api.py::test_transactions_of_all_accounts_together`; the picker's first choice, an Account column, and the Register opening on it, tested in `ui/src/screens/TransactionsScreen.test.tsx` and `ui/src/App.test.tsx`; verify both suites pass

## 10. Integration

- [x] 10.1 Extend `tests/test_window_e2e.py` so a real start and sign-in to the demo profile shows the accounts view with the demo's accounts, and assert the start made no outside connection; verify `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1` passes with none skipped
- [x] 10.2 Run `uv run ruff check`, `npm --prefix ui test`, `npm --prefix ui run build`, `npm --prefix ui run build-storybook`, `cargo fmt --check`, `cargo clippy` with warnings as errors, `cargo test`, `npm --prefix window run build`, `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1`, and `pre-commit run --all-files`; verify all exit 0, including the named-test-exists check for every requirement of this change
- [x] 10.3 Confirm the change's boundaries: no file in the change holds a real account name, number, balance, institution login or token; the test run sent 0 requests to Plaid (the every-test fixture of 2.4 raised 0 times unexpectedly and Plaid's dashboard shows no new login); the owner's five Credential Manager entries and `plaid-items` are as they were; `git status` lists no data file; verify by the four outputs
- [x] 10.4 Demonstrate with the owner on the real profile and the branch's build: take over the five logins, refresh, and open the four views. The owner confirms that the number of accounts per institution is right and that three balances of the owner's choosing match the institutions' own sites, without reading any figure out. Add the row "Real accounts are read" to `docs/inspection-checklist.md` with the date and result, recording counts and dates only; verify the row is present and Plaid's dashboard still shows 5 logins
- [ ] 10.5 Run `openspec validate connected-accounts --strict`, push the branch and open the pull request; verify the CI run is green and record it in the "CI run on pull request" and "CI secret scan" rows of `docs/inspection-checklist.md`

## Workflow follow-up

- Archive the change once the pull request is merged, adding its requirements to the main specs.
- Check again whether Brokerage A's older activity arrived, and record the answer in `docs/connected-accounts.md`.
- Later changes, each beginning with explore: `market-prices` (Tiingo), `home-value` (RentCast, with a monthly cap so the free tier cannot be exceeded), `file-import` (older history; Brokerage B activity; Bank C before October 2026), refreshing automatically, and deleting a profile from the profile screen.
