# investment-returns Specification

## Purpose

Works out what each investment account held and was worth on each past day, which money was
put in or taken out, and from those the time-weighted return of an account or a group of
accounts, set against the S&P 500.

## Requirements

### Requirement: 12.8 Each investment account is Retirement or Brokerage
The app SHALL count an investment account as Retirement when its reported subtype is one of the tax-sheltered subtypes listed in `docs/investments.md` and as Brokerage otherwise, unless the owner has chosen one, which later refreshes keep.

**Rationale:** Trades in a retirement account are not taxed when sold, so the two are told apart everywhere.
**Traces to:** 12, 10.10
**Verified by:** Test: `tests/test_investment_returns.py::test_retirement_or_brokerage`

#### Scenario: Reported subtypes
- **WHEN** three investment accounts are reported with the subtypes `ira`, `401k` and `brokerage`
- **THEN** the first two count as Retirement and the third as Brokerage

#### Scenario: The owner's choice is kept
- **WHEN** the owner sets an account reported as `brokerage` to Retirement and the profile is refreshed
- **THEN** the account still counts as Retirement

### Requirement: 12.9 Past holdings are worked back from the positions recorded
The app SHALL take an account's quantity of a security on a past day from the nearest later day with recorded positions, less the shares that came into the account and plus the shares that left it after the past day, up to and including that later day.

**Rationale:** Plaid gives only today's positions, but 24 months of the activity that led to them.
**Traces to:** 12, 10.8
**Verified by:** Test: `tests/test_investment_returns.py::test_past_holdings`

#### Scenario: A buy and a sale
- **WHEN** 150 `AAPL` are recorded on 2026-12-13, 20 were bought on 2026-09-09 and 10 sold on 2026-06-01
- **THEN** the account held 130 `AAPL` on 2026-08-01 and 140 on 2026-05-01

#### Scenario: A security sold in full
- **WHEN** an account sold its last 40 `NFBND` on 2025-10-02 and holds none now
- **THEN** it held 40 `NFBND` on 2025-10-01 and 0 from 2025-10-02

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

### Requirement: 12.11 Cash in an account is worked back from its activity
The app SHALL take an account's cash on a past day as its cash-like holdings on the nearest later day with recorded positions, less the cash effect of each activity after the past day, up to and including that later day.

**Traces to:** 12, 12.9
**Verified by:** Test: `tests/test_investment_returns.py::test_past_cash`

#### Scenario: A dividend and a buy
- **WHEN** an account holds 1,000.00 USD in cash on 2026-12-13, received a 50.00 USD dividend on 2026-12-01 and paid 300.00 USD for shares on 2026-11-20
- **THEN** its cash on 2026-11-15 was 1,250.00 USD

### Requirement: 12.12 Money put in or taken out is not a gain
The app SHALL count as money put in or taken out only contributions, deposits, withdrawals and transfers into or out of an account, with shares transferred valued at that day's price; dividends, interest and fees are part of the return.

**Rationale:** Saving more money is not the same as the investments doing well.
**Traces to:** 12
**Verified by:** Test: `tests/test_investment_returns.py::test_money_put_in`

#### Scenario: A contribution and a dividend
- **WHEN** an account receives a 500.00 USD contribution and a 40.00 USD dividend in a period
- **THEN** money put in is 500.00 USD and the dividend counts towards the gain

#### Scenario: Shares moved in from another broker
- **WHEN** 10 `AAPL` are transferred into an account on a day when the close is 180.00
- **THEN** 1,800.00 USD counts as money put in that day

### Requirement: 12.13 Investment periods end today
The app SHALL offer the periods 3M, 6M, YTD, 1Y and 2Y, each running from the close of its start day through today: the same day 3, 6, 12 or 24 months back, or the last day of that month when it is shorter, and for YTD the last day of the previous year.

**Traces to:** 12
**Verified by:** Test: `tests/test_investment_returns.py::test_periods`

#### Scenario: On 13 December 2026
- **WHEN** today is 2026-12-13
- **THEN** 3M starts on 2026-09-13, 6M on 2026-06-13, YTD on 2025-12-31, 1Y on 2025-12-13 and 2Y on 2024-12-13

#### Scenario: A shorter month
- **WHEN** today is 2027-05-31 and the owner chooses 3M
- **THEN** the period starts on 2027-02-28

### Requirement: 12.14 Returns are time-weighted
The app SHALL take the return of an account, or of a group of accounts from their summed values and money put in, as the product over each day of the period of (value at the day's end less money put in that day) over the previous day's value, less 1.

**Rationale:** A time-weighted return is how funds report theirs, and it is not moved by when money was added.
**Traces to:** 12, 12.12
**Verified by:** Test: `tests/test_investment_returns.py::test_time_weighted_return`

#### Scenario: Money put in on the second day
- **WHEN** an account is worth 10,000.00 USD at the start, 11,000.00 after day 1 and 16,500.00 after day 2, with 5,000.00 put in on day 2
- **THEN** its return over the two days is 15.0%

#### Scenario: An account younger than the period
- **WHEN** the owner chooses 2Y and an account's first value is on 2025-08-04
- **THEN** its return runs from 2025-08-04 and is shown as "since 4 Aug 2025"

### Requirement: 12.15 The S&P 500's return includes its dividends
The app SHALL take the S&P 500's return over a period as the adjusted close of `SPY` on the period's last day over its adjusted close on the start day, less 1, each the latest on or before that day.

**Rationale:** The adjusted close counts dividends as reinvested, which is what the owner's accounts do.
**Traces to:** 12, 12.7
**Verified by:** Test: `tests/test_investment_returns.py::test_market_return`

#### Scenario: Two years
- **WHEN** `SPY`'s adjusted close is 400.00 on 2024-12-13 and 493.60 on 2026-12-11, the last close before Sunday 2026-12-13
- **THEN** the S&P 500's 2Y return on 2026-12-13 is 23.4%

### Requirement: 12.16 Against the S&P 500 is a difference in points
The app SHALL show an account's return against the S&P 500 as its return less the S&P 500's over the same days, in percentage points to 1 decimal place.

**Traces to:** 12, 12.14, 12.15
**Verified by:** Test: `tests/test_investment_returns.py::test_against_the_market`

#### Scenario: Behind the market
- **WHEN** an account returned 19.8% and the S&P 500 23.4% over the same days
- **THEN** the account is shown at −3.6 points against the S&P 500

### Requirement: 12.17 A change in value is split into its parts
The app SHALL split the change in value over a period into money put in (less taken out), dividends, and price changes, taken as the change in value less the other two, so that the start value and the three parts add up exactly to the end value.

**Traces to:** 12, 4
**Verified by:** Test: `tests/test_investment_returns.py::test_change_in_value`

#### Scenario: Two years
- **WHEN** the accounts were worth 200,000.00 USD at the start and 262,000.00 at the end, with 24,000.00 put in and 6,000.00 of dividends
- **THEN** price changes are 32,000.00 USD and the gain is 38,000.00 USD

### Requirement: 12.18 A rebuilt value far from the balance is named
The app SHALL name each account whose rebuilt value on a day with a recorded balance differs from that balance by more than 1%.

**Rationale:** Missing activity would make past values wrong; the owner is told rather than shown a false figure.
**Traces to:** 12, 4
**Verified by:** Test: `tests/test_investment_returns.py::test_rebuilt_value_is_checked`

#### Scenario: Missing activity
- **WHEN** a recorded balance is 50,000.00 USD and the rebuilt value for that day is 48,000.00 USD
- **THEN** the account is named with the day and both figures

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

### Requirement: 12.45 A broker's price is a price per unit held
The app SHALL turn each broker price into a price per unit held, multiplying it by the broker's value over quantity times price on its latest refresh, rounded to a power of 10, or by 0.01 for a bond and 1 otherwise when no value is given.

**Rationale:** Brokers quote a bond per 100 of its face value.
**Traces to:** 12, 12.10, 4
**Verified by:** Test: `tests/test_investment_returns.py::test_price_per_unit`

#### Scenario: A bond quoted per 100
- **WHEN** an account holds a bond of 10,000 face value, which the broker prices at 98.40 and values at 9,840.00 USD
- **THEN** the bond is worth 9,840.00 USD on that day, and 9,800.00 USD on a day when the broker's price was 98.00

#### Scenario: A share
- **WHEN** the broker prices 10 shares at 190.10 and values them at 1,901.00 USD
- **THEN** the price per unit is 190.10

### Requirement: 12.46 A holding far from the broker's value is named
The app SHALL name each holding whose value on a refresh day, at the app's price, differs from the broker's value for that day by more than 10%.

**Rationale:** A wrong price or unit shows at once; a day's market move stays well under 10%.
**Traces to:** 12, 4
**Verified by:** Test: `tests/test_investment_returns.py::test_holding_far_from_the_broker_is_named`

#### Scenario: A holding valued 100 times too high
- **WHEN** on 2026-12-13 the app values a holding at 984,000.00 USD and the broker at 9,840.00 USD
- **THEN** the account and the holding are named with the day and both figures

#### Scenario: A close later in the day
- **WHEN** the app values a holding at 1,900.50 USD from the day's close and the broker at 1,912.00 USD from earlier that day
- **THEN** nothing is named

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
