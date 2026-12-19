# Design

## Context

See proposal.md for why. The current state:

- A refresh writes each security into `securities` by the bank's own id (`source_id`), updating the row in place. A security keeps its row id across refreshes, and no code deletes securities.
- The bank's kind is a free-text `securities.kind` ("mutual fund", "etf", "equity", "fixed income", "cash", ...). `investments/views.py` maps it to Cash, Funds, Single stocks, Bonds or Other (`_kind_of`), with `cash_like` securities counted as cash. `_kinds()` builds one list of kinds for the accounts chosen, in `figures.kinds`.
- The Holdings answer is built for a choice of accounts: `all`, `retirement` or `brokerage` (`_Held.chosen`). Each account's type comes from `investment_accounts.type_of`.
- Account kinds already has an owner's choice that refreshes keep (requirement 10.10). There, the choice is a flag on the account row.
- The mock-ups the owner chose are on the design canvas, round 11: `R11-Hold-C2` (Holdings) and `R11-Kinds-B` (Settings › Account kinds).

## Goals / Non-Goals

**Goals:**
- The owner's kind or split for each fund is stored in the encrypted profile, read by Holdings, and kept by every refresh without changing the refresh code.
- "What it is in" adds up exactly: each column's kinds sum to that column's value, and the All column is the sum of the type columns, to the cent.

**Non-Goals:**
- Kinds for single stocks or bonds. They keep the bank's kind.
- Fund look-ups from outside the PC: nothing is fetched to learn what a fund holds.
- Kinds anywhere other than "What it is in". Performance, Trades and Projections do not use kinds.

## Decisions

### 1. A table of its own, keyed by security

Migration `010_fund_kinds.sql` (layout 10) adds:

```sql
CREATE TABLE fund_kinds (
    security_id  INTEGER NOT NULL REFERENCES securities (id),
    kind         TEXT    NOT NULL CHECK (kind IN ('us_stocks', 'international_stocks', 'bonds', 'cash', 'other')),
    share        INTEGER NOT NULL CHECK (share BETWEEN 1 AND 100),
    PRIMARY KEY (security_id, kind)
);
```

A fund with no rows follows the bank's kind. A single kind is one row at 100. A split is one row for each kind with a share above 0, and the rows add up to 100. The engine checks that total when it writes, because a check in SQLite cannot span rows.

*Alternative:* columns on `securities`, like `kind_set_by_owner` on `accounts`. Rejected: a split needs several values, and the refresh code writes `securities` rows. A separate table needs no change to the refresh, and the choice survives every refresh because the security's id never changes.

### 2. What counts as a fund

A security is listed in Settings when both of these hold:
- the bank calls it a mutual fund or an ETF (the same reading `_kind_of` uses), or the owner has set a kind for it;
- it is held today in an investment account, and is not `cash_like`.

The second half of the first rule keeps a fund listed, so it can be changed back, if the bank later calls it something else. A fund sold and bought again keeps its stored choice. The list is ordered largest value first.

### 3. A split is divided per holding, in cents, largest remainder

Each account's value of a split fund is divided by the shares:
- each part is first rounded down to the cent;
- the cents left over go one at a time to the parts with the largest remainders;
- ties go in the order US stocks, International stocks, Bonds, Cash.

Dividing per account, not per total, makes the Retirement and Brokerage columns exact, and makes All their sum. The rule goes into `docs/calculations.md` (Calc 13).

### 4. The Holdings answer gives one set of kinds per column

`figures.kinds` is replaced by `figures.what_it_is_in`: a list of columns, each with:
- `type`: `all`, `retirement` or `brokerage`;
- `value`;
- `kinds`: each with its kind, value and share, the share to 0.1% as today.

The columns:
- **All chosen, and the accounts are of both types:** All, Retirement, Brokerage.
- **All chosen, and the accounts are all of one type:** All alone.
- **Retirement or Brokerage chosen:** that column alone.

The kinds are cash, us_stocks, international_stocks, single_stocks, bonds, funds and other:
- every column lists them in the All column's order, largest first, ties in that fixed order;
- a kind with nothing in a column is left out of that column, and the screen shows an empty cell;
- a kind with nothing in All is left out everywhere.

Each column's cash is the cash of that type's accounts.

*Alternative:* a separate route for the panel. Rejected: the Holdings answer already reads every account and holding once, and the panel must agree with the list above it.

### 5. Two local routes for Settings

- `GET /api/funds`: the funds of Decision 2. Each has its security id, symbol, name, accounts (names), value, the bank's label, and the owner's choice: none, one kind, or the split's shares.
- `PUT /api/funds/{security_id}/kind`: the body is one of these:
  - `{ "kind": "bonds" }`: one kind;
  - `{ "kind": null }`: back to the bank's kind;
  - `{ "split": { "us_stocks": 54, "international_stocks": 36, "bonds": 10, "cash": 0 } }`: a split.

  A split must be whole numbers from 0 to 100 adding up to 100, or it is refused with "Shares add up to 100%." and nothing changes (12.62). A split with one share of 100 is stored as that kind. Each change is one `profile.change()`, with no safety copy, as setting an account's kind has none.

Both routes are local and send nothing outside the PC.

### 6. The screens

**Holdings.**
- "Gain by holding" and "What it is in" each take the full width, one above the other, as on `R11-Hold-C2`. The `grow="row"` pairing of fuller-views goes away.
- "What it is in" has:
  - one labelled stacked bar per column;
  - a table with a heading for each column (its name and value) and Value and Share beneath it;
  - one row per kind;
  - a Total row.
- Shares are shown as whole percents, as today.

**Account kinds.**
- A second panel, "Funds", with "N funds" on the right, below the accounts table, as on `R11-Kinds-B`.
- The Kind list offers "As reported: Funds", the five kinds and "Split by share". Choosing a kind sends it at once, as the account lists do.
- Choosing "Split by share" shows four whole-number boxes under the row:
  - US stocks, International stocks, Bonds and Cash;
  - they start at 0, or at the stored shares;
  - "Shares add up to 100%" sits in small text beside them, in the warning colour while they don't.
- The split is sent only when the boxes add up to 100. After a change, Holdings asks again.

### 7. Colours, from the app's tokens

| Kind | Token |
|---|---|
| Cash | `mark-muted`, as today |
| US stocks | `category-1` |
| International stocks | `category-7` |
| Single stocks | `category-3`, as today |
| Bonds | `category-2`, as today |
| Funds (not yet set) | `category-6` |
| Other | `category-5` |

The five category colours of the everyday kinds (blue, coral, ochre, teal, magenta) pass the palette check against the dark surface: every pair is apart by 15 or more for normal vision, and 7.8 for colour-blind readers.

Three pairs are weak (measured again when built, 2026-12-18):
- Cash's grey beside US stocks' blue, a pairing today's screen already has (grey beside the blue of Funds);
- Other's olive beside Single stocks' ochre, for everyone;
- Funds' magenta beside Cash's grey, for red-green colour-blind readers. Funds lasts only until each fund is set; giving it olive instead would put it beside Single stocks' ochre, weak for everyone.

The table names every kind beside its swatch, and the bars keep a 2-pixel gap between segments. Other is rare: derivatives, crypto and loans held in an investment account.

### 8. The demo's funds

The demo sets its four funds:
- the total stock index fund: US stocks;
- the international index: International stocks;
- the bond index: Bonds;
- the small cap value ETF: US stocks.

The panel then shows the finer split in the demo. No demo fund is split; the tests cover splits.

### 9. Tests

- `tests/test_fund_kinds.py` (new) covers the routes, the rules of Decisions 2, 3 and 5, and a refresh keeping the choice, using the fake Plaid that `tests/test_refresh.py` uses.
- `tests/test_holding_lines.py` covers the columns and the kinds.
- The screen tests cover the panel and the Funds table.
- The layout tests gain layout 10.

## Risks / Trade-offs

- **[A fund's mix drifts, as a target-date fund's does over the years]** → The split is the owner's figure and stays until changed. The Funds table shows it, so it can be revised.
- **[A bank sends a fund's kind in other words]** → The listing reuses the one reading of the bank's kind that Holdings already uses, so both always agree.
- **[Three columns may not fit at the smaller window size]** → The panel takes the full width. The screen-fill check measures it at 1280 × 800 and 2560 × 1440, and names any overlap.
- **[The weak colour pairs]** → See Decision 7. If the owner's own data shows Other often, revisit it then.

## Migration Plan

Layout 10 adds an empty table: every fund starts at "As reported: Funds", exactly as today. Rolling back to an older app is not supported once a profile is at layout 10, as with every layout change. The backup copies from before the upgrade remain.
