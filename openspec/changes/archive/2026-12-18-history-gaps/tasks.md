# Tasks

This change is small enough to build without helpers. The plan merges on its own. The build goes in a new branch and pull request once the owner says to apply it.

The plan pull request holds placeholders for the tests the specs name, so the requirements check passes before they are written:
- Python tests that skip, saying they are planned;
- `test.todo` entries on the screen side.

Every engine test uses invented data only. The demo's figures must not move, except where a rule says so; the demo profile test checks that.

## 1. Prices from trades, and the first known price

- [x] 1.1 Test first, then price a buy, sell or share transfer with no price from its amount over its shares, per unit held (design Decision 2, 12.44). Verify by adding the "A buy with no price" scenario to `tests/test_investment_returns.py::test_broker_prices_come_from_trades`.
- [x] 1.2 Test first, then give every holding with no earlier price its first known price, and record which days used it (Decision 6, 12.10). Verify:
  - by adding the "A fund priced only later" scenario to `test_value_on_a_day`;
  - the bond scenario still gives 1,968.00 USD.
- [x] 1.3 Test first, then leave estimated days out of returns (Decision 6, 12.54). Verify with `tests/test_investment_returns.py::test_returns_use_no_estimate`: a fund priced only from 2025-12-15 gives returns that start on 2025-12-15.
- [x] 1.4 Update Calc 10 in `docs/calculations.md`: the price from amount and shares, and the first known price as an estimate. Verify that the calculations-doc check passes.

## 2. Rebuilding the past

- [x] 2.1 Test first, then give items with shares and no holding named to an account's only holding (Decision 1, 12.50). Verify with `tests/test_investment_returns.py::test_items_with_no_holding_belong_to_the_only_holding`, covering its three scenarios.
- [x] 2.2 Test first, then count shares on a deposit or contribution as shares put in (Decision 3, 12.51). Verify with `test_shares_with_a_deposit_are_put_in`: 5 shares in, cash unchanged, 150.00 USD put in.
- [x] 2.3 Test first, then stop shares at 0 and record the first such day per account (Decision 4, 12.52). Verify with `test_past_shares_never_go_below_zero`, using the "A sale never sent" scenario.
- [x] 2.4 Test first, then hold no shares of a security before its listing day (Decision 5, 12.53). Verify with `test_a_stock_is_not_held_before_it_is_listed`, covering:
  - both scenarios;
  - a profile with no benchmark prices, which is unchanged.
- [x] 2.5 Update Calc 11 in `docs/calculations.md` with the four rules. Verify that the calculations-doc check passes, and that `tests/test_demo_profile.py` still passes with the demo's figures unchanged.

## 3. Net worth

- [x] 3.1 Test first, then count estimated days as held, worked out from the first known day, and count an empty investment account as 0, not held (Decisions 6 and 7; 13.28, 13.31). Verify:
  - with `tests/test_net_worth_history.py::test_an_empty_investment_account_counts_as_0`;
  - with a new case in the existing held-parts test, where a fund valued at its first known price is named "before 15 Dec 2025".
- [x] 3.2 Change the key to "Some accounts estimated before their first known figures" and the mark to "every figure known from {day}" (13.28). Verify that `ui/src/screens/NetWorthScreen.test.tsx::draws the held stretch dashed and names it when pointed at` and the mark test in `ui/src/charts/charts.test.tsx` pass with the new words.
- [x] 3.3 Update the docs: Calc 17 (Net worth over time) in `docs/calculations.md`, for estimates and empty accounts; the Net worth row in `docs/assets.md`; and the Net worth row in `docs/screen-map.md`. Verify that the feature-docs and calculations-doc checks pass.

## 4. The edge check and the end figure

- [x] 4.1 Test first, then add the edge rule to `ui/e2e/measure.ts` and `ui/e2e/screen-fill.spec.ts` (Decision 9, 7.24), with its own empty list in `ui/e2e/known-gaps.json`, before the end figure changes. Replace the `test.todo` with `no text runs past the edge of its chart`. Verify that it fails on the Accounts chart at 1280 × 800, naming the cut-off figure.
  - Found when built: in today's demo the figure fits at both sizes (it ends 22 px inside the chart at 1280 × 800), so the rule passes. With the room made 50 px too small for one run, it failed at both sizes, naming "$44,854.53" on Accounts and "$72,510" on Projections › Monthly.
- [x] 4.2 Test first, then measure `endLabelRoom` with a canvas in the label's font, falling back to the old guess, and add `formatLatest` to `NetWorthLine` (Decision 8, 7.25). Replace the `test.todo` with `ui/src/charts/charts.test.tsx::writes the latest figure without cents, with room for it`: with a stubbed canvas, the room covers the measured width plus the offset; with no canvas, it is the old guess.
  - Changed when built: measured in a hidden SVG text with the charts' `figures` class, not a canvas, which cannot draw figures of equal width (Decision 8). The test stubs the SVG measure instead of a canvas.
- [x] 4.3 Pass `formatLatest` with whole units from `ui/src/screens/AccountsScreen.tsx` (`formatMoneyWhole`, new, tested in `ui/src/format/money.test.ts`). Verify:
  - with a case in `ui/src/screens/AccountsScreen.test.tsx`: the end figure reads "$44,855" and the box that follows the pointer "$44,854.53";
  - the edge rule from 4.1 now passes at both sizes.
- [x] 4.4 Update the docs:
  - rules 7.24 and 7.25, and the new failure message, in the screen check section of `docs/style-guide.md`;
  - the NetWorthLine row there, and the held-stretch words on it and on the Net worth screen row, brought up to "every figure known" and "estimated" (from tasks 3.2 and 3.3).

  Verify that the feature-docs check passes.

## 5. Checks and the owner's profile

- [x] 5.1 Verify that `uv run pytest`, `ruff check`, `npm test`, `npx tsc --noEmit`, `npm run build` and `npm run test:fill` at both sizes all pass, with no known gap, no overlap and no text past a chart's edge.
- [x] 5.2 Screenshot Assets › Net worth and Assets › Accounts in the demo at both sizes. Verify that the end figure is whole and inside the chart, and that the dashed stretch and its key read as designed.
- [x] 5.3 Ask the owner to run `held_check2.py`, `held_check4.py` and `held_check5.py` on their profile, with counts and months only. Verify:
  - account 4 is dashed only before December 2025;
  - account 2 is no longer named;
  - no rebuilt shares are below 0;
  - account 1 is not held before its listing month.
  - Found when run (held_check6.py and held_check7.py, which ask the engine itself): account 2 is empty, counted as 0 and not named; account 3 names 1 holding below 0 (latest m21), with no share count still below 0; account 1 shows none of its 4 later-listed stocks before listing; account 4 now has every figure known, with no dashed stretch at all. But account 1 was estimated for the whole period, from one bond priced only in the latest month. The owner chose to count a bond's carried-back price as known again (Decision 6, 12.10). Run again after that: account 1 has no estimated months and is no longer held; account 3 is estimated only until m12.
- [x] 5.4 Run the CI checks on the build pull request (Checks, Window, Secret scan). Verify that all are green.
- [x] 5.5 Remind the owner of the in-person check at 3840 × 2160: Net worth's line and key, and the Accounts figure for a large account.
