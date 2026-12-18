# Proposal

## Why

On Assets › Net worth, 4 of the owner's investment accounts are drawn flat at their earliest balance for part of the 2 years, and one of them for all of it (#83). The owner's counts-only checks of 2026-12-18 found a different cause for each:
- monthly fund buys that Plaid sent with no holding named;
- a sale the broker never sent;
- a stock counted as held before it was listed;
- an empty account.

On Assets › Accounts, the chosen account's chart cuts off its latest figure at the right edge (#82). The automated screen check missed it.

## What Changes

- **Plaid items with no holding named.** When an account's refreshes have only ever listed one holding besides cash, an item that carries shares but names no holding counts as that holding's.
  - A buy with no price is priced at its amount divided by its shares.
  - A deposit that carries shares counts as shares put in, worth its amount.
  - For the owner's monthly fund, December 2025 to today becomes a real line, and its 24 contributions count as money put in.
- **Never below zero shares.** Working back from today never leaves an account holding fewer than 0 shares. Each account and day where it would have done so is named, as a far value is today (12.18).
- **Not held before it was listed.** A stock that the market prices is not held before the market's first price for it, when that price comes well after the market's prices begin.
- **Estimates before the first price.**
  - Before a holding's first known price, its shares are valued at that first price. Until now only bonds were valued this way, and a bond's carried-back price still counts as known.
  - On Net worth those days stay dashed, and the key and the mark speak of estimates, not only of balances held flat.
  - Performance still starts on the first day every value is known, so its returns use no estimate.
- **An empty account counts as 0.** An investment account that has never held anything, has no activity and has a zero balance counts as exactly 0. It is no longer named among the accounts held flat.
- **The end figure on a balance line.**
  - Accounts writes the line's latest figure without cents, as Net worth already does ("$605k").
  - Its room is measured from the text itself, not guessed per character.
  - Pointing at the line still shows the exact figure, with cents.
- **A new screen check.** No visible text may run past the edge of the chart it belongs to, at both window sizes, in the same check as overlapping text.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `investment-returns`:
  - 12.10 (every holding with no earlier price takes its first known price, as an estimate);
  - 12.44 (a trade with no price is priced from its amount and shares);
  - new 12.50 (items with no holding named, in an account with one holding);
  - new 12.51 (shares that come with a deposit);
  - new 12.52 (never below zero shares);
  - new 12.53 (not held before the market's first price);
  - new 12.54 (returns use no estimate).
- `assets`:
  - 13.28 (the dashed stretch and its key name estimates too);
  - new 13.31 (an empty investment account counts as 0 and is not held).
- `visual-style`:
  - new 7.24 (no text runs past the edge of its chart);
  - new 7.25 (a balance line's latest figure is in whole units).

## Impact

- **Engine:**
  - `engine/household/calculations/holdings_history.py`: items given to an account's only holding, shares with a deposit, the floor at 0 shares, the listing day, and the days valued at an estimate.
  - `engine/household/calculations/prices.py`: a trade's price from its amount and shares, and the first known price for every holding.
  - `engine/household/calculations/returns.py`: estimated days are left out.
  - `engine/household/calculations/net_worth_history.py`: estimated days are held parts; an empty account counts as 0.
  - Tests in `tests/test_investment_returns.py` and `tests/test_net_worth_history.py`, with invented data only.
  - The stored data and its layout don't change. Nothing new is asked of Plaid or Tiingo.
- **Screen:**
  - `ui/src/charts/NetWorthLine.tsx` measures the end figure.
  - `ui/src/screens/AccountsScreen.tsx` passes a whole-units end figure.
  - `ui/src/screens/NetWorthScreen.tsx` gets the new key and mark words.
  - Tests in `ui/src/charts/charts.test.tsx` and `ui/src/screens/NetWorthScreen.test.tsx`.
- **Screen check:** `ui/e2e/screen-fill.spec.ts` and `ui/e2e/measure.ts` gain the edge rule; its known gaps start empty.
- **Docs:**
  - Calc 10 and Calc 11 in `docs/calculations.md`;
  - the Net worth row in `docs/screen-map.md`;
  - the NetWorthLine row in `docs/style-guide.md`.
- **The owner's profile:** confirmed after the build with the counts-only checks from the explore, which print months and counts only.
