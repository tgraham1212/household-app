# Investments

The Investments tab shows how your investment accounts are doing: every holding rolled up
across accounts (Holdings), the return of each account and of all of them against the
S&P 500 (Performance), and every trade sold with an estimate of the tax on it (Trades). The
figures are worked out from what Plaid reads from your brokers and from daily market prices
read from Tiingo. Nothing here can change anything at a broker (`docs/read-only.md`).

- **Code:** `engine/household/sources/tiingo.py` (reading prices from Tiingo),
  `engine/household/investments/market.py` (which prices a refresh asks for, and keeping them),
  `engine/household/investments/accounts.py` (Retirement or Brokerage),
  `engine/household/investments/views.py` (what each view is given; its requests are listed
  in `docs/local-api.md`),
  `engine/household/calculations/prices.py` (a security's price on a day, Calc 10),
  `engine/household/calculations/holdings_history.py` (past holdings and value, Calc 11),
  `engine/household/calculations/returns.py` (returns and the S&P 500, Calc 12),
  `engine/household/calculations/lots.py` (lots and trades, Calc 13),
  `engine/household/calculations/taxes.py` (the tax estimate, Calc 14),
  `tools/set_tiingo_key.py` (adding the Tiingo key),
  `ui/src/screens/HoldingsScreen.tsx`, `ui/src/screens/PerformanceScreen.tsx`,
  `ui/src/screens/TradesScreen.tsx` and `ui/src/screens/AssumptionsScreen.tsx` (the views),
  `ui/src/screens/investmentParts.tsx` (what they share), `ui/src/charts/ReturnChart.tsx`,
  `ui/src/charts/PriceChart.tsx`, `ui/src/charts/TradeDots.tsx`,
  `ui/src/charts/ValueBreakdown.tsx` and `ui/src/charts/ChartBox.tsx` (their charts)
- **Runs:** prices are read during a refresh you start; every other figure is worked out
  each time a view is opened, on what the profile holds then
- **Tests:** `tests/test_market_prices.py`, `tests/test_investment_returns.py`,
  `tests/test_trades.py`, `tests/test_taxes.py`, `tests/test_investments_api.py`,
  `tests/test_secrets.py`, `tests/test_connected_api.py`,
  `ui/src/screens/ConnectionsScreen.test.tsx`, `ui/src/screens/HoldingsScreen.test.tsx`,
  `ui/src/screens/PerformanceScreen.test.tsx`, `ui/src/screens/TradesScreen.test.tsx`,
  `ui/src/screens/AssumptionsScreen.test.tsx`, `ui/src/screens/AccountKindsScreen.test.tsx`,
  `ui/src/charts/charts.test.tsx`

## Where the data comes from

| What | From | When |
|---|---|---|
| Positions: what each account holds, with the broker's price, value and cost | Plaid (`docs/connected-accounts.md`) | Each refresh, kept one record per day |
| Activity: buys, sales, dividends, money put in and taken out | Plaid, the last 24 months | Each refresh |
| Daily prices of every symbol held, and of `SPY`, an S&P 500 fund | Tiingo | Each refresh, for the days no one priced |

### Market prices from Tiingo

Tiingo is a free service for end-of-day market prices. The app asks it, one symbol at a
time, for the daily close, the close adjusted for splits and dividends, and the split
factor (Calc 10). Each request is a GET that carries only the symbol, a start date and an
end date, with the app's key in a header. No account, amount or number of shares is sent
(`docs/privacy.md`).

**Adding the key.** Make a free account at Tiingo, copy your key from its API page, then
run this from the project folder:

```
uv run python -m tools.set_tiingo_key
```

Paste the key when asked. It is not shown as you paste it, and it is stored only in Windows
Credential Manager, as `tiingo-key` under the name `HouseholdApp`. Until a key is held, a
refresh says that market prices were not read, and values use your broker's own prices.

### Prices in a refresh

Prices are asked for only during a refresh, which you start or which starts when you sign in
or unlock, and only when the profile has at least one connection: opening a view sends nothing, and the demo profile never asks.

Each refresh already brings your broker's price for every holding, dated as the broker
dates it. So Tiingo fills only the days no one priced.

- **Which symbols.** Every symbol held in an investment account at any time in the history
  the profile holds, including funds sold since, and `SPY`. Cash, bonds, loans, options,
  coins and holdings without a symbol are left out: they are valued at the broker's price.
- **Which days.**
  - A symbol never read: the 730 days before today.
  - `SPY`: the days after its last price, at most once a day. Its prices also say which
    days the market was open, so weekends and holidays never count as missing.
  - Any other symbol: only when a trading day after its last Tiingo price, on which some
    account held it, has no price from either source. Then one request asks from the first
    such day to the last. If you refresh every trading day, your broker's prices cover each
    day and nothing is asked. A fund sold and priced to its last day is not asked for again.
  - A symbol is asked for at most once a day. One Tiingo did not know waits 7 days before it
    is asked again, and so does one whose missing days Tiingo had no prices for, such as a
    fund whose symbol changed. A close from yesterday or today that Tiingo has not published
    yet does not count: it is asked for again the next day.
- **How many.** At most 45 requests in any hour, as Tiingo's free tier allows 50. The app
  counts them across refreshes while it runs, so a second refresh within the hour cannot
  reach Tiingo's limit. Symbols never read go first, then `SPY`, then the symbols with the
  oldest missing day. When some are left, the result says after what time a refresh reads
  them.
- **Which price a day uses.** The newest price dated on or before the day, Tiingo's or your
  broker's; when both price the same day, Tiingo's close (Calc 10). A bond held before your
  broker's first price for it takes that first price.
- **Your broker's prices.** They come from each refresh's positions and from buys, sales
  and share transfers, never from a dividend or interest entry, whose "price" is the
  payment per share. Each is turned into a price per unit held: brokers quote a bond per
  100 of its face value, which the broker's own value shows (Calc 10).
- **An opened holding's price chart is in today's shares.** A price before a stock split
  is divided by the split's factor, and so is the price of a buy before it, so the line
  has no step on the split day. The factor is Tiingo's; for a security Tiingo does not
  price, it is the quantity after over the quantity before in Plaid's split entry, and if
  that cannot be worked out the prices stay as they are. Values, gains, lots and
  Performance use the raw prices and quantities (Calc 10).
- **A holding far from your broker's value.** On each refresh day, a holding whose value
  at the app's price is more than 10% from your broker's value for it is named under the
  Performance chart (Calc 11).
- **What is kept.** One record per symbol per trading day, in the `prices` table, with the
  figures exactly as Tiingo gives them; a day read again keeps the later figures. The
  `price_reads` table holds the day each symbol was last asked for and how that went.

The result of the refresh says how many symbols were read and names any that were not:

| What happened | What the refresh does |
|---|---|
| No Tiingo key on this PC | Asks for nothing; says market prices were not read |
| Tiingo does not know a symbol | Stores the others; names the symbol. It is asked for again after 7 days |
| Tiingo cannot be reached | Stops asking; the prices held stay as they were |
| Tiingo refuses the key | Stores no prices from this refresh; says the key was refused |
| Tiingo's hourly limit is reached | Keeps what was read; says after what time a refresh reads the rest |

The result shows on Settings › Connections under **Last refresh**.

## Retirement or Brokerage

Every investment account is either Retirement or Brokerage. Sales in a Retirement account
are not taxed, so the two are kept apart on every view, and only Brokerage trades have a tax
estimate.

An account counts as Retirement when the subtype its institution reports is one of these, and
as Brokerage otherwise:

<!-- retirement-subtypes: the test reads this list -->
- `401a`, `401k`, `403b`, `457b`, `529`, `education savings account`,
  `health reimbursement arrangement`, `hsa`, `ira`, `keogh`,
  `non-taxable brokerage account`, `pension`, `profit sharing plan`, `retirement`,
  `roth`, `roth 401k`, `sarsep`, `sep ira`, `simple ira`, `thrift savings plan`
- Canadian and British: `lif`, `lira`, `lrif`, `lrsp`, `prif`, `rdsp`, `resp`, `rlif`,
  `rrif`, `rrsp`, `sipp`, `tfsa`, `isa`
<!-- end of retirement-subtypes -->

You can set an account to Retirement or Brokerage yourself in Settings › Account kinds. Your
choice is kept by every later refresh, and choosing "As reported" goes back to the list
above.

## What each fund is in

The bank connection gives each security a kind: "mutual fund", "etf", "equity", "fixed
income", "cash" and others. Holdings shows it as Cash, Funds, Single stocks, Bonds or
Other, and a cash-like security always as Cash. "Funds" says nothing about what a fund
holds, so you set that yourself (requirements 12.60 to 12.62).

Settings › Account kinds has a second table, Funds. It lists each fund held today, largest
first: each security the bank calls a mutual fund or an ETF, and any whose kind you have
set even if the bank later calls it something else. A cash-like fund is not listed; it is
cash already. For each fund you choose one of these:

- **As reported: Funds**, the starting choice: it counts as Funds.
- **US stocks**, **International stocks**, **Bonds**, **Cash** or **Other**: it counts as that.
- **Split by share**: whole percentages of US stocks, International stocks, Bonds and
  Cash that add up to 100, for a target-date or balanced fund. A split that does not add
  up to 100 is refused, and the fund keeps its earlier kind. A split with one share of 100
  is that kind.

Your choices are kept in the profile's `fund_kinds` table (layout 10). No refresh writes
it, and a fund keeps its row in `securities` across refreshes, so every later refresh keeps
your choice. Nothing is looked up outside the PC to learn what a fund holds. A split fund
is counted under each of its kinds by its share, in whole cents (Calc 13 in
`docs/calculations.md`). The demo profile's four funds are set: its total stock index and
small cap value funds to US stocks, its international index to International stocks, and
its bond index to Bonds.

The kinds count only in Holdings' "What it is in". Performance, Trades and Projections do
not use them.

## What each kind of activity does

Plaid names each item's type and subtype. The type decides which way shares move, not the
sign of the quantity, because brokers differ in it (Calc 11).

| Plaid type | Subtypes | Shares | Cash | Counts as |
|---|---|---|---|---|
| `buy` | `contribution` | in | none: the money came from outside | put in |
| `buy` | any other, including reinvestments | in | out | a trade |
| `sell` | any | out | in | a trade |
| `cash` | `contribution`, `deposit`, carrying shares of a holding | in | none | put in |
| `cash` | `contribution`, `deposit`, with no shares | | in | put in |
| `cash` | `withdrawal` | | out | taken out |
| `cash` | `dividend`, `qualified dividend`, `non-qualified dividend`, `long-term capital gain`, `short-term capital gain` | | in | dividends |
| `cash` or `fee` | anything else (interest, fees, tax withheld) | | in or out | part of the return |
| `transfer` | with a security | in or out | | put in or taken out, at that day's price |
| `transfer` | `split` | in | | |
| `transfer` | without a security | | in or out | put in or taken out |
| `cancel`, or anything else | | as given | as given | named beside the check below |

Buying or selling a cash fund, such as a money market sweep, moves money within the
account's cash and changes nothing here.

In an account whose refreshes have only ever listed one holding besides cash, an item that
carries shares but names no holding counts as that holding's. Plaid sends some 401(k)
contributions without naming the fund.

## Past holdings and value

Plaid gives what each account holds on the day of a refresh, and 24 months of activity.
Any other day's holdings are worked back from the nearest later refresh, taking off what
came in after that day and putting back what left. A split that Tiingo reports and Plaid
does not is applied too. Each refresh's holdings are taken as they are, so a missing item
can only make the days between two refreshes wrong. A day is valued at the latest market
close on or before it, or the broker's price for a fund with no market price (Calc 10 and
11).

**The check.** On each day with a recorded balance, the value worked back from the next
refresh is compared with that balance. When they are more than 1% apart, Performance names
the account, the day and both figures, so a wrong past value is never shown without a
warning.

## Returns

Every return is time-weighted, as funds report theirs: money you put in or take out is not
a gain, and when you added it does not move the return (Calc 12). The periods are 3M, 6M,
YTD, 1Y and 2Y, each from the close of its start day through today. An account younger
than the period is measured from its first value, marked "since" that day.

The S&P 500's return is that of `SPY` with its dividends reinvested, over the same days.
An account's return against it is the difference in percentage points. The change in value
is split into money put in, dividends and price changes, which add up exactly to it.

## Lots and trades

Every share that comes into an account opens a lot: a buy, a reinvested dividend, or shares
moved in from another broker. A sale is matched to the oldest lots first, as brokers do when
you have named no lots, and each lot it takes from is one trade, with its cost, proceeds,
gain, return and days held (Calc 13).

**Shares moved in** keep a cost that Plaid does not give, so their lot's cost is shown as
not given rather than guessed.

**The "before" lot.** Plaid's activity reaches back 24 months. The shares an account already
held when its activity begins are one lot, shown as "before" the day of its earliest
activity. Its cost is the broker's cost basis less the cost of the later lots still open.
When that cannot be known, because the broker gave no cost basis, a later lot has no cost,
or the lot was sold in full, its cost is not given.

**Terms.** Shares sold more than a year after they were bought are long term; otherwise
they are short term. For a "before" lot the buy day is not known: a sale more than 365 days
after its date is long term, and any earlier one shows its term as not known and is counted
as short term, the higher and safer estimate.

Trades and lots without a cost are left out of every gain total and of the tax estimate,
and the view says how many were left out.

## The tax estimate

Trades in a Retirement account are not taxed when sold and show "no tax". For Brokerage
trades, each year from the first sale is worked out in turn (Calc 14):

1. Short-term gains and losses are added up, and so are long-term ones, with any loss
   carried in from the year before.
2. A loss of one term is taken off a gain of the other.
3. A gain left is taxed at the income rate plus the state rate (short term), or at the
   long-term rate plus the state rate (long term).
4. A loss left is taken off income, up to 3,000.00 a year, short-term loss first, and shown
   as tax saved. The rest is carried to the next year, keeping its term.

The rates are set in Settings › Assumptions: income 22%, long term 15% and state 5% to
start. The same rates are used for every year. This is an estimate to plan with: wash
sales, dividends, the tax brackets and the net investment income tax are left out.

**Long term soon** lists each Brokerage lot with a gain that becomes long term within the
next 90 days, with that day, its gain at the latest price, and the tax on the gain if sold
today and if sold on that day.

## Searching trades

The search on the Trades view keeps the trades that match every word you type. Each word is
looked for, whatever its case, in the trade's symbol, the name of its security and the name
of its account. Spaces around the words are ignored, and an empty search keeps every trade.

The Gain choice keeps trades by their result. Gains keeps the trades with a gain above 0.
Losses keeps the trades with a gain of 0 or below, so a trade that broke even counts as a
loss. A trade with no known cost has no gain to judge, so it shows only under Any.

The figures, the groups, the list and its total all follow the search and the Gain choice,
along with the account, term and year choices. The view also says how many trades those
last three choices hold, before the search and the Gain choice, so you can see how many the
search left out.

The tax estimate and Long term soon do not follow the search or the Gain choice. They always
cover every Brokerage trade and lot, because tax is owed on a whole year's sales.

## Where it shows on the screen

The filters of each view sit at the right of the views row, and every view asks again when a
refresh ends or a setting changes.

| View | Filters | What it shows |
|---|---|---|
| Investments › Holdings | All, Retirement or Brokerage; By holding or By account | The value, the gain on what was paid, today's change and the largest holding. Each holding rolled up across accounts, or grouped under each account, with its value, gain, a small line of its price over 2 years (`no prices` when the security has none) and its share as a percentage and a bar, then cash and a total. Below: "Gain by holding" charts each holding's gain since it was bought, largest first, a loss drawn the other way; "What it is in", at full width below it, splits the value, cash included, into Cash, US stocks, International stocks, Single stocks, Bonds, Funds and Other (each fund by the kind you set, every other security by the bank's kind), with a bar and a value and share for All, Retirement and Brokerage, or for the one type chosen, and a Total row. A click anywhere in a row opens it: the shares and price, the average paid, the gain by term, 24 months of its price with each buy and the average paid, and its lots by account |
| Investments › Performance | 3M, 6M, YTD, 1Y or 2Y; all accounts, one type or one account | The value, gain, return, the S&P 500's return and dividends for the period. Each account's return against the S&P 500, or its value; the change in value split on one line; the check above, when it names an account; each account's return over 1 and 2 years against the S&P 500 |
| Investments › Trades | All, Retirement or Brokerage; any term, long or short; the last 2 years or one year; a search box for symbols, names and accounts | The gain from trades, how many had a gain, the average gain and loss, the average time held and the taxable gain. Each trade as a dot of days held against return, sized by what was paid. Beside it, the tax estimate by year, Long term soon, and the trades by term and by type. Below, each trade sold. Every heading of that list sorts it (a second choice turns the order around; newest sold first to begin with), and the Gain heading opens a menu to show Gains, Losses or Any and to sort by largest gain or largest loss, with a Clear button. While a search, a gain choice or a sort is set, the title shows how many trades match (such as 2 of 10) and Clear all. The search and the Gain choice narrow the figures, the dots, the trades by term and type and the list; the tax estimate and Long term soon stay whole |
| Settings › Assumptions | | The three tax rates, each from 0% to 60% to 2 decimal places, with Save and Put back the defaults |
| Settings › Account kinds | | Each investment account's type, Retirement or Brokerage, beside its kind; below, each fund's kind or its split by shares (see "What each fund is in") |

The tax estimate always covers Brokerage trades alone, whatever the filters.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above.
