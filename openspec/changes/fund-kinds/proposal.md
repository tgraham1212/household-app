# Proposal

## Why

Investments › Holdings' "What it is in" panel sorts the money by the kind the bank connection gives each security: Cash, Funds, Single stocks, Bonds, Other. Most retirement money lands in "Funds", which says little: a bond index fund and an international fund both show as Funds. The bank connection does not say what a fund holds, so the owner will set it once for each fund (#77). The owner picked the screens in mock-up round 11 on 2026-12-18: Holdings option C as revised, and Settings option B.

## What Changes

- **The owner sets each fund's kind.** Settings › Account kinds gains a second table, "Funds", below the accounts. It lists each security the bank calls a mutual fund or an ETF that is held today, with its symbol, name, accounts, value and the bank's label. Its Kind list offers:
  - "As reported: Funds", the bank's kind and the starting value;
  - US stocks, International stocks, Bonds, Cash or Other;
  - "Split by share", which shows whole-percent boxes for US stocks, International stocks, Bonds and Cash. The boxes must add up to 100.
  The choice is kept in the encrypted profile, and later refreshes keep it. There is no "Mixed" kind: a target-date or balanced fund is split by share (owner, 2026-12-18). There are no kinds guessed from fund names.
- **What it is in, against the account types.** The panel shows each kind's value and share for All, Retirement and Brokerage, as a table with a thin stacked bar per column above it. The kinds are Cash, US stocks, International stocks, Single stocks, Bonds and Other, largest first by All. A fund not yet set stays under "Funds". A split fund counts under each of its kinds by its share. The panel follows the All / Retirement / Brokerage filter: with one type chosen, it shows that column alone. It moves to the full width below "Gain by holding", which also takes the full width.
- **Colours** come from the app's category colours, chosen to pass the colour check:
  - Cash: grey;
  - US stocks: blue;
  - International stocks: coral;
  - Single stocks: ochre;
  - Bonds: teal;
  - Other and Funds: the remaining category colours.
- **The demo** gives its four funds invented kinds, so the panel shows the finer split there too.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `investments`: 12.49 now splits by the owner's kinds against the account types. Three requirements are added:
  - 12.60, the owner sets each fund's kind in Settings;
  - 12.61, a split fund counts by its shares;
  - 12.62, a split must add up to 100.

## Impact

- **Engine:**
  - A new migration, `010_fund_kinds.sql` (layout 10), holds the owner's kind and shares for each fund.
  - `engine/household/investments/views.py`: the Holdings answer's kinds become one set of kinds per column (All, Retirement, Brokerage).
  - A new module for the Funds list and for setting a fund's kind.
  - Two routes: `GET /api/funds` and `PUT /api/funds/{security_id}/kind`. Both are local; nothing outside the PC is contacted.
  - `engine/household/demo.py`: the demo funds' kinds.
- **Screen:**
  - `HoldingsScreen.tsx`: "What it is in" redrawn; "Gain by holding" goes full width.
  - `AccountKindsScreen.tsx`: the Funds table and the split boxes.
  - `SignedIn.tsx`: loads the funds and sends the choices.
  - `api/client.ts`, the sample answers, and the tests and stories.
- **Docs:**
  - `docs/calculations.md` (Calc 13, the kinds);
  - `docs/investments.md`;
  - `docs/local-api.md`;
  - `docs/profiles.md` (layout 10);
  - `docs/screen-map.md` (the round 11 picks).
- **Checks:** the screen-fill check measures Holdings and Settings › Account kinds as they change. The layout tests gain layout 10.
