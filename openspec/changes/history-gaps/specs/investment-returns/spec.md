## MODIFIED Requirements

### Requirement: 12.10 A day's value uses the newest price
The app SHALL value a holding on a day at its quantity times the newest price dated on or before that day, from Tiingo or the broker, using Tiingo's close when both have that date, and a holding with no earlier price at its first known price, as an estimate unless it is a bond, rounded half to even to the nearest cent.

**Rationale:** The broker's price can be newer than the last close held. With no earlier price, the first known one is a better guess than leaving the whole account flat (#83). A bond's price changes little, so its first price counts as known (owner, 2026-12-18).
**Traces to:** 12, 12.7, 4
**Verified by:** Test: `tests/test_investment_returns.py::test_value_on_a_day`

#### Scenario: A Saturday
- **WHEN** an account holds 10 `AAPL` and the latest close on or before Saturday 2026-12-12 is 189.98, on Friday 2026-12-11
- **THEN** the holding is worth 1,899.80 USD on 2026-12-12

#### Scenario: A fund with no market price
- **WHEN** a fund has no market price and the broker priced it at 41.2537 on the last refresh before the day
- **THEN** 100 shares of it are worth 4,125.37 USD on that day

#### Scenario: The broker's price is newer
- **WHEN** an account holds 10 `AAPL`, the latest market close is 189.98 on 2026-12-10, and a refresh priced `AAPL` at 191.20 for 2026-12-11
- **THEN** the holding is worth 1,912.00 USD on 2026-12-11

#### Scenario: Both price the same day
- **WHEN** an account holds 10 `AAPL`, the market close for 2026-12-11 is 190.05 and the broker priced it at 190.10 for 2026-12-11
- **THEN** the holding is worth 1,900.50 USD on 2026-12-11

#### Scenario: A bond priced only later
- **WHEN** an account has held 20 of the bond fund `NFBND` since before 2025-06-02, and the broker's first price for it is 98.40 on 2026-03-16
- **THEN** the holding is worth 1,968.00 USD on 2025-06-02, and that day's value is not an estimate

#### Scenario: A fund priced only later
- **WHEN** an account has held 50 of the fund `NFIDX` since before 2025-01-02, with no market price, and its first price is 30.00 from a buy on 2025-12-15
- **THEN** the holding is worth 1,500.00 USD on 2025-06-02, that day's account value is an estimate, and from 2025-12-15 it is not

### Requirement: 12.44 The broker's prices come from positions and trades only
The app SHALL take the broker's prices from each refresh's positions and from buys, sells and share transfers, a trade with no price giving its amount over its shares, and from no other kind of activity.

**Rationale:** The price on a dividend or interest entry is the payment per share, not the security's price. Some brokers send a buy with its shares and amount but no price (#83).
**Traces to:** 12, 12.10
**Verified by:** Test: `tests/test_investment_returns.py::test_broker_prices_come_from_trades`

#### Scenario: A dividend on a fund with no market price
- **WHEN** a fund with no market price was priced at 41.25 by a refresh on 2026-11-20 and paid a dividend of 0.25 a share on 2026-11-30
- **THEN** 100 shares of it are worth 4,125.00 USD on 2026-12-01

#### Scenario: A buy with no price
- **WHEN** a buy of 12.5 shares of a fund with no market price, for 375.00 USD, gives no price, on 2026-11-13
- **THEN** the fund's price on 2026-11-13 is 30.00

## ADDED Requirements

### Requirement: 12.50 An item with no holding named belongs to the only holding
When an account's refreshes have only ever listed one holding besides cash, the app SHALL count each of its activity items that carries shares but names no holding as an item of that holding.

**Rationale:** Plaid sent the owner's monthly fund buys with no holding named, so the history ignored them and the account was drawn flat for 2 years (#83).
**Traces to:** 12, 12.9
**Verified by:** Test: `tests/test_investment_returns.py::test_items_with_no_holding_belong_to_the_only_holding`

#### Scenario: A 401(k) with one fund
- **WHEN** an account's refreshes list only the fund `NFIDX` besides cash, and 24 contributions each carry shares and an amount but name no holding
- **THEN** the 24 contributions are counted as buys of `NFIDX`, its past shares are worked back from them, and their amounts are money put in

#### Scenario: Two holdings
- **WHEN** an account's refreshes have listed two holdings besides cash and an item names no holding
- **THEN** the item is given to neither holding, as before

#### Scenario: No shares
- **WHEN** an item that names no holding carries no shares, such as a cash deposit
- **THEN** it is counted as cash, as before

### Requirement: 12.51 Shares that come with a deposit are put in
The app SHALL count shares carried by a deposit or contribution entry as shares put into the account, worth the entry's amount, not as cash.

**Rationale:** An employer's monthly match can arrive as fund shares on a deposit entry; counting it as cash would make cash that was never held (#83).
**Traces to:** 12, 12.12
**Verified by:** Test: `tests/test_investment_returns.py::test_shares_with_a_deposit_are_put_in`

#### Scenario: A match in fund shares
- **WHEN** a deposit of 150.00 USD on 2026-11-30 carries 5 shares of the account's only fund
- **THEN** the account holds 5 more shares of the fund from 2026-11-30, its cash does not change, and 150.00 USD is money put in that day

### Requirement: 12.52 Past shares never go below zero
The app SHALL hold no fewer than 0 shares of a security on any past day, and name each account and holding with the latest day on which working back from a refresh would have given fewer.

**Rationale:** A sale the broker never sent made working back give negative shares, which pulled the line down (#83). The money from that sale is already in today's cash.
**Traces to:** 12, 12.9, 12.18
**Verified by:** Test: `tests/test_investment_returns.py::test_past_shares_never_go_below_zero`

#### Scenario: A sale never sent
- **WHEN** an account holds no `NFSTK` today, bought 30 on 2026-03-02 and 20 on 2026-06-01, and no sale was sent
- **THEN** it holds 0 `NFSTK` on every day, and the account and `NFSTK` are named with 31 May 2026, the latest day it would have held fewer than 0

### Requirement: 12.53 A stock is not held before it is listed
The app SHALL hold none of a security on days before the market's first price for it, when that first price comes more than 7 days after the market's first price of the benchmark.

**Rationale:** A spin-off or a new listing arrives with no item saying so, and working back counted it as held before it existed (#83).
**Traces to:** 12, 12.9, 12.5
**Verified by:** Test: `tests/test_investment_returns.py::test_a_stock_is_not_held_before_it_is_listed`

#### Scenario: A spin-off
- **WHEN** the market's prices of `NFSPN` begin on 2025-06-02, the benchmark's on 2024-12-16, and the account sold its 40 `NFSPN` on 2026-01-15 with no item bringing them in
- **THEN** the account holds 0 `NFSPN` before 2025-06-02 and 40 from 2025-06-02 until the sale, and nothing is named

#### Scenario: Prices from the first day asked
- **WHEN** the market's prices of `AAPL` begin on 2024-12-16, the same day as the benchmark's
- **THEN** shares of `AAPL` worked back to earlier days are held as before

### Requirement: 12.54 Returns use no estimate
The app SHALL work out returns and gains only from days whose every account value is known, never from a value at a first known price used as an estimate.

**Rationale:** A price carried back stays flat and would show no gain or loss where there was one.
**Traces to:** 12, 12.10
**Verified by:** Test: `tests/test_investment_returns.py::test_returns_use_no_estimate`

#### Scenario: A fund priced only later
- **WHEN** an account's values are estimates before 2025-12-15
- **THEN** its returns over 2 years start on 2025-12-15, the first day its value is known
