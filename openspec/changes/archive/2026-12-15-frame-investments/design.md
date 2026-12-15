# Design

## Context

See proposal.md for why. The state this design starts from:

- **What Plaid gives is already stored** (layout 2, `002_connected_accounts.sql`):
  - `securities`: ticker, name, kind, cash-like.
  - `positions`: one record per account, security and refresh day, with the quantity, the
    broker's price and value, and the cost basis when given.
  - `investment_activity`: 730 days of buys, sales, dividends and transfers on the first
    refresh, then a 30-day overlap on each refresh after (`connections/refresh.py`). This
    change makes every refresh ask for the 730 days (Decision 5, 10.17). It holds
    the type and subtype, the quantity and price as exact text, and the amount in minor units,
    negative for money out (Calc 3).
  - `accounts`: the reported type and subtype. Every broker account has the kind
    `investment`.
- **The network rules.**
  - `net.py` sends GET to allowed hosts, and POST only to the 9 listed Plaid addresses.
  - `allowed_hosts.py` holds 1 host.
  - `sources/base.py` defines `DataSource`, whose public operations must start with
    `fetch_`. It already has a `fetch_prices(symbols, on)` stub that nothing uses.
- **The refresh.**
  - It reads every connection into memory first.
  - It then makes one safety copy and stores everything in one save.
- **The screen.**
  - `ui/src/menu.ts` lists Investments › Holdings (built), Performance and Activity (not
    built).
  - `HoldingsScreen` lists positions account by account.
  - `AccountsScreen` shows an investment account's positions through `PositionsTable`.
  - Settings has Connections, Categories, Account kinds and Status.
- **The demo profile.**
  - It has one investment account, "Retirement Account", with 5 securities, bought monthly
    over 18 months.
  - It records positions on the 20th of each month, and its last day is 2026-12-13.
  - It has no sales and no prices beyond the monthly positions.

## Goals / Non-Goals

**Goals:**

- Every figure on the three views comes from tested Python functions, each with a Calc
  section (Calc 10 to 14).
- Derived figures (past holdings, values, returns, lots, trades, taxes) are worked out
  again on each request and never stored, as for cash flow.
- Prices are the only new data kept, and they live inside the protected profile.
- The app is still useful with no Tiingo key: values then use the broker's own prices.

**Non-Goals:**

- **Tax details beyond the estimate.** Wash sales, dividend tax, specific-lot choices,
  rates that differ by year or by income, and the net investment income tax are all left
  out. The estimate says "estimated".
- **Intraday or live prices.** Prices are end-of-day only.
- **Options, crypto and other derivatives.** These are valued at the broker's price and
  never sent to Tiingo.
- **History older than Plaid's 24 months.** This waits for the later file-import change.
- **Assets, Projections, real estate and the home value service.** These are change 2b and
  later.
- **The rest of Settings › Assumptions** (market return, income growth, money left over).
  These come with Projections.

## Decisions

### 1. Tiingo, read with GET, as a price source

- **The price source.** `sources/base.py` gains `PriceSource`, a second definition that can
  only fetch, with one operation:
  - `fetch_daily_prices(symbol, start, end)`.
  - `tests/test_read_only.py` already fails on any public operation of a source that does
    not start with `fetch_`. It is extended to classes built on `PriceSource`.
  - The unused `DataSource.fetch_prices` stub is removed, so there is one place for prices.
- **The request.** `sources/tiingo.py` sends:

  ```
  GET https://api.tiingo.com/tiingo/daily/<symbol>/prices?startDate=YYYY-MM-DD&endDate=YYYY-MM-DD
  Authorization: Token <key>
  ```

  - The key travels in a header, never in the address, so it cannot land in a log line or
    an error message.
  - Nothing else is sent (12.2).
  - Plaid writes symbols with a dot, as in `XMPL.B`; Tiingo writes them with a dash, as in
    `XMPL-B`.
- **The allow list.** `api.tiingo.com` is added to `allowed_hosts.py` with its reason. No
  POST address is added, so requirement 1.2's list of 9 is unchanged.
- **What is kept from each day's answer:**
  - `close`, which is not adjusted;
  - `adjClose`, adjusted for splits and dividends;
  - `splitFactor`.

  Each is kept as the shortest exact decimal text, as in Calc 3. Everything else in the
  answer is dropped.
- **The benchmark is `SPY`.** Its `adjClose` counts dividends as reinvested (12.15).
- **How Tiingo's answers are read:**

  | Answer | Meaning | What the refresh does |
  |---|---|---|
  | 200 | Prices | Stores them |
  | 404 | Symbol not known | Names the symbol, reads the rest, and does not ask for it again for 7 days (12.43) |
  | 401 or 403 | Key refused | Stops reading prices and says the key was refused |
  | 429 | Over the free tier's limit | Stops reading prices; says the rest are read by a refresh after an hour on (12.5) |
  | No answer | Could not reach Tiingo | Keeps the prices held |

- **Alternatives considered:** Twelve Data, Alpha Vantage and Finnhub. These were weighed in
  explore on 2026-12-13. Tiingo's free tier gives the deepest daily history, with dividends
  and splits, for personal use.

### 2. When and what prices are read

Prices are read inside the refresh, after every connection has been read and before
anything is stored. So the one safety copy and the one save of requirement 9.4 cover prices
too.

Tiingo fills the days no one priced. Each refresh already brings the broker's price for
every holding, dated as the broker dates it (`positions.price_on`, else the refresh day),
and every trade carries one. So once a symbol's history is read, Tiingo is needed only for
the trading days the owner did not refresh, and for `SPY`, which the broker never prices.

1. **Which symbols.**
   - Every security with a ticker that is not cash-like and whose kind is not
     `derivative`, `cryptocurrency`, `fixed income` or `loan`.
   - Taken across the profile's positions and activity, so that sold holdings are
     included.
   - Plus `SPY`.
2. **Trading days** are the days `SPY` has a price, plus the weekdays after its last
   price. `SPY` is asked first among symbols already read, so that a new trading day is
   known before the others are checked. No holiday table is kept.
3. **Which days, for each symbol.**
   - Skipped when it was asked for today, or when Tiingo did not know it within the last
     7 days (12.43).
   - Also skipped for 7 days when its first missing day is 2 or more days before the day
     it was last asked for, and Tiingo's answer then brought no price for it (12.43). This
     is a fund Tiingo stopped pricing, such as one whose symbol changed. A close not yet
     published when asked for is dated on the day it was asked or the day before (a
     refresh just after midnight), so it is asked for again the next day.
   - Never read before: from today less 730 days, through today.
   - `SPY`: from the day after its last price, through today.
   - Any other: the trading days in the last 730 days on which the rebuilt history
     (Decision 5) holds it. A day is covered when a price from either source is dated on
     it, or after it but before the next trading day. When no day is uncovered, it is not
     asked for. Otherwise one request asks from the first uncovered day to the last.
   - Only days after the symbol's last Tiingo price are checked. Every day before it was
     already asked for, by the first read or a later one, so a day Tiingo has no price for
     is not asked for again each day.
   - A sold symbol whose days are all covered is therefore never asked for again.
4. **In what order.** Symbols never read come first, then `SPY`, then the rest by their
   first uncovered day, oldest first.
5. **How many.** At most 45 requests in any 60 minutes (12.5).
   - The running app keeps the time of each request sent in the last hour, in memory,
     across refreshes. It is not stored, so the layout stays at 4.
   - When the 45 are used, the refresh stops and the result says how many symbols are
     left and the time after which a refresh reads them: an hour after the oldest
     request counted.
   - After a restart the count starts empty. If Tiingo then answers 429, the refresh stops
     and says an hour on (Decision 1's table).
6. **Without a key.** With no `tiingo-key` in Credential Manager no request is sent, and
   the result says so (12.6).

How many requests this takes, for the owner's 63 symbols:

| Situation | Requests |
|---|---|
| The first read of every symbol | 63, over two refreshes an hour apart, once |
| A refresh on each trading day | About 1 to 5: `SPY`, and any day a broker did not date |
| A week without a refresh | About 63, once: one request a symbol, however long the gap |

- **Alternatives considered:**
  - *Ask for every symbol every day* (the first version of this decision): 63 requests a
    day did not fit in one hour, and a symbol left over showed the day before's price.
  - *An automatic refresh while the owner is away*: it would need the profile's key while
    the profile is locked, which the sign-in design forbids. Missed days cost nothing
    extra later, so it gains nothing.
  - *Preloading from a bulk price download*: gigabytes for a few dozen symbols, usually
    without mutual funds. One Tiingo request already gives a symbol's whole history.
  - *A paid Tiingo plan or a second price service*: not needed once requests fill only
    the gaps.

The demo profile has no connections, so a refresh of it sends nothing (12.3). Its prices
are invented and built with it (Decision 9).

### 3. Layout 4: `004_investments.sql`

```
prices       symbol, on_date, close (text), adj_close (text), split_factor (text),
             PRIMARY KEY (symbol, on_date)
price_reads  symbol (primary key), read_on, outcome ('read'|'not_found'|'refused'|...)
settings     key (primary key), value (text)     -- tax rates, as exact percent text
accounts     + investment_type ('retirement'|'brokerage'|NULL)   -- NULL: follow the subtype
```

- **Prices are kept in the profile, not shared between profiles.** The list of symbols says
  what the owner holds, so it stays inside the encrypted file.
- **The tax rates.** The layout step inserts the starting rates `tax.income` = `22`,
  `tax.long_term` = `15` and `tax.state` = `5`. `settings` is a key-and-value table, so
  change 2b can add the rest of the assumptions without a new layout step.
- **The account type.** `investment_type` is set only by the owner, and the refresh never
  names it, so it is kept as `kind_set_by_owner` is.

### 4. Retirement or Brokerage (12.8)

An investment account with no type set by the owner counts as Retirement when its reported
subtype is one of these Plaid subtypes:

- `401a`, `401k`, `403B`, `457b`, `529`, `education savings account`, `health reimbursement
  arrangement`, `hsa`, `ira`, `keogh`, `non-taxable brokerage account`, `pension`, `profit
  sharing plan`, `retirement`, `roth`, `roth 401k`, `sarsep`, `sep ira`, `simple ira`,
  `thrift savings plan`;
- the Canadian and British tax-sheltered subtypes: `lif`, `lira`, `lrif`, `lrsp`, `prif`,
  `rdsp`, `resp`, `rlif`, `rrif`, `rrsp`, `sipp`, `tfsa`, `isa`.

Every other subtype counts as Brokerage. The list goes in `docs/investments.md`, and the
test is built from it.

### 5. What each kind of activity does (Calc 11 and 13)

Plaid's type decides the direction. The sign of the quantity does not, because brokers
differ in it.

| Plaid type | Subtypes | Shares | Cash | Counts as |
|---|---|---|---|---|
| `buy` | `contribution` (a 401(k) payroll contribution) | in: a lot opens at the amount paid | none: the money came from outside | put in |
| `buy` | any other, including reinvestments | in: a lot opens at the amount paid | out | (trade) |
| `sell` | any | out: matched first in, first out | in | (trade) |
| `cash` | `contribution`, `deposit` | | in | put in |
| `cash` | `withdrawal` | | out | taken out |
| `cash` | `dividend`, `qualified dividend`, `non-qualified dividend`, `long-term capital gain`, `short-term capital gain` | | in | dividends |
| `cash` or `fee` | anything else (interest, fees, taxes withheld) | | in or out | part of the return |
| `transfer` | with a security | in or out; a lot opens with its cost not given | | put in or taken out, at that day's price |
| `transfer` | `split` | in, spread over the open lots in proportion; costs unchanged | | |
| `transfer` | without a security | | in or out | put in or taken out |
| `cancel`, or anything not listed | | applied to the quantity only | applied | named by the 12.18 check |

**Splits.** Holdings are valued at the unadjusted `close`, because a past quantity is the
quantity held on that day. When Tiingo reports a split (`splitFactor` other than 1) for a
held symbol and Plaid has no `split` activity on that day, the working back applies
Tiingo's factor. Without this, a split Plaid did not report would make every day before it
wrong.

**Every refresh reads 2 years of activity (10.17).** The owner's first refreshes stored 61
items of activity for one connection, while Plaid held 445: Plaid collected the older
months after the first refresh, and later refreshes asked only from 30 days before the
newest item held. Each refresh now asks for the 730 days before today.

- The cost is one or two pages a connection (500 items a page), with no charge on the
  Trial plan.
- An item read again replaces its stored copy (10.7), so nothing is held twice.
- A refresh still never deletes an item: one older than 730 days stays.
- Alternative considered: asking for 730 days only until the stored activity reaches back
  that far. Rejected: Plaid can add a late item on any day, and the simpler rule costs
  nothing.

### 6. Calculations: plain functions over rows

As in frame-cash-flow (its design Decision 3), each module is pure. Each takes rows and
dates, gives back figures, and has its own Calc section.

| Module | Calc | What it does |
|---|---|---|
| `sources/tiingo.py`, `calculations/prices.py` | 10 | Tiingo's numbers to exact text; the newest price on or before a day, the market's or the broker's, the market's on a tie (12.7, 12.10); which days are missing (12.4) |
| `calculations/holdings_history.py` | 11 | Quantities and cash worked back from each recorded day; each day's value; the check against recorded balances (12.9 to 12.11, 12.18) |
| `calculations/returns.py` | 12 | Money put in; periods; time-weighted return; the S&P 500; points against it; the breakdown (12.12 to 12.17) |
| `calculations/lots.py` | 13 | Lots, first in first out, the "before" lot, terms, trade figures (12.19 to 12.25) |
| `calculations/taxes.py` | 14 | The tax by year, netting, the 3,000 limit and carry-forward, long term soon (12.26 to 12.28) |

- **Arithmetic.**
  - Money is whole minor units (Calc 1).
  - Quantities and prices are `Decimal` from their exact text.
  - Each holding's value is rounded half to even to the cent before values are added.
  - Returns are `Decimal` ratios with 28 significant digits. They are rounded to 0.1 only
    for display.
  - The tax is rounded half to even to the cent, for each year.
- **Working back.** Each recorded day's positions are trusted as they are. The working
  back starts again from each one, so any error stays inside one stretch between refreshes.
- **The size of the work.**
  - A profile holds about 730 days × 30 securities × a few accounts.
  - Working that back for one request takes tens of milliseconds.
  - `investments/views.py` works it out once per request and passes the result to every
    figure that request needs. Nothing derived is stored.
  - **Alternative considered:** storing a daily value table, refreshed after each refresh.
    It was rejected for the reason given in frame-cash-flow: it can go stale, and it adds an
    update path to test.

### 7. The "before" lot and unknown costs

- **Its date.** The "before" lot of an account and security is dated the account's earliest
  activity.
- **Its quantity.** It holds the quantity worked back to the day before that date.
- **Its cost** is taken at the latest recorded day: the broker's cost basis less the cost of
  the later lots still open. Its cost per share also applies to the shares sold from it
  earlier. It is not given when:
  - the broker gave no cost basis;
  - any later open lot has no cost;
  - the lot was used up before the latest recorded day.
- **Trades without a cost** show "not given". Every gain total and the tax estimate leave
  them out, and the view says how many were left out (12.22). No cost is guessed.

### 8. The tax estimate (Calc 14)

The estimate covers Brokerage trades only. For each year sold, oldest first:

1. Short-term net = short-term gains + short-term carried in.
   Long-term net = long-term gains + long-term carried in.
2. If the two nets have opposite signs, the loss is taken off the gain.
3. **A gain is left:**
   - tax = short-term net × (income rate + state rate) + long-term net × (long-term rate +
     state rate);
   - nothing is carried out.
4. **A loss is left:**
   - up to 3,000.00 is taken off income, short-term loss first;
   - tax saved = the amount taken off × (income rate + state rate);
   - the rest is carried to the next year, keeping its term.

The rates are the ones in Settings now, used for every year. A sale whose term is "not
known" counts as short term (12.24).

"Long term soon" uses the newest price (12.10). It lists each open Brokerage lot with a gain whose
"long term from" day is within 90 days of today (12.28).

### 9. The demo profile

The demo gains what the three views need, all invented and built from the existing seed:

- **"Brokerage Account".** A new account, reported subtype `brokerage`, at Northfield
  Investments. It buys 6 invented stocks over the 18 months and sells about 14 times:
  - short term and long term;
  - with gains and with losses;
  - in 2025 and 2026;
  - including one sale that spans two lots.
- **The existing account** is reported as `ira`. It gains a few sales and a share transfer
  in.
- **One symbol in both accounts:** `NFTSX`.
- **Shares held from before the 18 months.** These are already there, so every account has
  a "before" lot.
- **Daily prices** for every demo symbol and for `SPY`, on weekdays, for 730 days back from
  the last day:
  - an invented walk from the seed;
  - one invented split on one stock;
  - positions recorded each month at those prices.
- **One lot that turns long term within 90 days** of 2026-12-13.

The demo's tests check shapes and that the build repeats exactly, as before. The figures in
`docs/profiles.md` are updated.

### 10. Requests

All requests need an open profile and refuse in the existing form.

**Reads (GET):**

- `/api/investments/holdings?accounts=all|retirement|brokerage&by=holding|account`
  - Answers the figures, the rows and the cash.
- `/api/investments/holdings/{security_id}?accounts=…`
  - Answers the opened row: average paid, the gain split, the lots by account, 24 months of
    closes and the buys.
- `/api/investments/performance?period=3m|6m|ytd|1y|2y&accounts=all|retirement|brokerage|<account id>`
  - Answers the figures, each account's daily series of return and value with `SPY`'s, the
    breakdown, the by-account table (1 and 2 years), and the accounts named by the 12.18
    check.
- `/api/investments/trades?accounts=all|retirement|brokerage&term=any|long|short&sold=last-2-years|<year>`
  - Answers the figures, the trades and the groups.
  - It also answers the taxes for every year and long term soon. These are Brokerage only,
    whatever the filters.
- `/api/settings/tax-rates`

**Local-record changes:**

| Method | Path | What it does |
|---|---|---|
| PUT | `/api/accounts/{id}/investment-type` | `{type}`: `retirement`, `brokerage`, or null to follow the subtype |
| PUT | `/api/settings/tax-rates` | `{income, long_term, state}`, each a percent from 0 to 60 with at most 2 decimals; `{defaults: true}` puts back 22, 15 and 5 |

- Both paths start with entries already in `LOCAL_RECORD_PATHS` (`/api/accounts`,
  `/api/settings`), and both are listed in `docs/local-api.md`. Each goes through
  `profile.change()`.
- The refresh's result gains a prices line, for example "Market prices: 12 symbols read,
  1 not known (NFSCV)".
- The existing `/api/holdings` stays as it is for Assets › Accounts.

### 11. Screens and charts

- **The menu.** In `ui/src/menu.ts`, Investments becomes Holdings, Performance and Trades,
  all built. Settings gains Assumptions, after Account kinds. Activity is removed.
- **Screens:**

  | Screen | Mock-up | Notes |
  |---|---|---|
  | `HoldingsScreen` | round 6 A | Rewritten. Rows open in place (one at a time); `PriceChart` and the lots table sit side by side in the opened row |
  | `PerformanceScreen` | round 7 | `PeriodChoice` (reused, with the investment periods) and an account select in the views row |
  | `TradesScreen` | round 7 | Filters in the views row; chart beside a stack of Taxes on trades, Long term soon, By group; Trades sold below |
  | `AssumptionsScreen` | round 6, tax rates only | Three percent fields, Save, Put back the defaults |
  | `AccountKindsScreen` | | Gains a Retirement or Brokerage select for investment accounts |

- **New chart parts:**
  - `ReturnChart`: one line per account, `SPY` dashed, with a Return or Value switch.
  - `PriceChart`: the close, with a dot at each buy and a dashed line at the average paid.
  - `TradeDots`: a scatter of days held against return, with the dot's area in proportion to
    the amount paid and a dashed line at 365 days.
  - `ValueBreakdown`: the one-line sum above a 6px proportional bar.
- **Figures.** `FigureRow` gains a no-wrap layout, so that Trades' five figures stay on one
  line each (12.37). Below about 1,100px the row drops to two lines of figures rather than
  wrapping inside a figure.
- **The Trades chart's height.** The chart stretches to the height of the stack beside it,
  so that there is no empty space under it.
- **Colours** come from the existing tokens, with new pairings in `tokens.ts`:
  - accounts take `category-1` onwards in the order of the by-account table, and keep their
    colour when filtered;
  - the trade dots use two of those for Brokerage and Retirement;
  - `SPY` is a dashed line in the quiet text colour.

  Every chart names its series in a legend or label (7.13). The palette is run through the
  dataviz validator and `tokens.test.ts`.
- **Stories and style guide.** Each new screen and part gets stories with invented data and
  a row in `docs/style-guide.md` (7.14).

### 12. Documents

- **`docs/investments.md`** is new. It covers:
  - where the data comes from: Plaid's activity and positions, and Tiingo's prices;
  - the Retirement subtypes;
  - the activity table of Decision 5;
  - the "before" lot;
  - Calc 10 to 14;
  - which view shows what.

  It is registered in `docs/feature-docs.toml` with the new modules, `investments/`,
  `sources/tiingo.py`, `004_investments.sql` and the new screens.
- **`docs/privacy.md`** names Tiingo, what it is sent, and the `tiingo-key` entry.
- **`docs/read-only.md`** names `PriceSource`.
- **`docs/connected-accounts.md`** adds prices to the refresh.
- **`docs/profiles.md`** adds layout 4 and the demo's new accounts and prices.
- **`docs/screen-map.md`** lists the new views, the removal of Activity, Assumptions, and
  the round 5 to 7 choices.
- **`docs/local-api.md`** and **`docs/style-guide.md`** list the new requests and parts.

### 13. The broker's prices: which entries, and per unit held (12.44 to 12.46)

Found on the owner's profile on 2026-12-14 (issue #28): a retirement account holding two
bonds showed 3.7 times its balance.

- **Which entries.** Prices are read from positions, and from activity of the kinds buy,
  sell and transfer, leaving out splits. The "price" of a dividend or interest entry is
  the payment per share, and it had become the price of a fund or bond with no market
  price.
- **Per unit held.** `PriceBook.unit(security)` is the broker's value over quantity
  times price on the latest refresh that gives all three, rounded to the nearest power of
  10 (0.01 for a bond quoted per 100 of face value, 1 for a share), or 0.01 for a
  `fixed income` security and 1 for anything else when no refresh gives a value. Every
  broker price is multiplied by it when it is loaded, so every quantity times price in the
  app (past values, holdings, lots, the tax estimate) is right without a change of its
  own. A bond's price is then shown per 1 of face value.
- **The check.** On each refresh day the rebuilt history values each held security at
  the app's price and compares it with the broker's value. More than 10% apart names the
  holding (12.46). The limit is wide because the broker's price can be from earlier in the
  day than the close: on the owner's profile every share was within 5%, and the bonds
  were 100 times apart.
- *Why not a fixed 0.01 for bonds alone:* the broker's own figures say which unit it uses,
  and a bond fund priced per share would be wrong at 0.01.

## Risks / Trade-offs

- **[A fund Tiingo does not price]** This happens with a 401(k) trust fund or a share class
  without a public symbol.
  - → It is valued at the broker's price from the nearest refresh or trade on or before
    each day (12.10). Its value is flat between those days.
  - → The 12.18 check still compares totals with balances.
- **[Plaid's activity is incomplete or labels a move oddly]** Past holdings would then be
  wrong.
  - → Each recorded day resets the working back.
  - → Accounts more than 1% off a recorded balance are named on Performance (12.18).
  - → Unknown activity kinds are named, not guessed.
- **[Tiingo learns which symbols are held]**
  - → Only symbols and dates are sent (12.2), over https, and the owner accepted this when
    choosing to include market prices.
- **[The free tier's limits change]**
  - → Only days no one priced are asked for (12.4), at most 45 in any hour (12.5).
  - → Without prices, the app falls back to the broker's prices.
- **[The broker's price and the market close differ]** A broker may price a fund at a
  moment other than the close.
  - → On a day both have, the market close is used (12.10).
  - → A chart can show a step of a few cents where the two meet. No total or return
    changes in a way the owner would notice.
- **[A broker dates its price loosely]** A price with no date takes the refresh day.
  - → The day before may then count as uncovered, costing one request for that symbol.
- **[The "before" lot's term is not known for its first year]**
  - → Counting it as short term gives the higher estimate (12.24).
  - → Its share of the estimate fades as the history grows.
- **[The tax estimate is simplified]** It leaves out wash sales and dividend tax, and uses
  one set of rates.
  - → Every place it shows says "estimated". The rates are the owner's to set.
- **[More data per request]** Working back 730 days on each request.
  - → It is worked out once per request.
  - → Decision 6 puts it at tens of milliseconds. If a real profile proves slow, a
    per-request cache keyed on the profile's save time can be added without changing any
    figure.
- **[Second outside host]** A new place data goes.
  - → GET only, on the allow list with its reason, checked by `tests/test_privacy.py`.
  - → Contacted only during a refresh the owner asked for (12.3).

## Migration Plan

- **The upgrade.** The layout goes from 3 to 4 the next time a profile is opened, after the
  safety copy, as for layout 3. It only adds tables, one empty column and the starting tax
  rates. An older version of the app ignores them.
- **The key.**
  - The owner makes a free Tiingo account and adds the key with
    `uv run python -m tools.set_tiingo_key`.
  - The tool asks for the key without showing it and stores it in Credential Manager as
    `tiingo-key`. The key never passes through the conversation or a file.
  - Until the key is added, refreshes say prices were not read, and values use the broker's
    prices.
- **The first refresh with the key** reads about 730 days for each symbol, one request
  each. The owner's profile holds 63 symbols, so the first full read takes two refreshes
  an hour apart. After that only missing days are asked for (Decision 2).
- **Activity that arrived late** is read by the next refresh, which asks Plaid for the full
  730 days. Past holdings are then rebuilt from it, so some accounts gain history.
- **Going back** means restoring the safety copy made before the upgrade, and taking the
  host off the allow list.

## Open Questions

- Which of the owner's funds Tiingo prices. *Answered at the first real refresh,
  2026-12-14:* 1 symbol was not known to Tiingo. The count goes in the inspection
  checklist. The broker's prices cover it, so no design changes.
- Whether Plaid holds investment activity older than what the first refresh stored.
  *Answered 2026-12-14 by a count-only check on the owner's PC:* one connection has 445
  items at Plaid and 61 in the profile. Every refresh now reads 730 days (Decision 5,
  10.17).
