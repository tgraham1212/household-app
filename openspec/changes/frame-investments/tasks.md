# Tasks

## 1. Branch and plan

- [x] 1.1 Once pull request 12 (the frame-cash-flow archive) has merged, move the branch `frame-investments` onto the up-to-date `main` and commit this change's planning files; verify `git log origin/main..HEAD` lists only this change's commits, `git status` is clean and `openspec validate frame-investments --strict` passes

## 2. Reading prices from Tiingo

- [x] 2.1 Add `PriceSource` with `fetch_daily_prices(symbol, start, end)` to `engine/household/sources/base.py` and remove the unused `DataSource.fetch_prices` stub (design Decision 1); extend `tests/test_read_only.py::test_source_interface_is_fetch_only` to classes built on `PriceSource`, and name it in `docs/read-only.md`; verify `uv run pytest tests/test_read_only.py tests/test_feature_docs.py` passes
- [x] 2.2 Add `api.tiingo.com` with its reason to `engine/household/allowed_hosts.py`; update `tests/test_privacy.py::test_outbound_hosts_match_allow_list` to both scenarios of requirement 2.6 as modified, and name Tiingo, what it is sent and the `tiingo-key` entry in `docs/privacy.md`; verify `uv run pytest tests/test_privacy.py tests/test_read_only.py` passes and requirement 1.2's list still holds 9 POST addresses
- [x] 2.3 Write `engine/household/sources/tiingo.py` (the GET, the key in a header, dot to dash in symbols, the answers table of Decision 1) and a Tiingo stand-in `tests/tiingo_double.py`; add `tests/test_market_prices.py::test_only_symbols_and_dates_are_sent` (requirement 12.2) and the conversion half of `::test_prices_are_kept_exactly` (12.7: `189.98` stays `189.98`), and write "Calc 10: Market prices" in `docs/calculations.md` (exact text, the latest close on or before a day, the broker's price when there is none); verify `uv run pytest tests/test_market_prices.py tests/test_calculations_doc.py` passes
- [x] 2.4 Write `tools/set_tiingo_key.py`, which asks for the key without showing it and stores it through `engine/household/secrets.py` as `tiingo-key`; add a test against the stand-in credential store that the key reaches no file, and describe the step in `docs/privacy.md`; verify the test passes and `uv run pytest tests/test_secrets.py` still passes

## 3. Layout 4

- [x] 3.1 Write `engine/household/storage/migrations/004_investments.sql` (design Decision 3: `prices`, `price_reads`, `settings` with the starting tax rates 22, 15 and 5, and `accounts.investment_type`); extend `tests/test_layout.py` for layout 4, with a layout 3 profile keeping every value and gaining the starting rates; verify `uv run pytest tests/test_layout.py` passes
- [x] 3.2 Add layout 4 to "How the database layout changes over time" in `docs/profiles.md` and register `004_investments.sql` there in `docs/feature-docs.toml`; verify the table names the file and its tables and `uv run pytest tests/test_feature_docs.py` passes

## 4. Prices in the refresh

- [x] 4.1 Read prices in `engine/household/connections/refresh.py` after every connection is read and before anything is stored (design Decision 2: which symbols, which days, the order, the cap of 45, no key), storing them in the same save; add `tests/test_market_prices.py::test_prices_are_read_for_held_symbols` (both scenarios of 12.1), `::test_tiingo_is_contacted_only_on_request` (both of 12.3), `::test_each_symbol_is_read_once_a_day` (both of 12.4), `::test_requests_are_capped` (12.5) and the day-read-twice half of `::test_prices_are_kept_exactly` (12.7); verify they pass and `uv run pytest tests/test_refresh.py` still passes with 0 requests to the real Plaid or Tiingo
- [x] 4.2 Name what was not read in the refresh's result, and keep the prices held on every failure (Decision 1's table); add `tests/test_market_prices.py::test_a_failure_at_tiingo_leaves_the_rest` (the three scenarios of 12.6, plus a refused key and an answer of 429), and add prices to the refresh in `docs/connected-accounts.md`; verify the tests and `uv run pytest tests/test_feature_docs.py` pass

## 5. Retirement or Brokerage

- [x] 5.1 Write the account-type rule (design Decision 4) and the local-record request `PUT /api/accounts/{id}/investment-type`, kept across refreshes; add `tests/test_investment_returns.py::test_retirement_or_brokerage` (both scenarios of 12.8, and every subtype of the list), an API test for the request and its refusals, and the request's line in `docs/local-api.md`; start `docs/investments.md` (what it does; Code, Runs, Tests; the subtype list) and register it in `docs/feature-docs.toml`; verify the tests, `tests/test_app_shell.py::test_changing_routes_are_local_only` and `tests/test_feature_docs.py` pass

## 6. Past holdings and returns

- [x] 6.1 Write `engine/household/calculations/prices.py` (the latest close on or before a day, the broker's price when there is none) and `engine/household/calculations/holdings_history.py` (Decision 5's table, working back from each recorded day, cash, splits from Tiingo when Plaid has none, each day's value); add `tests/test_investment_returns.py::test_past_holdings` (both scenarios of 12.9, and a split Plaid did not report), `::test_value_on_a_day` (both of 12.10), `::test_past_cash` (12.11) and `::test_rebuilt_value_is_checked` (12.18), and write "Calc 11: Past holdings and value"; verify `uv run pytest tests/test_investment_returns.py tests/test_calculations_doc.py` passes
- [x] 6.2 Write `engine/household/calculations/returns.py` (money put in, periods, time-weighted return for an account or a group, `SPY`, points against it, the breakdown); add `tests/test_investment_returns.py::test_money_put_in` (both scenarios of 12.12), `::test_periods` (both of 12.13), `::test_time_weighted_return` (both of 12.14), `::test_market_return` (12.15), `::test_against_the_market` (12.16) and `::test_change_in_value` (12.17), and write "Calc 12: Returns"; verify they pass
- [x] 6.3 Add the activity table, working back and returns to `docs/investments.md`, citing Calc 10 to 12, and register the three modules; verify `uv run pytest tests/test_feature_docs.py` passes

## 7. Lots, trades and taxes

- [x] 7.1 Write `engine/household/calculations/lots.py` (design Decisions 5 and 7); add `tests/test_trades.py::test_first_in_first_out` (12.19), `::test_lots` (both scenarios of 12.20), `::test_before_lot` (both of 12.21), `::test_unknown_cost_is_left_out` (12.22), `::test_long_or_short_term` (both of 12.23), `::test_before_lot_term` (12.24) and `::test_trade_figures` (12.25), and write "Calc 13: Lots and trades", stating that every split cost adds up exactly to the lot's cost; verify `uv run pytest tests/test_trades.py tests/test_calculations_doc.py` passes
- [x] 7.2 Write `engine/household/calculations/taxes.py` (design Decision 8); add `tests/test_taxes.py::test_tax_on_trades` (the three scenarios of 12.26), `::test_net_loss` (12.27, and a long-term loss carried forward as long term) and `::test_long_term_soon` (12.28, and a lot with a loss left off the list), and write "Calc 14: Estimated tax on trades"; verify they pass
- [x] 7.3 Add the "before" lot, terms and the tax estimate to `docs/investments.md`, citing Calc 13 and 14, and register both modules; verify `uv run pytest tests/test_feature_docs.py` passes

## 8. The demo profile

- [x] 8.1 Extend `engine/household/demo.py` as design Decision 9 says (Brokerage Account with about 14 sales, the existing account reported as `ira`, `NFTSX` in both, a share transfer in, daily invented prices for every symbol and `SPY` with one split, one lot turning long term within 90 days of 2026-12-13); update `tests/test_demo_profile.py`, with a test that the demo has sales in both accounts, both terms, gains and losses in 2025 and 2026, a sale spanning 2 lots, a "before" lot in each account, and no account named by the 12.18 check; verify `uv run pytest tests/test_demo_profile.py` passes and two builds are identical
- [x] 8.2 Update "The demo profile" in `docs/profiles.md`; verify the accounts, symbols and counts it states match a built demo profile

## 9. The engine's requests

- [x] 9.1 Write `engine/household/investments/views.py` (reads the profile once per request and works the history out once) and add the four investment reads of design Decision 10 to `engine/household/api/__init__.py`, with the refusals in the existing form; add `tests/test_investments_api.py` against the demo profile, one test per read, checking the shapes and that the trades' Brokerage gains match the taxes' inputs; verify they pass and `uv run pytest tests/test_connected_api.py` still passes
- [x] 9.2 Add `GET` and `PUT /api/settings/tax-rates` (0 to 60, at most 2 decimals, put back the defaults) with `tests/test_investments_api.py::test_tax_rates` (both API halves of requirement 12.41) and the refresh result's prices line; list every new request in `docs/local-api.md` and register `investments/` in `docs/feature-docs.toml`; verify the tests, `tests/test_app_shell.py::test_changing_routes_are_local_only` and `tests/test_feature_docs.py` pass

## 10. The screens

- [x] 10.1 Update `ui/src/menu.ts` (Investments: Holdings, Performance, Trades; Settings: Assumptions after Account kinds; Activity removed); add `ui/src/App.test.tsx::investments has holdings, performance and trades` (12.29), move the unbuilt-view case of `::lists every section and view, and unbuilt views say so` to Assets › Net worth (7.19 as modified), and update `docs/screen-map.md` (the new views, Activity gone, Assumptions, the round 5 to 7 choices and the mock-up link); verify `npm --prefix ui test` and `uv run pytest tests/test_feature_docs.py` pass
- [x] 10.2 Add client functions for every request of design Decision 10 to `ui/src/api/client.ts` and invented sample answers to `ui/src/fixtures/sample.ts`, with tests in `ui/src/api/client.test.ts`; verify `npm --prefix ui test` passes and `tests/test_app_shell.py::test_ui_has_single_data_client` passes
- [x] 10.3 Build `ReturnChart`, `PriceChart`, `TradeDots` and `ValueBreakdown`, and give `FigureRow` its no-wrap layout (design Decision 11); add their colour pairings to `ui/src/tokens/tokens.ts` and run the dataviz palette validator on them; add stories, style-guide rows, and cases in `ui/src/charts/charts.test.tsx::every series is named in words`; verify `npm --prefix ui test`, `npm --prefix ui run build-storybook` and `uv run pytest tests/test_visual_style.py` pass
- [x] 10.4 Rewrite `HoldingsScreen` (round 6 A) with its story, style-guide row and tests in `ui/src/screens/HoldingsScreen.test.tsx`: `::lists each holding rolled up across accounts` (both scenarios of 10.15 as modified), `::shows the totals across the top` (12.30), `::an opened holding shows its lots and price` (both of 12.31) and `::filters by account type and groups by account` (both of 12.32); keep `PositionsTable` and the Assets › Accounts tests unchanged; verify `npm --prefix ui test` passes
- [x] 10.5 Build `PerformanceScreen` (round 7) with its story, row and tests in `ui/src/screens/PerformanceScreen.test.tsx`: `::shows the figures for the period and accounts chosen` (both scenarios of 12.33), `::charts each account against the S&P 500` (both of 12.34), `::splits the change in value on one line` (12.35) and `::lists each account against the S&P 500` (12.36), plus the accounts named by the 12.18 check; verify they pass
- [x] 10.6 Build `TradesScreen` (round 7) with its story, row and tests in `ui/src/screens/TradesScreen.test.tsx`: `::shows the figures for the trades chosen` (both scenarios of 12.37, and the count of trades without a cost of 12.22), `::draws each trade as a dot` (12.38), `::shows taxes, lots soon long term and groups` (both of 12.39) and `::lists each trade sold` (12.40); verify they pass
- [x] 10.7 Build `AssumptionsScreen` (tax rates only) and add the Retirement or Brokerage select to `AccountKindsScreen`, with stories, rows, `ui/src/screens/AssumptionsScreen.test.tsx::holds the tax rates` (both scenarios of 12.41) and `ui/src/screens/AccountKindsScreen.test.tsx::sets retirement or brokerage` (12.42); verify they pass
- [x] 10.8 Compare headless-Edge pictures of Holdings (with a row open), Performance and Trades on the demo profile, at full width and at 1,050px, with the mock-ups (round 6 A, round 7); check that no figure wraps and the trade chart fills its column. Run the keyboard check on each new view, and add "Where it shows on the screen" to `docs/investments.md`. Verify the "Keyboard focus ring" row of `docs/inspection-checklist.md` is dated and names the new views, and `uv run pytest tests/test_visual_style.py tests/test_feature_docs.py` passes

## 11. Prices from either source

- [x] 11.1 Ask Tiingo only for missing days, as revised design Decision 2 says, in `engine/household/investments/market.py` and the refresh: bonds and loans left out; trading days from `SPY`; each symbol's held days from the rebuilt history; a day covered by a price from either source; one request from the first uncovered day to the last; a symbol not known asked again after 7 days; the order. Replace `tests/test_market_prices.py::test_each_symbol_is_read_once_a_day` with `::test_only_missing_days_are_asked` (the three scenarios of 12.4) and `::test_symbols_are_not_asked_again_soon` (both of 12.43), and extend `::test_prices_are_read_for_held_symbols` to both scenarios of 12.1 as revised; update the prices part of `docs/investments.md` and `docs/connected-accounts.md`; verify the tests and `uv run pytest tests/test_refresh.py` pass with 0 requests to the real Plaid or Tiingo
- [x] 11.2 Count Tiingo requests across refreshes in the running engine (at most 45 in any 60 minutes, in memory) and say after what time the rest are read, also after a 429; update `tests/test_market_prices.py::test_requests_are_capped` to the three scenarios of 12.5 and the 429 case of `::test_a_failure_at_tiingo_leaves_the_rest`; verify they pass
- [x] 11.3 Value a holding at the newest price from either source, the market's on a tie, in `engine/household/calculations/prices.py`; extend `tests/test_investment_returns.py::test_value_on_a_day` to the four scenarios of 12.10, and update Calc 10 in `docs/calculations.md`; verify `uv run pytest tests/test_investment_returns.py tests/test_investments_api.py tests/test_demo_profile.py tests/test_calculations_doc.py` passes
- [x] 11.4 Make every refresh ask Plaid for the 730 days of investment activity before today in `engine/household/connections/refresh.py` (design Decision 5, requirement 10.17), dropping the 30-day overlap and the newest-item lookup; replace the window assertions in `tests/test_refresh.py::test_refresh_reads_every_connection` and add `::test_every_refresh_reads_two_years_of_activity` (both scenarios of 10.17); update the investment activity paragraph of `docs/connected-accounts.md` and the activity row of `docs/investments.md`; verify `uv run pytest tests/test_refresh.py tests/test_requirements.py tests/test_feature_docs.py` passes with 0 requests to the real Plaid
- [x] 11.5 Value a bond on days before the broker's first price for it at that first price, in `engine/household/calculations/prices.py` (`PriceBook` learns which securities are `fixed income`), and nothing else that way; extend `tests/test_investment_returns.py::test_value_on_a_day` to the fifth scenario of 12.10, and update Calc 10 in `docs/calculations.md`; verify `uv run pytest tests/test_investment_returns.py tests/test_investments_api.py tests/test_demo_profile.py tests/test_calculations_doc.py` passes
- [x] 11.6 Wait 7 days before asking again for a symbol whose missing days Tiingo had no prices for, in `engine/household/investments/market.py` (design Decision 2); add the two new scenarios of 12.43 to `tests/test_market_prices.py::test_symbols_are_not_asked_again_soon`, with a Tiingo stand-in whose prices for a symbol can end on a day; update `docs/investments.md`; verify `uv run pytest tests/test_market_prices.py tests/test_requirements.py tests/test_feature_docs.py` passes

## 12. Integration

- [x] 12.1 Extend `tests/test_window_e2e.py` so a real start and sign-in to the demo profile opens Investments › Holdings, Performance and Trades, and assert the start made no outside connection; verify `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1` passes with none skipped
- [x] 12.2 After section 11, run `uv run ruff check`, `npm --prefix ui test`, `npm --prefix ui run build`, `npm --prefix ui run build-storybook`, `cargo fmt --check`, `cargo clippy` with warnings as errors, `cargo test`, `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1`, and `pre-commit run --all-files`; verify all exit 0, including the named-test-exists check for every requirement of this change
- [x] 12.3 Confirm the change's boundaries. Verify each by its output:
  - no file in the change holds a real account name, symbol, amount or quantity from the owner's profile;
  - the test run sent 0 requests to Plaid or Tiingo;
  - the owner's Plaid entries in Credential Manager are as they were;
  - `git status` lists no data file.
- [ ] 12.4 Demonstrate with the owner on the real profile and the branch's build:
  - the owner makes a free Tiingo account and adds the key with `tools/set_tiingo_key.py`;
  - the profile upgrades to layout 4 after a safety copy;
  - a refresh reads prices;
  - the owner opens Holdings (one row opened), Performance and Trades, sets one account's type and one tax rate, and refreshes to see both kept;
  - with section 11 built, two refreshes an hour apart read every symbol Tiingo knows, and a third refresh the next trading day sends only the requests for missing days.

  Add the row "Investments on real data" to `docs/inspection-checklist.md` with the date and counts only: symbols priced, symbols not known to Tiingo, requests sent by the third refresh, accounts with values for the full 2 years, and accounts named by the 12.18 check. Verify the row is present.
- [ ] 12.5 Run `openspec validate frame-investments --strict`, push the branch and open the pull request; verify the CI run is green and record it in the "CI run on pull request" and "CI secret scan" rows of `docs/inspection-checklist.md`

## Workflow follow-up

- Archive the change once the pull request is merged, adding its requirements to the main specs.
- Then run the explore and propose steps for change 2b (Assets and Projections), whose Settings › Assumptions adds the market and income assumptions beside the tax rates.
