# trades-and-taxes Specification

## Purpose

Turns investment activity into lots and trades: which shares each sale used, what each trade
gained and for how long it was held, and an estimate of the tax due on Brokerage trades.

## Requirements

### Requirement: 12.19 Shares sold are matched to the first bought
The app SHALL match the shares of each sale to the earliest open lots of the same security in the same account, splitting a lot's cost and a sale's proceeds by number of shares, rounded half to even to the cent, with the last part taking the remainder.

**Rationale:** First in, first out is the rule brokers use when the owner has named no lots.
**Traces to:** 12, 4
**Verified by:** Test: `tests/test_trades.py::test_first_in_first_out`

#### Scenario: A sale that spans two lots
- **WHEN** an account bought 10 shares for 1,000.00 USD on 2025-01-10 and 10 for 1,500.00 USD on 2025-06-01, and sold 15 for 2,100.00 USD on 2026-02-01
- **THEN** there are 2 trades: 10 shares costing 1,000.00 sold for 1,400.00, and 5 costing 750.00 sold for 700.00, and the second lot keeps 5 shares costing 750.00

### Requirement: 12.20 Lots come from every share that enters an account
The app SHALL open a lot for each buy, each reinvested dividend and each transfer of shares into an account, with its date, its number of shares and its cost, where the cost of shares transferred in is not given.

**Rationale:** Shares moved from another broker keep a cost that Plaid does not report; a guessed cost would give a false gain.
**Traces to:** 12, 10.9
**Verified by:** Test: `tests/test_trades.py::test_lots`

#### Scenario: A reinvested dividend
- **WHEN** a 42.10 USD dividend buys 0.231 shares on 2026-03-15
- **THEN** a lot of 0.231 shares costing 42.10 USD, dated 2026-03-15, is opened

#### Scenario: Shares moved in
- **WHEN** 10 `AAPL` are transferred into an account
- **THEN** a lot of 10 shares is opened with its cost not given

### Requirement: 12.21 Holdings from before the history are one lot
The app SHALL hold the shares an account had before its earliest activity as one lot dated "before" that day, costing the broker's cost basis less the cost of the later lots still open, or not given when either cost is not given.

**Rationale:** Plaid's history reaches back 24 months; older shares are known only by the broker's total cost.
**Traces to:** 12, 12.9
**Verified by:** Test: `tests/test_trades.py::test_before_lot`

#### Scenario: Shares held from before
- **WHEN** an account holds 150 `AAPL` with a broker's cost basis of 24,300.00 USD, its earliest activity is on 2024-12-16, and 20 shares bought since cost 4,308.00 USD
- **THEN** it holds a lot of 130 shares "before 16 Dec 2024" costing 19,992.00 USD

#### Scenario: Sold in full before today
- **WHEN** the shares held before the history were all sold before the latest positions were recorded
- **THEN** each trade from that lot shows its cost and gain as not given

### Requirement: 12.22 Trades and lots without a cost are left out of totals
The app SHALL leave a trade or a lot whose cost is not given out of every gain total and the tax estimate, and show how many were left out.

**Traces to:** 12, 10.9, 4
**Verified by:** Test: `tests/test_trades.py::test_unknown_cost_is_left_out`

#### Scenario: One trade without a cost
- **WHEN** 12 trades were sold in 2026 and 1 has no cost
- **THEN** the gain from trades and the 2026 tax estimate count 11 trades, and "1 trade without a cost" is shown

### Requirement: 12.23 A lot held more than a year is long term
The app SHALL count shares sold as long term when the sale date is after the date one year after the buy date, taking 28 February for a buy on 29 February, and as short term otherwise.

**Rationale:** This is the holding period the tax authority uses.
**Traces to:** 12
**Verified by:** Test: `tests/test_trades.py::test_long_or_short_term`

#### Scenario: One day apart
- **WHEN** shares bought on 2025-03-10 are sold on 2026-03-10 and on 2026-03-11
- **THEN** the first sale is short term and the second long term

#### Scenario: Bought on 29 February
- **WHEN** shares bought on 2024-02-29 are sold on 2025-02-28 and on 2025-03-01
- **THEN** the first sale is short term and the second long term

### Requirement: 12.24 A sale from the "before" lot counts as short term unless sure
The app SHALL count a sale from a "before" lot as long term when it comes more than 365 days after the lot's date, and otherwise show its term as not known and count it as short term.

**Rationale:** Counting an unknown term as short term gives the higher, safer tax estimate.
**Traces to:** 12, 12.21, 12.23
**Verified by:** Test: `tests/test_trades.py::test_before_lot_term`

#### Scenario: Soon after the history begins
- **WHEN** a "before 16 Dec 2024" lot is sold from on 2025-05-01 and on 2026-01-05
- **THEN** the first sale's term is "not known" and counted as short term, and the second is long term

### Requirement: 12.25 Each trade has a return and a time held
The app SHALL give each trade a gain of its proceeds less its cost, a return of that gain over its cost, and a time held of the days from buy to sale.

**Traces to:** 12, 4
**Verified by:** Test: `tests/test_trades.py::test_trade_figures`

#### Scenario: A trade
- **WHEN** 5 shares costing 750.00 USD on 2025-06-01 are sold for 700.00 USD on 2026-02-01
- **THEN** the gain is −50.00 USD, the return −6.7% and the time held 245 days

### Requirement: 12.26 The tax on Brokerage trades is estimated for each year
The app SHALL estimate a year's tax on Brokerage trades after netting short- and long-term gains against losses of the other term: the short-term net gain times the income rate plus the state rate, plus the long-term net gain times the long-term rate plus the state rate.

**Rationale:** The owner wants to know what the year's trades are likely to cost in tax; wash sales and dividends are left out.
**Traces to:** 12, 4
**Verified by:** Test: `tests/test_taxes.py::test_tax_on_trades`

#### Scenario: Two gains
- **WHEN** 2026's Brokerage trades gained 1,000.00 USD short term and 2,000.00 USD long term, at rates of 22%, 15% and 5% state
- **THEN** the estimated tax for 2026 is 670.00 USD

#### Scenario: A short-term loss and a long-term gain
- **WHEN** a year's Brokerage trades lost 500.00 USD short term and gained 2,000.00 USD long term, at the same rates
- **THEN** 1,500.00 USD is taxed as long term and the estimated tax is 300.00 USD

#### Scenario: Retirement trades
- **WHEN** a Retirement account's trades gained 5,000.00 USD in a year
- **THEN** they add 0.00 USD to that year's estimated tax and show "no tax" as their term

### Requirement: 12.27 A net loss lowers income and the rest carries forward
The app SHALL take a year's net loss on Brokerage trades off income up to 3,000.00 USD, shown as tax saved at the income rate plus the state rate, and carry the rest to the next year, using short-term losses first.

**Rationale:** This is how the tax authority treats a net capital loss.
**Traces to:** 12, 12.26
**Verified by:** Test: `tests/test_taxes.py::test_net_loss`

#### Scenario: A loss larger than 3,000
- **WHEN** 2025's Brokerage trades lost 3,500.00 USD short term, 2026's gained 1,000.00 USD short term, at 22% and 5% state
- **THEN** 2025 shows 810.00 USD of tax saved, and 2026's estimated tax is 135.00 USD on the 500.00 USD left after the 500.00 USD carried forward

### Requirement: 12.28 Lots that become long term soon are listed
The app SHALL list each open Brokerage lot with a gain that becomes long term within the next 90 days, with that day, its gain at the latest price, and the tax on the gain if sold today and if sold on that day.

**Rationale:** Waiting a few weeks can lower the tax on a sale.
**Traces to:** 12, 12.23, 12.26
**Verified by:** Test: `tests/test_taxes.py::test_long_term_soon`

#### Scenario: A lot 53 days from long term
- **WHEN** today is 2026-12-13 and 10 `MSFT` bought on 2026-02-03 for 4,100.00 USD are worth 4,521.00 USD, at 22%, 15% and 5% state
- **THEN** the lot is listed as long term from 4 Feb 2027 with a gain of 421.00 USD, 113.67 USD of tax now and 84.20 USD then
