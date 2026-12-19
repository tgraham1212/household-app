# market-prices Specification

## Purpose

Reads end-of-day market prices from Tiingo for the trading days that the broker's own prices
leave uncovered, and for the S&P 500, so that past values, returns and the comparison with
the market can be worked out.

## Requirements

### Requirement: 12.1 Daily prices are read for every symbol held
A refresh SHALL read 2 years of daily prices from Tiingo for `SPY` and for each symbol never read before that was ever held in an investment account, leaving out cash, bonds, loans, options, coins and securities with no symbol.

**Rationale:** Past values need every holding's price, including holdings sold since.
**Traces to:** 12, 10
**Verified by:** Test: `tests/test_market_prices.py::test_prices_are_read_for_held_symbols`

#### Scenario: First refresh with prices
- **WHEN** on 2026-12-13 a profile that holds `AAPL`, and sold all of `NFBND` in 2025, is refreshed for the first time
- **THEN** prices are read for `AAPL`, `NFBND` and `SPY`, each from 2024-12-13 to 2026-12-13

#### Scenario: Cash, a bond and a security without a symbol
- **WHEN** an account holds a cash-like security, a bond and a security with no symbol
- **THEN** no price is asked for any of them

### Requirement: 12.2 Only symbols and dates are sent to Tiingo
Each request to Tiingo SHALL carry only a symbol, a range of dates and the app's key.

**Rationale:** Tiingo learns which symbols are held, and nothing about the accounts, quantities or amounts.
**Traces to:** 12, 2
**Verified by:** Test: `tests/test_market_prices.py::test_only_symbols_and_dates_are_sent`

#### Scenario: The requests of a refresh are inspected
- **WHEN** every request sent to Tiingo during a refresh is recorded
- **THEN** each is a GET to `https://api.tiingo.com/tiingo/daily/<symbol>/prices` with a start date and an end date, the key is in a header, and no account name, quantity or amount appears in any of them

### Requirement: 12.3 Tiingo is contacted only when the owner asks
The app SHALL send requests to Tiingo only while carrying out a refresh of a profile with 1 or more connections that the owner asked for, or that the owner's signing in or unlocking started (10.30).

**Rationale:** The owner decides when data moves: by asking, or by opening the profile. Opening a view sends nothing.
**Traces to:** 12, 2
**Verified by:** Test: `tests/test_market_prices.py::test_tiingo_is_contacted_only_on_request`

#### Scenario: Starting, signing in and opening the views
- **WHEN** the app is started, a profile with no connections is signed in to, and Holdings, Performance and Trades are opened
- **THEN** 0 requests have been sent to Tiingo

#### Scenario: The demo profile
- **WHEN** a refresh is asked for on the demo profile, which holds 0 connections
- **THEN** 0 requests are sent to Tiingo and the demo's invented prices are unchanged

### Requirement: 12.4 A symbol is asked for only to fill days with no price
A refresh SHALL ask Tiingo for a symbol already read only when a trading day in the last 2 years on which it was held has no price from either source, and then once, from the first such day to the last. Trading days are the days `SPY` has a price, and the weekdays after its last price.

**Rationale:** Each refresh already brings the broker's price for every holding.
**Traces to:** 12, 12.10
**Verified by:** Test: `tests/test_market_prices.py::test_only_missing_days_are_asked`

#### Scenario: Covered by the broker
- **WHEN** the profile was refreshed on each trading day from 2026-12-07 to 2026-12-11, each refresh pricing `AAPL`, `AAPL`'s Tiingo prices end on 2026-12-04, and the profile is refreshed on Saturday 2026-12-12
- **THEN** `SPY` is asked for and `AAPL` is not

#### Scenario: A gap
- **WHEN** the profile was not refreshed from 2026-12-01 to 2026-12-10, `AAPL`'s last price from either source is for 2026-11-30, and the profile is refreshed on 2026-12-11
- **THEN** `AAPL` is asked for once, from 2026-12-01 to 2026-12-11

#### Scenario: Sold and priced to its last day
- **WHEN** an account sold its last `NFBND` on 2025-10-02 and `NFBND`'s prices are held for every trading day it was held
- **THEN** `NFBND` is not asked for

### Requirement: 12.43 A symbol is not asked for again too soon
A refresh SHALL ask Tiingo for a symbol at most once a day, for `SPY` only for the days after its last price, and for a symbol Tiingo did not know, or that had no prices for missing days dated 2 or more days before it was asked, not again until 7 days later.

**Rationale:** Tiingo's free tier allows 50 requests an hour.
**Traces to:** 12, 12.4
**Verified by:** Test: `tests/test_market_prices.py::test_symbols_are_not_asked_again_soon`

#### Scenario: A second refresh on the same day
- **WHEN** a profile is refreshed twice on 2026-12-13
- **THEN** the second refresh sends 0 requests to Tiingo

#### Scenario: A symbol Tiingo did not know
- **WHEN** Tiingo answered `NFSCV` with "not found" on 2026-12-10
- **THEN** refreshes from 2026-12-11 to 2026-12-16 do not ask for `NFSCV`, and a refresh on 2026-12-17 asks for it again

#### Scenario: Missing days Tiingo has no prices for
- **WHEN** an ETF was held to 2026-11-05, Tiingo's prices for it end on 2025-04-30, and Tiingo's answer on 2026-12-10 for the days from 2025-05-01 held no prices
- **THEN** refreshes from 2026-12-11 to 2026-12-16 do not ask for it, and a refresh on 2026-12-17 asks for it again

#### Scenario: A close not yet published
- **WHEN** a refresh on the evening of 2026-12-14 asks for a fund's close of 2026-12-14 before Tiingo has it
- **THEN** a refresh on 2026-12-15 asks for it again

#### Scenario: A close asked for just after midnight
- **WHEN** a refresh at 00:30 on 2026-12-15 asks for a fund's close of 2026-12-14 before Tiingo has it
- **THEN** a refresh on 2026-12-16 asks for it again

### Requirement: 12.5 At most 45 requests to Tiingo in any hour
The app SHALL send at most 45 requests to Tiingo in any 60 minutes, counted across refreshes (symbols never read first, then `SPY`, then the oldest missing day), and say after what time a refresh reads any symbols left.

**Rationale:** Tiingo's free tier allows 50 an hour; a second refresh within the hour must not reach it.
**Traces to:** 12, 12.4
**Verified by:** Test: `tests/test_market_prices.py::test_requests_are_capped`

#### Scenario: 60 symbols to read
- **WHEN** a profile with 60 symbols and no prices yet is refreshed at 14:00
- **THEN** 45 symbols are read, the result says 15 are left and are read by a refresh after 15:00, and a refresh at 15:05 reads those 15

#### Scenario: Two refreshes 10 minutes apart
- **WHEN** a refresh at 14:00 sends 40 requests and a refresh at 14:10 has 12 symbols to ask for
- **THEN** the second refresh sends 5 requests and says the other 7 are read by a refresh after 15:00

#### Scenario: Tiingo's limit is reached anyway
- **WHEN** Tiingo answers a request at 14:20 with 429, after the app was restarted within the hour
- **THEN** no more requests are sent and the result says the rest are read by a refresh after 15:20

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
