# Proposal

## Why

Two charts carry too much writing.

- **Projections › Monthly, "Cash over the next 12 months" (#67).**
  - The chart writes the names of the bills due less often than monthly beside the line.
  - On the owner's profile several such bills fall in the same months. Their names run into each other, and one runs under the month axis.
  - The demo has too few of these bills to show it.
- **Assets › Net worth (#34).**
  - Under the line, each account held at its earliest balance gets a sentence of its own (requirement 13.28).
  - On the owner's profile that is 8 sentences: about a third of the chart's height, pushing the rest of the screen down.

On 2026-12-17 the owner chose a fix for each from the round 9 mock-ups on the design canvas (page "Round 9", rows 7 and 8). This is the third of four changes that build round 9 (epic #51).

## What Changes

- **Cash over the next 12 months (#67, option C).**
  - No bill names are written on the chart.
  - A month with bills beyond the usual month (those due less often than monthly) gets a ringed dot on the line, sized by those bills' total.
  - One short key above the chart says what the dots mean.
  - The box that follows the pointer names the month, its cash, each of those bills with its amount, and their total.
  - The demo gains a second yearly bill with a long name in August, beside the cabin booking, so a crowded month shows on the demo.
- **Net worth (#34, option B).**
  - The sentences under the line go.
  - The line is drawn dashed up to the last day an account is held at its earliest balance. A mark there reads "every balance known from" that day.
  - One short key under the chart, "Some accounts held flat before their first known balance", stands for the dashed part.
  - Pointing at the dashed part, or at the key, names each account held and the day it is worked out from. The key can be reached by keyboard and read by a screen reader.
  - A home held at today's value because its ZIP code has no index keeps its one sentence. "Home values: Zillow" stays.
- **A check of #34's notes on the owner's profile.**
  - On 2026-12-15 investment accounts were named as held until the last month end, though their rebuilt histories went back to December 2024. A loan was held because its payment was not known.
  - Both may have been fixed since (the histories now reach Net worth; #14 added loan details). A counts-only script, run by the owner, confirms it. If not, the cause is fixed in this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `projections`: a new requirement, 14.21, for how the cash chart marks the months with bills beyond the usual month.
- `assets`: requirement 13.28 changes from a sentence for each held part to a dashed stretch of the line, one key, and the names when pointing at it.

## Impact

- **Screen:**
  - `ui/src/charts/CashAhead.tsx`: `placeNames`, `nameWidth` and `NAME_ROWS` go; dots sized by a month's total; a key; a new pointer box.
  - `ui/src/charts/NetWorthLine.tsx`: an optional held stretch, drawn dashed with its mark. Accounts uses the same chart and passes none.
  - `ui/src/screens/NetWorthScreen.tsx`: the key with the names; `heldText` used only for a home with no index.
  - `ui/src/screens/MonthlyScreen.tsx`: the title and key.
  - Tests in `ui/src/charts/charts.test.tsx`, `ui/src/screens/NetWorthScreen.test.tsx` and `ui/src/screens/MonthlyScreen.test.tsx`; stories for both charts.
- **Engine:**
  - `engine/household/demo.py`: one yearly bill in August. Tests that count the demo's bills or check its balances follow.
  - The engine's answers do not change. The held parts already give each name and its first worked-out day.
- **Docs:** the CashAhead, NetWorthLine and NetWorthScreen rows in `docs/style-guide.md`; Calc 17 (the held stretch) in `docs/calculations.md`; `docs/screen-map.md`.
- **Real data:** one counts-only script in the session scratch folder, run by the owner. It skips the demo profile and prints no names or amounts.
