# investments Specification

## Purpose

The Investments tab's views (Holdings, Performance and Trades) and the settings they use:
the tax rates in Settings › Assumptions and each account's type in Settings › Account kinds.

## Requirements

### Requirement: 12.29 Investments has three views
The Investments section SHALL offer the views Holdings, Performance and Trades, in that order, opening on Holdings.

**Rationale:** The owner's three stories are the portfolio over time, each position, and each trade; Activity's money put in and dividends now show in Performance.
**Traces to:** 12, 7.11
**Verified by:** Test: `ui/src/App.test.tsx::investments has holdings, performance and trades`

#### Scenario: Opening Investments
- **WHEN** the owner chooses Investments in the header
- **THEN** the views row lists Holdings, Performance and Trades, Holdings is open, and no view is named Activity

### Requirement: 12.30 Holdings shows the totals across the top
The Holdings view SHALL show across the top the value of the holdings shown, their gain on what was paid, today's change from the previous close, and the largest holding with its share of the value.

**Traces to:** 12, 10.15
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::shows the totals across the top`

#### Scenario: Six holdings in three accounts
- **WHEN** the holdings shown are worth 262,140.00 USD, of which 141,472.80 USD is `NFTSX`, on 214,600.00 USD paid
- **THEN** the figures read Value 262,140.00 USD, Gain +47,540.00 USD, the change since the previous close, and Largest `NFTSX` at 54% of the total

### Requirement: 12.31 An opened holding shows its lots and its price
Opening a holding's row SHALL show its average price paid, its gain split into short term, long term and no tax, a chart of its price over 24 months with each buy marked and a line at the average price paid, and its lots grouped by account.

**Rationale:** The owner wants each position's money, lots and gain rolled into one place.
**Traces to:** 12, 12.21, 12.23
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::an opened holding shows its lots and price`

#### Scenario: Apple in two accounts
- **WHEN** the owner opens `AAPL`, held in a Brokerage account and a Retirement account
- **THEN** the row shows the average paid, the Brokerage lots' short- and long-term gain, the Retirement lots' gain as no tax, the price chart with a mark at each buy, and the lots under each account's name

#### Scenario: Shares held from before the history
- **WHEN** an opened holding has a lot from before the history
- **THEN** that lot is listed as "before" with the date its account's history begins

### Requirement: 12.32 Holdings are filtered by account type and grouped two ways
The Holdings view SHALL offer a choice of All, Retirement or Brokerage accounts and a switch between rows by holding and rows by account, opening on All and By holding.

**Traces to:** 12, 12.8
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::filters by account type and groups by account`

#### Scenario: Brokerage only
- **WHEN** the owner chooses Brokerage
- **THEN** only holdings in Brokerage accounts are listed and every figure covers those alone

#### Scenario: By account
- **WHEN** the owner switches to By account
- **THEN** each account is a group with its own holdings and total, and Apple appears once under each account that holds it

### Requirement: 12.33 Performance shows the period's figures
The Performance view SHALL offer the periods 3M, 6M, YTD, 1Y and 2Y and a choice of all investment accounts, Retirement, Brokerage or one account, opening on 2Y and all accounts, and show the value, gain, return, the S&P 500's return and the dividends for the choice.

**Traces to:** 12, 12.13, 12.14, 12.15
**Verified by:** Test: `ui/src/screens/PerformanceScreen.test.tsx::shows the figures for the period and accounts chosen`

#### Scenario: Two years, all accounts
- **WHEN** the owner opens Performance
- **THEN** 2Y and All investment accounts are chosen, and the figures read Value, Gain with the money put in beneath, Return with the 1-year return beneath, S&P 500 with the difference in points beneath, and Dividends

#### Scenario: One account
- **WHEN** the owner chooses the Roth IRA
- **THEN** every figure, the chart and the breakdown cover the Roth IRA alone

### Requirement: 12.34 The return chart sets each account against the S&P 500
The Performance view SHALL chart the return since the period's start of each account chosen, with the S&P 500 as a dashed line, and offer a switch to chart value instead.

**Traces to:** 12, 7.13
**Verified by:** Test: `ui/src/screens/PerformanceScreen.test.tsx::charts each account against the S&P 500`

#### Scenario: Three accounts
- **WHEN** all investment accounts are chosen and the profile holds 3
- **THEN** the chart has 3 solid lines and a dashed S&P 500 line, each named in the legend

#### Scenario: Value
- **WHEN** the owner switches to Value
- **THEN** the chart shows each account's value in dollars and no S&P 500 line

### Requirement: 12.35 Performance splits the change in value on one line
The Performance view SHALL show the change in value over the period on one line, the start value plus money put in plus dividends plus price changes equalling the value now, above a bar whose parts are in proportion.

**Rationale:** The owner wanted the breakdown kept quiet and small.
**Traces to:** 12, 12.17
**Verified by:** Test: `ui/src/screens/PerformanceScreen.test.tsx::splits the change in value on one line`

#### Scenario: Two years
- **WHEN** the period is 2Y and the parts are those of requirement 12.17's scenario
- **THEN** the line reads 200,000 + 24,000 + 6,000 + 32,000 = 262,000 in whole dollars, and the bar's 4 parts are in that proportion

### Requirement: 12.36 Performance lists each account against the S&P 500
The Performance view SHALL list each investment account under Retirement or Brokerage with its value, its value 2 years ago, money put in, gain, return over 1 and 2 years, 2-year return against the S&P 500 in points and share of the total, then the S&P 500's returns and a total.

**Traces to:** 12, 12.8, 12.16
**Verified by:** Test: `ui/src/screens/PerformanceScreen.test.tsx::lists each account against the S&P 500`

#### Scenario: Three accounts
- **WHEN** the profile holds 2 Retirement accounts and 1 Brokerage account
- **THEN** the table has a Retirement group with 2 accounts, a Brokerage group with 1, a row "S&P 500, for comparison" with its 1- and 2-year returns, and a total "All accounts" whose shares add to 100%

### Requirement: 12.37 Trades shows the figures for the trades chosen
The Trades view SHALL offer filters by account type, by term and by year sold, and show across the top, each on one line, the gain from trades, the number sold with a gain, the average gain and average loss, the average time held and the taxable gain.

**Rationale:** The owner wanted figures that do not wrap.
**Traces to:** 12, 12.25
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::shows the figures for the trades chosen`

#### Scenario: All trades over 2 years
- **WHEN** 14 trades were sold in the last 2 years, 9 with a gain
- **THEN** the figures read the total gain "14 trades", "9 of 14" with 64%, the average return of the 9 and of the 5, the average days held, and the Brokerage gain split into long and short term

#### Scenario: Long term in Brokerage
- **WHEN** the owner chooses Brokerage and Long term
- **THEN** the figures, the chart and the list cover only long-term Brokerage trades

### Requirement: 12.38 Each trade is a dot of time held against return
The Trades view SHALL draw each trade as a dot placed by days held and return, sized by the amount paid, coloured and named by account type, with a dashed line at 365 days between short term and long term.

**Traces to:** 12, 7.13
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::draws each trade as a dot`

#### Scenario: Fourteen trades
- **WHEN** 14 trades are shown
- **THEN** the chart has 14 dots each labelled with its symbol, a legend names Brokerage and Retirement, and pointing at a dot shows its symbol, account, return, days held and gain

### Requirement: 12.39 Taxes, lots soon long term and groups sit beside the chart
Beside the trade chart the Trades view SHALL show the estimated tax on Brokerage trades for each year sold, the lots that become long term soon, and the trades grouped into short term, long term, Brokerage and Retirement.

**Traces to:** 12, 12.26, 12.27, 12.28
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::shows taxes, lots soon long term and groups`

#### Scenario: Two years of sales
- **WHEN** Brokerage trades were sold in 2025 at a net loss and in 2026 at a net gain
- **THEN** Taxes on trades shows the 2026 estimate with its short- and long-term parts, and a row for each year, 2025's as tax saved

#### Scenario: Nothing becomes long term soon
- **WHEN** no open Brokerage lot with a gain becomes long term within 90 days
- **THEN** Long term soon says "None in the next 90 days."

### Requirement: 12.40 Trades lists each trade sold
The Trades view SHALL list each trade sold, newest first until the owner sorts by a heading (12.57), with its symbol, account, buy and sale dates, time held, shares, amount paid, amount sold for, gain, return and term, a Retirement trade's term reading "no tax", and a total row.

**Traces to:** 12, 12.19, 12.25
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::lists each trade sold`

#### Scenario: A sale that used two lots
- **WHEN** one sale used shares from 2 lots
- **THEN** the list has 2 rows for it, one for each lot, each with its own buy date and term

### Requirement: 12.41 Settings › Assumptions holds the tax rates
Settings › Assumptions SHALL hold the tax rates for income and short-term gains, long-term gains and the state, starting at 22%, 15% and 5%, each accepted from 0% to 60% to 2 decimal places, with a way to put back the defaults.

**Rationale:** The estimated tax depends on the owner's own rates.
**Traces to:** 12, 12.26
**Verified by:** Test: `ui/src/screens/AssumptionsScreen.test.tsx::holds the tax rates`, `tests/test_investments_api.py::test_tax_rates`

#### Scenario: A new rate
- **WHEN** the owner sets the long-term rate to 20 and saves
- **THEN** the rate is kept in the profile and every estimated tax uses 20%

#### Scenario: A rate out of range
- **WHEN** the owner types 75 as the state rate
- **THEN** the rate is refused and the field says it must be from 0 to 60

### Requirement: 12.42 Settings › Account kinds sets Retirement or Brokerage
Settings › Account kinds SHALL show each investment account's type, Retirement or Brokerage, and let the owner change it.

**Traces to:** 12, 12.8
**Verified by:** Test: `ui/src/screens/AccountKindsScreen.test.tsx::sets retirement or brokerage`

#### Scenario: Changing a type
- **WHEN** the owner changes an investment account from Brokerage to Retirement
- **THEN** the change is kept in the profile and the account's trades count as no tax

### Requirement: 12.47 Each holding shows its price over 2 years
Each row of the Holdings view SHALL draw the holding's closing price over the last 2 years as a small line beside its gain, and a bar for its share of the total beside that share.

**Rationale:** The line shows each holding's direction without opening it (round 9, option B, 2026-12-17).
**Traces to:** 12, 10.15
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::draws each holding's price over 2 years`

#### Scenario: A holding bought this year
- **WHEN** a holding was first bought 8 months ago and its security has closing prices for the last 2 years
- **THEN** its line covers the 2 years

#### Scenario: No prices
- **WHEN** a holding's security has no closing prices
- **THEN** its row draws no line and reads `no prices` in its place

### Requirement: 12.48 Holdings charts the gain by holding
Below the holdings, the Holdings view SHALL chart each holding's gain since it was bought, largest first, with a loss drawn on the other side of zero in the loss colour.

**Traces to:** 12, 12.30
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::charts the gain by holding`

#### Scenario: Gains and a loss
- **WHEN** the holdings shown gained 8,438.00, 2,450.00 and 37.00 USD and one lost 120.00 USD
- **THEN** the chart lists them in that order, the loss last and drawn the other way

#### Scenario: Brokerage only
- **WHEN** the owner chooses Brokerage
- **THEN** the chart holds only the holdings in Brokerage accounts

### Requirement: 12.49 Holdings shows what the money is in
Below the gain chart, the Holdings view SHALL show the value shown, cash included, split into Cash, US stocks, International stocks, Single stocks, Bonds, Funds and Other (each fund by the kind the owner set for it, 12.60, and every other security by the bank connection's kind) for All, Retirement and Brokerage, or for the one type chosen, as a bar of shares for each and a table of value and share.

**Rationale:** "Funds" said little about most retirement money; the owner chose this layout in mock-up round 11 (option C, revised) on 2026-12-18 (#77).
**Traces to:** 12, 12.30
**Verified by:** Test: `tests/test_holding_lines.py::test_what_it_is_in_by_account_type`, `ui/src/screens/HoldingsScreen.test.tsx::shows what the money is in`

#### Scenario: Funds of two kinds
- **WHEN** the holdings shown are a mutual fund the owner set to US stocks worth 31,229.00 USD, an exchange-traded fund not yet set worth 4,185.00 USD and 54,961.00 USD of cash
- **THEN** All reads Cash 54,961.00 USD at 61%, US stocks 31,229.00 USD at 35% and Funds 4,185.00 USD at 5%

#### Scenario: A kind with nothing in it
- **WHEN** no holding shown is a bond
- **THEN** Bonds is left out of the bars and the table

#### Scenario: Each account type
- **WHEN** All is chosen, the Retirement accounts hold 2,960.00 USD of cash and a fund set to Bonds worth 11,561.00 USD, and the Brokerage accounts hold 52,001.00 USD of cash
- **THEN** the All column reads Cash 54,961.00 USD at 83% and Bonds 11,561.00 USD at 17%; the Retirement column Bonds at 80% and Cash at 20%; the Brokerage column Cash at 100% with its Bonds cell empty

#### Scenario: One type chosen
- **WHEN** Retirement is chosen, or every investment account is a Retirement account
- **THEN** the panel shows one column only

### Requirement: 12.55 Trades searches symbols, names and accounts
The Trades view SHALL offer a search box in its views row that narrows the figures, the dots, By group and the list to the trades whose symbol, security name or account holds the typed words, case ignored.

**Rationale:** The owner looks at one stock's sales on their own (#29, round 10, option C, 2026-12-18).
**Traces to:** 12, 12.37
**Verified by:** Test: `tests/test_trades_search.py::test_search_narrows_the_view`, `ui/src/screens/TradesScreen.test.tsx::searches symbols, names and accounts`

#### Scenario: One symbol
- **WHEN** 10 trades are shown and the owner types "intc", which matches 3 INTC trades
- **THEN** the figures, the chart and By group cover those 3, and the list holds those 3 rows

#### Scenario: An account
- **WHEN** the owner types "rollover" and one account is named Rollover IRA
- **THEN** only that account's trades are shown

#### Scenario: Taxes and lots stay whole
- **WHEN** the owner types "intc"
- **THEN** Taxes on trades and Long term soon still cover every Brokerage trade and lot, as they do for the account, term and year choices

### Requirement: 12.56 Trades' Gain heading filters gains or losses
The Gain heading of Trades sold SHALL open a menu that shows Gains, Losses or Any, and narrows the figures, the dots, By group and the list to match.

**Traces to:** 12, 12.25
**Verified by:** Test: `tests/test_trades_search.py::test_gain_choice`, `ui/src/screens/TradesScreen.test.tsx::filters gains or losses`

#### Scenario: Losses
- **WHEN** the owner chooses Losses and 4 of the 10 trades lost money or broke even
- **THEN** the figures, the chart, By group and the list cover those 4, and "Sold with a gain" reads 0 of 4

#### Scenario: A trade with no cost
- **WHEN** one trade has no known cost
- **THEN** it is shown under Any and left out under Gains and under Losses

#### Scenario: The heading shows the filter is on
- **WHEN** Losses is chosen
- **THEN** the Gain heading is drawn brighter and underlined, with its funnel shown

### Requirement: 12.57 Trades' headings sort the list
Each heading of Trades sold SHALL sort the list by that column, a second choice of the same heading turning the order around, with an arrow on the heading in use, the Gain menu also offering largest gain first and largest loss first, and newest sold first within equal values.

**Traces to:** 12, 12.40
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::sorts by any heading`

#### Scenario: Largest loss first
- **WHEN** the owner chooses "Largest loss first" in the Gain menu
- **THEN** the list starts with the trade that lost the most, and the Gain heading shows an arrow

#### Scenario: By symbol
- **WHEN** the owner chooses the Symbol heading
- **THEN** the list runs from A to Z by symbol, newest sold first within a symbol

#### Scenario: The figures do not move
- **WHEN** the owner sorts by any heading
- **THEN** the figures, the chart and By group are unchanged

### Requirement: 12.58 Trades shows how many match and clears them at once
While a search, a gain choice other than Any or a sort other than newest sold first is set, Trades sold SHALL show beside its title how many trades match out of how many the account, term and year choices hold, and offer "Clear all", which clears the three.

**Traces to:** 12, 12.55
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::shows how many match and clears them`

#### Scenario: A search and a filter on
- **WHEN** the owner has typed "brokerage" and chosen Losses, and 2 of the 10 trades match
- **THEN** the title reads "Trades sold 2 of 10" with "Clear all"

#### Scenario: Cleared
- **WHEN** the owner chooses Clear all
- **THEN** the search box is empty, Any is chosen, the list is newest sold first, and the count and Clear all are gone

### Requirement: 12.59 Trades keeps its search, filter and sort until the app locks
The Trades view SHALL keep its search, gain choice and sort while the owner moves to other views and back, start with none of them set each time the app is opened or unlocked, and write none of them to disk.

**Rationale:** As for the Register (11.44).
**Traces to:** 12, 8.13
**Verified by:** Test: `ui/src/SignedIn.test.tsx::keeps the trades search until the app locks`

#### Scenario: Away and back
- **WHEN** the owner chooses Losses, opens Holdings, then comes back to Trades
- **THEN** Losses is still chosen

#### Scenario: After a lock
- **WHEN** the app locks and the owner signs in again
- **THEN** the Trades search box is empty and Any is chosen

### Requirement: 12.60 The owner sets each fund's kind
Settings › Account kinds SHALL list each fund held today and let the owner set its kind, split it by shares (12.61), or put it back to the bank's kind, a choice that later refreshes keep.

**Rationale:** The bank does not say what a fund holds (#77); the owner chose this in mock-up round 11, option B (2026-12-18).
**Traces to:** 12, 10.10
**Verified by:** Test: `tests/test_fund_kinds.py::test_the_owner_sets_a_funds_kind`, `ui/src/screens/AccountKindsScreen.test.tsx::sets each fund's kind`

#### Scenario: Setting a kind
- **WHEN** the owner sets a bond index fund to Bonds, one of US stocks, International stocks, Bonds, Cash and Other
- **THEN** Holdings counts its value under Bonds, and Settings shows Bonds for it

#### Scenario: A refresh reports the fund again
- **WHEN** a later refresh reports the same fund, still as a mutual fund
- **THEN** its kind is still Bonds

#### Scenario: Back to the bank's kind
- **WHEN** the owner chooses "As reported: Funds" for it
- **THEN** Holdings counts it under Funds again

#### Scenario: What is listed
- **WHEN** the accounts hold a mutual fund, an exchange-traded fund, a single stock, a cash-like fund and nothing of a fund sold last year
- **THEN** only the mutual fund and the exchange-traded fund are listed, each with its symbol, name, accounts, value and the bank's label

### Requirement: 12.61 A split fund counts by its shares
The app SHALL count a fund split by shares under each of its kinds by its share of the fund's value, in whole cents that add up to the value exactly.

**Rationale:** Target-date and balanced funds hold several kinds; the owner chose a split by share over a "Mixed" kind (2026-12-18).
**Traces to:** 12, 12.60, 12.49
**Verified by:** Test: `tests/test_fund_kinds.py::test_a_split_fund_counts_by_its_shares`

#### Scenario: A target-date fund
- **WHEN** a fund worth 14,240.00 USD is split 54% US stocks, 36% International stocks and 10% Bonds
- **THEN** it adds 7,689.60 USD to US stocks, 5,126.40 USD to International stocks and 1,424.00 USD to Bonds

#### Scenario: A cent left over
- **WHEN** a fund worth 10.01 USD is split 50% US stocks and 50% Bonds
- **THEN** US stocks gains 5.01 USD and Bonds 5.00 USD

### Requirement: 12.62 A split must add up to 100
The app SHALL refuse a split whose shares are not whole numbers from 0 to 100 adding up to 100, keep the fund's earlier kind, and say "Shares add up to 100%."

**Rationale:** A split that does not add up would count more or less than the fund's value.
**Traces to:** 12, 12.61
**Verified by:** Test: `tests/test_fund_kinds.py::test_a_split_must_add_up_to_100`, `ui/src/screens/AccountKindsScreen.test.tsx::sends a split only when it adds up to 100`

#### Scenario: Shares that add up to 99
- **WHEN** the owner enters 54% US stocks, 36% International stocks and 9% Bonds
- **THEN** nothing is changed and "Shares add up to 100%." is shown beside the boxes

#### Scenario: A share that is not whole
- **WHEN** a split is sent with 12.5% Bonds
- **THEN** it is refused and the fund's earlier kind stays

#### Scenario: One kind at 100
- **WHEN** a split is sent with 100% US stocks and 0% for the rest
- **THEN** the fund is set to US stocks
