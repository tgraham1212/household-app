# Design

## Context

See proposal.md for why. What the code does today:

- **Rebuilding an account's past** (`engine/household/calculations/holdings_history.py`, Calc 11).
  - `rebuild` walks back from the latest refresh, undoing each day's items with `effect()`.
  - An item with no `security_id` changes no shares: `effect()` treats it as cash, and the undo step skips shares without a security.
  - A day's value is blank when any holding has no price that day (`value()`).
  - Nothing stops a share count going below 0.
- **Prices** (`engine/household/calculations/prices.py`, Calc 10).
  - `PriceBook.close` returns the newest market or broker price on or before a day.
  - A bond with none takes the broker's first price; other holdings get none.
  - `load` reads broker prices from positions, and from buys, sells and non-split transfers whose `price` is above 0. A buy with no price gives none.
- **Market prices** (`engine/household/investments/market.py`). A symbol is first asked for from `today - 730 days` (`FIRST_DAYS`), and so is the benchmark `SPY`. So a symbol whose first close comes well after SPY's first close had no price before it: it was not listed.
- **Net worth** (`engine/household/calculations/net_worth_history.py`).
  - `investment_value` uses the rebuilt value. When that is blank, it uses the earliest recorded balance, marked `held`.
  - `held_parts` lists each account with held days, and the day it is worked out from.
- **Returns** (`engine/household/calculations/returns.py`). The accounts' values are added day by day, and a day with any blank value is blank (line 75). So returns start on the first day every value is known.
- **The end figure** (`ui/src/charts/NetWorthLine.tsx`).
  - `endLabelRoom(text)` guesses 8 px a character plus 24.
  - Net worth's screen also uses it for the chart drawn under the line, so that their months line up.
  - Accounts passes `formatMoney`, which has cents; Net worth passes `thousands` ("$605k").
- **The screen check** (`ui/e2e/measure.ts`) already collects every visible text box, chart labels included, and each chart's outer `svg` with its box.

## Goals / Non-Goals

**Goals:**
- The owner's four accounts are drawn from what is known, with guesses marked.
- Every new rule is general, not written for one account.
- The demo and the existing tests keep their figures, except where a rule says otherwise.

**Non-Goals:**
- Asking Plaid or Tiingo for anything new, or another price source for funds that Tiingo lacks.
- Changing what is stored. Each rule applies when the history is rebuilt, so a later refresh can never undo it.
- Marking estimates on the Investments screens. Returns simply leave them out (12.54).
- Fixing the end figure of any other chart.

## Decisions

### 1. Items with no holding go to the account's only holding, when it has one

- **When.** Every refresh of the account lists exactly one security besides cash, the same one in each. The rule is applied in `load` (Calc 11 input), not when stored.
- **Which items.** Those with no `security_id` that carry shares (a quantity other than 0). An item with no shares, such as a plain deposit, stays cash.
- **Alternatives.**
  - *Fix the import:* Plaid's answer may simply carry no security id. Nothing in the stored row says which, so the rule has to work from what is stored.
  - *Match by price or amount:* there is nothing to match against for a fund with no market price.

### 2. A trade with no price is priced from its amount and shares

- In `prices.load`, a buy, sell or non-split transfer with no price (or 0), an amount and shares gives `|amount| / |shares|`, kept to 6 places, half to even. It is then turned into a price per unit held, as other broker prices are (12.45).
- `effect()` already uses the amount for cash, so only the price book changes.
- The query keeps its kinds; only the price's source widens (12.44). With Decision 1, the item's security comes from the only holding.

### 3. A deposit or contribution with shares brings shares in

- In `effect()`, kind `cash` with subkind in `PUT_IN` and a quantity other than 0, and a security (from Decision 1), gives `Effect(shares=quantity, put_in=|amount|)`, with no cash.
- This matches what `buy`/`contribution` already does.
- Without shares it stays cash put in, as now.

### 4. Shares stop at 0, and the day is named

- **The floor.** In the walk back, after undoing an item, a security whose count is below 0 is set to 0. The first such day per account is recorded in `History.below_zero`.
- **Why it comes out right.** A sale the broker never sent leaves its money in today's cash. Working back keeps that cash, so dropping the shares to 0 roughly cancels it, and the value stays near the truth.
- **Where it shows.** The account joins the "named" lists, next to the mismatches (12.18). It is not a new screen element.
- **Alternative.** Leaving the value blank. That would draw the account flat again.

### 5. Not held before the listing day

- **The listing day.** It is the symbol's first market close, when that comes more than 7 days after the first close of the benchmark (`SPY`). The 7 days cover weekends and holidays at the start of the asked range.
- **The rule.** After the walk back, the security's count is set to 0 on every day before its listing day. Cash and money put in don't change.
- **Why that is right.** In a spin-off the parent's price drops on the same day, so the account's total is right. For a new listing bought later, the buy's item already brings the shares in.
- **Profile without the benchmark.** With no `SPY` prices the rule does nothing, which keeps the demo and old profiles as they are.

### 6. The first known price, as an estimate

- **The price.** `PriceBook.close` falls back to the security's first known price, market or broker, whichever is earlier, for every holding, not only bonds. It returns whether the price was carried back, through a new method `close_known(...) -> (price, estimated)`, so callers that need the flag get it. `close` keeps its signature.
  - *Changed when built:* a bond's first broker price, carried back, counts as known, as it did before this change: a bond's price changes little. On the owner's profile one bond, 1 to 10% of an account and priced only in the latest month, dashed that account, and most of Net worth's line, for the whole two years (owner, 2026-12-18).
- **The days.** `rebuild` records the days whose value used a carried-back price: `History.estimated`, a set of days. Most accounts have none.
- **Net worth.** `investment_value` returns `Part(value, held=True)` on an estimated day. `held_parts` then lists the account with the first non-estimated day as its "worked out from" day. The dashed stretch, the mark and the key need no new logic.
- **Returns.** `returns.py` treats an estimated day as blank, so Performance starts where it does today, or earlier only through Decisions 1 to 5, which give known values (12.54).
- **The words.** The key changes to "Some accounts estimated before their first known figures" and the mark to "every figure known from {day}". The naming of each account ("{name}, before {day}") stays.

### 7. An empty investment account is 0

- In `net_worth_history.py`, an investment account with no positions, no activity and only zero balances returns `Part(0)` on every day, never held.
- A zero balance with positions or activity is not empty, and follows the other rules.

### 8. The end figure is measured

- **Measuring.** `endLabelRoom(text)` keeps its signature. It measures the text as the chart draws it: in an SVG text with the end label's size (13) and weight (600), inside a drawing with the charts' `figures` class, so it has the page's font and figures of equal width. The drawing is put in the page only while it is measured. It adds the label's offset (10) and a margin (8).
  - *Changed when built:* the plan measured with a canvas. A canvas cannot draw figures of equal width (`font-variant-numeric: tabular-nums`), so it measured "$72,510" at 41.8 px where the chart draws 49.6 px, and the new edge rule failed on Projections › Monthly.
- **When the page cannot measure,** as in jsdom, it falls back to the old guess, so it never returns less than before.
- **Accounts.** It passes a new `formatLatest` prop for the end figure: `formatMoneyWhole`, new in `ui/src/format/money.ts`, which writes whole units with the currency ("$44,855"), rounding as `formatWholeUnits` does. `formatValue` stays for the box that follows the pointer, so cents show there. `NetWorthLine` uses `formatLatest ?? formatValue`, so Net worth is unchanged.

### 9. The edge rule in the screen check

- `measure.ts` already returns the visible text boxes. Each gains the box of its outermost `svg`, when it has one.
- A new test, `no text runs past the edge of its chart`, fails when a text box ends more than 1 px outside its chart's box. It names the view, its choice, the window size and the start of the text.
- It runs over the same views and sizes as `no text overlaps other text`. It has its own list in `ui/e2e/known-gaps.json` (a new key), which starts empty.
- Text outside any `svg` (HTML labels beside a chart) is not checked by this rule. The overlap rule still covers it.

## Risks / Trade-offs

- **[A second holding not yet in any refresh]** → Decision 1 could hand a new fund's buys to the old fund. *Mitigation:* the rule needs every refresh to list the same one security, and 12.46 names a holding far from the broker's value on refresh days.
- **[Implied prices from fees]** → An amount that includes a fee gives a slightly higher price. *Mitigation:* the error is the fee's share, well under 12.46's 10%, and positions overrule trades on refresh days.
- **[The listing rule and a ticker change]** → A renamed symbol whose market history starts at the rename would drop its shares before it. *Mitigation:* the old symbol's shares are their own security, so the total holds when the broker reports the change as two items. If it does not, the account is named by 12.18 on a refresh day.
- **[Estimates hide a missing price]** → A carried-back price can look like a real value. *Mitigation:* the dashed line and the key name every such account and day.
- **[Fonts not yet loaded]** → If the web font has not loaded when measured, the width comes from the fallback font. *Mitigation:* the margin, and the new screen check catches any figure still cut off.

## Migration Plan

Nothing is stored differently, so there is nothing to migrate. After the build, the owner runs the counts-only checks (`held_check.py` to `held_check5.py`, in the session scratch folder) to confirm:
- months held per account;
- no negative shares;
- the rebuilt value within 1% of the balance on refresh days.
