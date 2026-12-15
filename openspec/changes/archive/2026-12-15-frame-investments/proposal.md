# Proposal

## Why

The app shows each investment account's positions but cannot say how the investments are
doing: how the whole portfolio and each account have performed, against the market, how
each holding stands across accounts, and how each trade turned out. The owner put this as
three stories on 2026-12-13:

1. See how all the investment accounts have performed over time: as a whole, by type
   (retirement, brokerage) and one by one.
2. Keep track of each position across every account. For example, Apple held in both the
   brokerage and a retirement account: the money in it, its lots and its gain or loss, rolled
   into one row beside every other holding.
3. Look at how trades performed, filtered by account type and by long or short term: when
   each was bought and sold, its gain or loss and its size, with some figures on trading
   overall.

The views were chosen over rounds 4 to 7 of the frame mock-ups
(https://claude.ai/artifact/VFXvoACL9rKNpVuYQ1u4pa). Holdings is round 6 A. Performance
and Trades are round 7.

This is change 2a of the whole frame. Change 2b will cover Assets and Projections.

## What Changes

- **Daily market prices.** The broker's prices from each refresh value today's holdings.
  The app fills the days a holding has no price with end-of-day prices from Tiingo, a free
  service, and reads 2 years for a symbol seen for the first time. It also reads an S&P 500
  index fund, with its dividends counted, to compare against.
  - Only symbols and dates are sent. No account, amount or quantity is sent.
  - This is the app's second outside host. Its key is kept in Windows Credential Manager
    beside Plaid's.
- **Past holdings are rebuilt.** Plaid gives today's positions and up to 24 months of
  activity. The app works back from today's positions through the activity, then prices
  each day.
  - Holdings from before that history become one "before <date>" lot, at the broker's cost.
- **Retirement or Brokerage.** Each investment account counts as one or the other.
  - The type is taken from the account kind the institution reports.
  - The owner can change it in Settings › Account kinds.
  - Only Brokerage trades are taxed.
- **Investments › Holdings** (replaces the list by account). Holdings are rolled up by
  symbol across every account.
  - **Opening a row** shows:
    - the average price paid;
    - the gain, split into short term, long term and no tax;
    - a 24-month price chart, with each buy marked and a line at the average cost;
    - the lots, grouped by account.
  - **Controls:** a filter (All, Retirement, Brokerage) and a switch between By holding and
    By account.
- **Investments › Performance.**
  - **Choices:** a period (3M, 6M, YTD, 1Y, 2Y) and which accounts to show.
  - **Figures:** Value, Gain, Return, the S&P 500, and Dividends.
  - **Chart:** each account's return, with the S&P 500 dashed. A switch shows Value
    instead.
  - **Breakdown:** one line of start value, plus money put in, plus dividends, plus price
    changes, equalling now, over a thin bar in proportion.
  - **By account table**, grouped Retirement and Brokerage. Its columns are Value, Value 2
    years ago, Put in, Gain, Return over 1 and 2 years, Against S&P 500 (in percentage
    points) and Share. A row gives the S&P 500's own return for comparison.
  - **Returns are time-weighted,** so money put in or taken out does not count as a gain.
- **Investments › Trades.**
  - **Filters:** account type, term, and the year sold.
  - **Five figures across the top:** gain from trades, number sold with a gain, average
    gain and average loss, average time held, and taxable gain.
  - **Chart:** a dot for each trade, days held against return, sized by the amount paid and
    coloured by account type, with a line at one year.
  - **Beside the chart:**
    - **Taxes on trades,** estimated: Brokerage only, per year sold, with losses netted
      against gains and up to $3,000 of net loss taken off income.
    - **Long term soon:** Brokerage lots that become long term within 90 days, with the tax
      if sold now and the tax if sold after that day.
    - **By group:** short term, long term, Brokerage and Retirement.
  - **Trades sold list:** shares sold are matched to the first ones bought.
- **Investments › Activity goes away.** Money put in and dividends now show in Performance.
- **Settings › Assumptions** is a new view. In this change it holds only the tax rates:
  - income and short-term gains, 22%;
  - long-term gains, 15%;
  - state, 5%.
- **Read-only stays true.** Tiingo is read with GET requests only, and no POST address is
  added. Account types and tax rates are notes in the owner's profile.

Not in this change: Assets (Net worth, Debts), Projections, real-estate settings and the home
value service.

## Capabilities

### New Capabilities

- `market-prices`: reading daily prices from Tiingo:
  - what is sent and when;
  - the key;
  - where prices are kept;
  - what happens when a symbol or the service fails.
- `investment-returns`: the past value of each account:
  - Retirement or Brokerage;
  - the rebuilt holdings and their daily value;
  - money put in and taken out;
  - time-weighted returns;
  - the S&P 500 comparison;
  - the breakdown of a change in value.
- `trades-and-taxes`: the lots and trades, and the tax estimate:
  - lots, and the first-in, first-out matching;
  - the "before" lot;
  - short and long term;
  - the estimated tax on trades, with loss netting and carry-forward;
  - lots that become long term soon.
- `investments`: the Holdings, Performance and Trades views, and the tax rates in Settings
  › Assumptions.

### Modified Capabilities

- `needs`: a new top-level need, 12: how the investments are doing.
- `connected-accounts`: requirement 10.15 (the holdings view) now lists holdings rolled up
  by symbol across accounts. A new requirement, 10.17: every refresh reads 2 years of
  investment activity, so activity Plaid adds late is read.
- `data-privacy`: requirement 2.6, the allow list, now holds 2 hosts: Plaid's and Tiingo's.
- `visual-style`: requirement 7.19's example of a view not built yet moves from Investments
  › Performance to Assets › Net worth.

## Impact

- **Engine:**
  - **Data source and prices.**
    - A new data source, `engine/household/sources/tiingo.py`.
    - `api.tiingo.com` is added to `allowed_hosts.py`, with its reason.
    - A new secret, `tiingo-key`. The owner adds it with a small tool that asks for it
      without showing it. The app itself only reads it.
  - **Layout step.** A new profile layout step, `004_investments.sql`, holding:
    - prices;
    - when each symbol was last read;
    - each account's Retirement or Brokerage choice;
    - the tax rates.
  - **Calculations.** New modules in `engine/household/calculations/`, with Calc sections
    10 to 14.
  - **Package and requests.**
    - A new `engine/household/investments/` package.
    - New read requests, and two local-record requests: the account type and the tax rates.
  - **Refresh.** `connections/refresh.py` reads prices after Plaid.
- **Screen:**
  - **New screens:** `HoldingsScreen` (rewritten), `PerformanceScreen`, `TradesScreen` and
    `AssumptionsScreen`.
  - **New charts:** a return chart, a price chart with buys marked, and a trade dot chart.
  - **Account kinds** gains the Retirement or Brokerage choice.
  - **Menu:** Activity is removed and Trades added to Investments; Assumptions is added to
    Settings.
- **Demo profile:**
  - gains a brokerage account with sales: short and long term, gains and losses, across
    2025 and 2026;
  - gains one symbol held in both accounts;
  - gains invented daily prices, including the S&P 500 fund, so that it never contacts
    Tiingo.
- **Documents:**
  - `docs/investments.md` is new and registered.
  - `docs/calculations.md` gains Calc 10 to 14.
  - These are updated: `docs/privacy.md`, `docs/read-only.md`,
    `docs/connected-accounts.md`, `docs/local-api.md`, `docs/screen-map.md`,
    `docs/style-guide.md` and `docs/profiles.md`.
- **Cost:** none. Tiingo's free tier allows 50 requests an hour and 1,000 a day. A refresh
  uses one request for each symbol with a missing day, at most 45 in any hour.
- **Before this can merge:** pull request 12, which archives frame-cash-flow, must merge
  first. This branch is built on it.
