## Purpose

Reads end-of-day market prices from Tiingo for the symbols the owner holds and for the S&P 500,
so that past values, returns and the comparison with the market can be worked out.

## ADDED Requirements

### Requirement: 12.1 Daily prices are read for every symbol held
A refresh SHALL read daily prices from Tiingo for each symbol held in an investment account at any time in the history the profile holds, and for the S&P 500 fund `SPY`, back to 2 years before today.

**Rationale:** Past values need the price of every holding on every day, including holdings sold since.
**Traces to:** 12, 10
**Verified by:** Test: `tests/test_market_prices.py::test_prices_are_read_for_held_symbols`

#### Scenario: First refresh with prices
- **WHEN** on 2026-12-13 a profile that holds `AAPL`, and sold all of `NFBND` in 2025, is refreshed for the first time
- **THEN** prices are read for `AAPL`, `NFBND` and `SPY`, each from 2024-12-13 to 2026-12-13

#### Scenario: Cash and a security without a symbol
- **WHEN** an account holds a cash-like security and a security with no symbol
- **THEN** no price is asked for either of them

### Requirement: 12.2 Only symbols and dates are sent to Tiingo
Each request to Tiingo SHALL carry only a symbol, a range of dates and the app's key.

**Rationale:** Tiingo learns which symbols are held, and nothing about the accounts, quantities or amounts.
**Traces to:** 12, 2
**Verified by:** Test: `tests/test_market_prices.py::test_only_symbols_and_dates_are_sent`

#### Scenario: The requests of a refresh are inspected
- **WHEN** every request sent to Tiingo during a refresh is recorded
- **THEN** each is a GET to `https://api.tiingo.com/tiingo/daily/<symbol>/prices` with a start date and an end date, the key is in a header, and no account name, quantity or amount appears in any of them

### Requirement: 12.3 Tiingo is contacted only when the owner asks
The app SHALL send requests to Tiingo only while carrying out a refresh that the owner asked for, of a profile with 1 or more connections.

**Rationale:** The owner decides when data moves; opening a view sends nothing.
**Traces to:** 12, 2
**Verified by:** Test: `tests/test_market_prices.py::test_tiingo_is_contacted_only_on_request`

#### Scenario: Starting, signing in and opening the views
- **WHEN** the app is started, a profile is signed in to, and Holdings, Performance and Trades are opened
- **THEN** 0 requests have been sent to Tiingo

#### Scenario: The demo profile
- **WHEN** a refresh is asked for on the demo profile, which holds 0 connections
- **THEN** 0 requests are sent to Tiingo and the demo's invented prices are unchanged

### Requirement: 12.4 Each symbol is read once a day, for the days not yet held
A refresh SHALL ask Tiingo for a symbol at most once per day, and only for the days after the last day whose price is held.

**Rationale:** Tiingo's free tier allows 50 requests an hour; asking again for prices already held wastes them.
**Traces to:** 12
**Verified by:** Test: `tests/test_market_prices.py::test_each_symbol_is_read_once_a_day`

#### Scenario: A second refresh on the same day
- **WHEN** a profile is refreshed twice on 2026-12-13
- **THEN** the second refresh sends 0 requests to Tiingo

#### Scenario: The next day
- **WHEN** the last price held for `AAPL` is for 2026-12-11 and the profile is refreshed on 2026-12-14
- **THEN** `AAPL` is asked for from 2026-12-12 to 2026-12-14

### Requirement: 12.5 A refresh sends at most 45 requests to Tiingo
A refresh SHALL send at most 45 requests to Tiingo, leaving any symbols beyond that for the next refresh.

**Rationale:** Tiingo's free tier allows 50 requests an hour; 45 leaves room for a second refresh within the hour.
**Traces to:** 12, 12.4
**Verified by:** Test: `tests/test_market_prices.py::test_requests_are_capped`

#### Scenario: 60 symbols to read
- **WHEN** a profile with 60 symbols and no prices yet is refreshed
- **THEN** 45 symbols are read, the result says 15 are left for the next refresh, and the next refresh reads those 15

### Requirement: 12.6 A failure at Tiingo leaves the rest of the refresh whole
When Tiingo refuses a symbol or cannot be reached, or no Tiingo key is held, the refresh SHALL keep the prices already held, store everything else it read, and name what was not read.

**Traces to:** 12, 10.6
**Verified by:** Test: `tests/test_market_prices.py::test_a_failure_at_tiingo_leaves_the_rest`

#### Scenario: No key on this PC
- **WHEN** a profile with 2 connections is refreshed and Credential Manager holds no `tiingo-key`
- **THEN** both connections are read as usual and the result says market prices were not read because no Tiingo key is held

#### Scenario: A symbol Tiingo does not know
- **WHEN** Tiingo answers `NFSCV` with "not found" and answers the other symbols
- **THEN** the other symbols' prices are stored and the result names `NFSCV`

#### Scenario: Tiingo cannot be reached
- **WHEN** Tiingo does not answer
- **THEN** the prices held are unchanged and the result says Tiingo could not be reached

### Requirement: 12.7 Prices are kept exactly, one record per symbol per day
The app SHALL keep 1 price record per symbol per trading day, holding the close and the close adjusted for splits and dividends, each as the exact decimal Tiingo gives.

**Traces to:** 12, 4
**Verified by:** Test: `tests/test_market_prices.py::test_prices_are_kept_exactly`

#### Scenario: A price with two decimal places
- **WHEN** Tiingo gives a close of 189.98 for `AAPL` on 2026-12-11
- **THEN** the record for `AAPL` on 2026-12-11 holds `189.98`

#### Scenario: A day read twice
- **WHEN** the price of `AAPL` for 2026-12-11 is read twice with different figures
- **THEN** 1 record is held for that day, with the later figures
