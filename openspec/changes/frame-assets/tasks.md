# Tasks

## 1. Branch and plan

- [x] 1.1 Once change 2a's pull request (frame-investments) has merged and its archive has merged, move the branch `frame-assets` onto the up-to-date `main` and commit this change's planning files; verify `git log origin/main..HEAD` lists only this change's commits, `git status` is clean and `openspec validate frame-assets --strict` passes

## 2. Reading RentCast and Zillow

- [x] 2.1 Add `api.rentcast.io` and `files.zillowstatic.com`, each with its reason, to `engine/household/allowed_hosts.py`; update `tests/test_privacy.py::test_outbound_hosts_match_allow_list` to both scenarios of requirement 2.6 as modified, and name both services, what each is sent and the `rentcast-key` entry in `docs/privacy.md`; verify `uv run pytest tests/test_privacy.py tests/test_read_only.py` passes and requirement 1.2's list still holds 9 POST addresses
- [x] 2.2 Add `net.get_lines` and its hook `net.open_stream` (design Decision 2), refuse the hook in `tests/conftest.py::no_outside_network` as `send` is refused, and name it in `docs/read-only.md`; add a test that `get_lines` refuses a host off the list and an address that is not https, and that a test calling it without a stand-in fails; verify `uv run pytest tests/test_read_only.py tests/test_privacy.py` passes
- [x] 2.3 Add `HomeValueSource` and `IndexSource` to `engine/household/sources/base.py`, write `engine/household/sources/rentcast.py` (the GET, the query, the key in a header, the answers table of Decision 1) with a stand-in `tests/rentcast_double.py`, and add `tests/test_real_estate.py::test_only_the_address_is_sent` (requirement 13.5) and `::test_estimates_are_kept` (13.17); extend `tests/test_read_only.py::test_source_interface_is_fetch_only` to both new classes; verify `uv run pytest tests/test_real_estate.py tests/test_read_only.py` passes
- [x] 2.4 Write `engine/household/sources/zillow.py` (whole file read a line at a time, rows kept by 5-digit ZIP code, metro names matched by city prefix and first state) with a stand-in `tests/zillow_double.py` that serves small files of the real columns, holding both forms of metro name; add `tests/test_home_values.py::test_zillow_learns_nothing` (13.10), `::test_only_the_properties_zip_codes_are_kept` (the three scenarios of 13.12) and the conversion half of `::test_index_values_are_kept_exactly` (13.13); verify `uv run pytest tests/test_home_values.py` passes
- [x] 2.5 Write `tools/set_rentcast_key.py` on the pattern of `tools/set_tiingo_key.py`, storing `rentcast-key` through `engine/household/secrets.py`; add a test against the stand-in credential store that the key reaches no file, and describe the step in `docs/privacy.md`; verify the test passes and `uv run pytest tests/test_secrets.py` still passes

## 3. Layout 5

- [x] 3.1 Write `engine/household/storage/migrations/005_real_estate.sql` (design Decision 3: `properties`, `home_estimates`, `home_index`, `zip_metros`); extend `tests/test_layout.py` for layout 5, with a layout 4 profile keeping every value and gaining the empty tables; verify `uv run pytest tests/test_layout.py` passes
- [x] 3.2 Add layout 5 to "How the database layout changes over time" in `docs/profiles.md`; start `docs/assets.md` (what it does; Code, Runs, Tests; where the data is stored) and register it and `005_real_estate.sql` in `docs/feature-docs.toml`; verify the table names the file and its tables and `uv run pytest tests/test_feature_docs.py` passes

## 4. Loans, home values and net worth over time

- [x] 4.1 Write `engine/household/calculations/loans.py` (design Decision 5); add `tests/test_loans.py::test_principal_and_interest` (both scenarios of 13.20, and a rate of 0), `::test_escrow` (both of 13.21), `::test_yearly_schedule` (13.22, with the 2027 and 2042 figures) and `::test_past_balance` (both of 13.23, and a payment day of the 31st in a 30-day month); write "Calc 15: Loans" in `docs/calculations.md`; verify `uv run pytest tests/test_loans.py tests/test_calculations_doc.py` passes
- [x] 4.2 Write `engine/household/calculations/home_values.py` (design Decision 6: today's value, the joined index, past month ends, growth stretches); add `tests/test_real_estate.py::test_property_value` (both scenarios of 13.3), `tests/test_home_values.py::test_past_values_follow_the_index` (the three of 13.14, and a ZIP series joined to its metro) and `::test_growth_stretches` (both of 13.15, and an even count); write "Calc 16: Home values"; verify `uv run pytest tests/test_home_values.py tests/test_real_estate.py tests/test_calculations_doc.py` passes
- [x] 4.3 Write `engine/household/calculations/net_worth_history.py` (design Decisions 4 and 7: bank and card balances worked back, investments from change 2a's rebuilt history, loans and properties, the month ends, what moved each month, the parts held at an earliest balance); add `tests/test_net_worth_history.py::test_balances_are_worked_back` (both scenarios of 13.18, and a pending transaction left out), `::test_before_the_earliest_transaction` (13.19), `::test_net_worth_at_month_ends` (both of 13.24) and `::test_what_moved_net_worth` (both of 13.25); write "Calc 17: Net worth over time"; verify `uv run pytest tests/test_net_worth_history.py tests/test_calculations_doc.py` passes
- [x] 4.4 Add each property's value to today's net worth in `engine/household/calculations/net_worth.py`, naming a property with no value; extend `tests/test_overview.py::test_net_worth` to the four scenarios of 11.26 as modified; update Calc 9; verify `uv run pytest tests/test_overview.py tests/test_calculations_doc.py` passes
- [x] 4.5 Add the loans, home values and net worth history to `docs/assets.md`, citing Calc 9 and 15 to 17, and register the four modules in `docs/feature-docs.toml`; verify `uv run pytest tests/test_feature_docs.py` passes

## 5. Properties

- [x] 5.1 Write `engine/household/real_estate/` (add, change and remove a property with the checks of design Decision 8, its estimates removed with it, the loan accounts that can be linked) and the local-record requests `POST /api/properties`, `PUT /api/properties/{id}` and `DELETE /api/properties/{id}`; add `tests/test_real_estate_api.py` (each request, each refusal, and a removed property's loan account unchanged) and the requests' lines in `docs/local-api.md`; verify the tests, `tests/test_app_shell.py::test_changing_routes_are_local_only` and `tests/test_feature_docs.py` pass

## 6. Home values in the refresh

- [x] 6.1 Read RentCast in `engine/household/connections/refresh.py` after Tiingo and before anything is stored (design Decision 1: which properties, oldest estimate first, the count saved before each request through `ProfileStore.set_setting`, at most 10 a month), storing the estimates in the same save; add `tests/test_real_estate.py::test_rentcast_is_asked_monthly` (the four scenarios of 13.4) and `::test_rentcast_requests_are_capped` (both of 13.6); verify they pass and `uv run pytest tests/test_refresh.py tests/test_market_prices.py` still passes with 0 requests to the real Plaid, Tiingo, RentCast or Zillow
- [x] 6.2 Read Zillow in the refresh after RentCast (design Decision 2: when, at most once a day, the metro file only when needed, `zillow.read_on`, the chosen metros), storing the rows in the same save, with "Reading Zillow's home values" as the progress line; add `tests/test_home_values.py::test_zillow_is_read_monthly` (the four scenarios of 13.11) and the read-twice half of `::test_index_values_are_kept_exactly` (13.13); verify they pass
- [x] 6.3 Name what was not read, and keep the estimates and index held on every failure (Decision 1's table, Zillow's 404 and no answer); add `tests/test_real_estate.py::test_a_failure_leaves_the_rest_whole` (the three scenarios of 13.9, plus a refused key, a 429 and a Zillow 404) and `::test_rentcast_and_zillow_are_contacted_only_on_request` (both of 13.8); add the refresh's new steps to `docs/connected-accounts.md` and `docs/assets.md`; verify the tests and `uv run pytest tests/test_feature_docs.py` pass

## 7. The demo profile

- [x] 7.1 Extend `engine/household/demo.py` as design Decision 10 says (Home and Cabin, their estimates, the invented ZIP code `00000` with index values from November 2014, a second card); update `tests/test_demo_profile.py` with a test that the demo's ZIP code is `00000`, each property has a value, Cabin is bought in March 2026, the index has more than 120 months, and a demo refresh sends 0 requests to RentCast or Zillow; verify `uv run pytest tests/test_demo_profile.py` passes and two builds are identical
- [x] 7.2 Update "The demo profile" in `docs/profiles.md`; verify the properties, cards and counts it states match a built demo profile

## 8. The engine's requests

- [x] 8.1 Write `engine/household/real_estate/views.py` and add `GET /api/assets/net-worth`, `GET /api/assets/debts` and `GET /api/properties` (design Decision 8) to `engine/household/api/__init__.py`, with refusals in the existing form; add `tests/test_assets_api.py` against the demo profile, one test per read, checking the shapes, that the month ends' parts add up to each total, and that Debts lists the home's loan first; verify they pass and `uv run pytest tests/test_investments_api.py tests/test_connected_api.py` still passes
- [x] 8.2 Make the Overview's net worth line use `net_worth_history.month_ends` (design Decision 7), and add the RentCast count to the status answer; extend `tests/test_cash_flow_api.py` with a test that the Overview's month ends match `GET /api/assets/net-worth`'s, and `tests/test_app_shell.py` with a test that status reports the count from `settings.json` while signed out; list the new requests in `docs/local-api.md` and register `real_estate/` in `docs/feature-docs.toml`; verify the tests and `uv run pytest tests/test_overview.py tests/test_feature_docs.py` pass

## 9. The screens

- [x] 9.1 Update `ui/src/menu.ts` (Net worth and Debts built; Settings: Real estate after Account kinds); move the unbuilt-view case of `ui/src/App.test.tsx::lists every section and view, and unbuilt views say so` to Projections › Outlook (7.19 as modified), and update `docs/screen-map.md` (Net worth round 5 A, Debts round 4 B, Real estate round 6 B without rentals, each with its date); verify `npm --prefix ui test` and `uv run pytest tests/test_feature_docs.py` pass
- [x] 9.2 Add client functions for every request of design Decision 8 to `ui/src/api/client.ts` and invented sample answers to `ui/src/fixtures/sample.ts`, with tests in `ui/src/api/client.test.ts`; verify `npm --prefix ui test` passes and `tests/test_app_shell.py::test_ui_has_single_data_client` passes
- [x] 9.3 Build the net worth line (axis from `roundTicks` near the figures), the month-parts bars and the loan-years bars (design Decision 9); add the home values colour and its pairings to `ui/src/tokens/tokens.ts` and run the dataviz palette validator on the chart colours; add stories, style-guide rows, and cases in `ui/src/charts/charts.test.tsx::every series is named in words`; verify `npm --prefix ui test`, `npm --prefix ui run build-storybook` and `uv run pytest tests/test_visual_style.py` pass
- [x] 9.4 Build `NetWorthScreen` (round 5 A) with its story, style-guide row and tests in `ui/src/screens/NetWorthScreen.test.tsx`: `::shows the period at a glance` (both scenarios of 13.26), `::starts the axis near the figures` (13.27) and `::names the parts held at an earliest balance` (13.28); verify `npm --prefix ui test` passes
- [x] 9.5 Build `DebtsScreen` (round 4 B) with its story, row and tests in `ui/src/screens/DebtsScreen.test.tsx`: `::shows each loan with its payoff by year` (both scenarios of 13.29) and `::lists the cards below the loans` (both of 13.30); verify they pass
- [x] 9.6 Build `RealEstateScreen` (round 6 B, without rentals) with its story, row and tests in `ui/src/screens/RealEstateScreen.test.tsx`: `::adds, changes and removes a property` (the three scenarios of 13.1), `::shows each property's figures` (both of 13.2) and `::names Zillow as the source` (both of 13.16, with the Net worth half in `NetWorthScreen.test.tsx`); verify they pass
- [x] 9.7 Add the RentCast line to `StatusScreen` with `ui/src/screens/StatusScreen.test.tsx::shows the RentCast count` (13.7); verify `npm --prefix ui test` passes
- [x] 9.8 Compare headless-Edge pictures of Net worth, Debts and Real estate on the demo profile, at full width and at 1,050px, with the mock-ups (round 5 A, round 4 B, round 6 B); check that each chart fills its space with no large empty area (the concern of issues #19 to #21), and that no figure wraps. Run the keyboard check on each new view, and add "Where it shows on the screen" to `docs/assets.md`. Verify the "Keyboard focus ring" row of `docs/inspection-checklist.md` is dated and names the new views, and `uv run pytest tests/test_visual_style.py tests/test_feature_docs.py` passes

## 10. Integration

- [x] 10.1 Extend `tests/test_window_e2e.py` so a real start and sign-in to the demo profile opens Assets › Net worth and Debts and Settings › Real estate, and assert the start made no outside connection; verify `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1` passes with none skipped
- [x] 10.2 Run `uv run ruff check`, `npm --prefix ui test`, `npm --prefix ui run build`, `npm --prefix ui run build-storybook`, `cargo fmt --check`, `cargo clippy` with warnings as errors, `cargo test`, `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1`, and `pre-commit run --all-files`; verify all exit 0, including the named-test-exists check for every requirement of this change
- [x] 10.3 Confirm the change's boundaries. Verify each by its output:
  - no file in the change holds a real address, ZIP code, account name or amount from the owner's profile;
  - the test run sent 0 requests to Plaid, Tiingo, RentCast or Zillow;
  - the owner's entries in Credential Manager are as they were;
  - `settings.json` was not written by any test outside a temporary folder;
  - `git status` lists no data file.
- [x] 10.4 After group 11, demonstrate with the owner on the real profile and the branch's build:
  - the owner makes a free RentCast account and adds the key with `tools/set_rentcast_key.py`;
  - the profile upgrades to layout 5 after a safety copy;
  - the owner adds the home in Settings › Real estate and links the mortgage;
  - a refresh reads one estimate and Zillow's file, and Status reads "RentCast this month: 1 of 50";
  - a second refresh sends 0 requests to RentCast or Zillow;
  - the profile upgrades to layout 6 after a safety copy, and a refresh keeps the mortgage's original amount and term;
  - the owner opens Net worth and Debts and checks the mortgage's payment and payoff month against a statement.

  Add the row "Assets on real data" to `docs/inspection-checklist.md` with the date and counts only: properties, estimates read, RentCast requests this month, months of index held, accounts held at an earliest balance, and loans whose payment split is known. Verify the row is present.
- [ ] 10.5 Run 10.2's checks again after group 11, then run `openspec validate frame-assets --strict`, push the branch and open the pull request, linking issue #14; verify the CI run is green and record it in the "CI run on pull request" and "CI secret scan" rows of `docs/inspection-checklist.md`

## 11. Found in the owner's demo (2026-12-15)

- [x] 11.1 Write `engine/household/storage/migrations/006_loan_terms.sql` (design Decision 3: `loan_details` gains `original_minor` and `term_months`); read `origination_principal_amount` and `loan_term` in `convert.loan_details` and store them in the refresh; extend `tests/test_layout.py` for layout 6 (a layout 5 profile keeps every value and gains the empty columns), `tests/test_convert.py::test_card_and_loan_details` (terms of "30 year", "15 year" and "180 month", and a form that cannot be read), and `tests/test_refresh.py` (the two kept); add layout 6 to `docs/profiles.md` and register the file in `docs/feature-docs.toml`; verify `uv run pytest tests/test_layout.py tests/test_convert.py tests/test_plaid_source.py tests/test_refresh.py tests/test_feature_docs.py` passes
- [x] 11.2 Add the original-terms case to `engine/household/calculations/loans.py` (design Decision 5: the lender's payment, the payoff month from the schedule run from today's balance, not known when a month's interest is the payment or more) and pass the two figures through `real_estate/views.py` and `net_worth_history.load`; extend `tests/test_loans.py::test_principal_and_interest` to the four scenarios of 13.20 (and a rate of 0 with original terms), `::test_yearly_schedule` with the payoff in January 2042, and `::test_past_balance` with a loan that has no maturity date; update "Calc 15: Loans" in `docs/calculations.md`; verify `uv run pytest tests/test_loans.py tests/test_assets_api.py tests/test_net_worth_history.py tests/test_calculations_doc.py` passes
- [x] 11.3 Read RentCast's error code on a 403 in `engine/household/sources/rentcast.py`, giving "RentCast's API plan is not active. Turn it on in RentCast's API dashboard." for `billing/subscription-inactive` (design Decision 1's table); extend `tests/test_real_estate.py` with that answer and its message in the refresh, keeping the "refused the key" case; add the plan step to the owner's steps in `docs/assets.md`; verify `uv run pytest tests/test_real_estate.py` passes

## Workflow follow-up

- The owner reviews and merges the pull request; Claude never merges.
- Archive `frame-assets` after the merge, on its own branch and pull request, and move issue #14 to Done.
- Change 2b-2, Projections (issue #15), is explored and proposed next.
