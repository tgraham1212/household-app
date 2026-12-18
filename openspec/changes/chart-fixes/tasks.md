# Tasks

This change is small enough to build without helpers. The plan merges on its own; the build goes in a new branch and pull request once the owner says to apply it.

The plan pull request holds `test.todo` entries for the two tests the specs name, so the requirements check passes before they are written.

## 1. Cash over the next 12 months (#67)

- [x] 1.1 Test first, then size the month dots by their bills' total (design Decision 1). Remove `placeNames`, `nameWidth`, `NAME_ROWS`, the names on the chart and their two tests (Decision 2). Verify with `ui/src/charts/charts.test.tsx::marks the months with bills beyond the usual by their total`:
  - no bill name is written in the chart;
  - a month of 4,150.00 has a larger dot than one of 186.00;
  - the four 186.00 months' dots are the same size;
  - no dot has a radius under 4.
- [x] 1.2 Test first, then give the chart its own pointer box (Decision 2): the month, "Cash" with its figure, each bill with its amount as money out, and "Beyond the usual month" with the total. Verify in the same test, by pointing at August in the spec's case: the box reads cash 77,066.00, both bills and -4,150.00.
- [x] 1.3 Add the key above the chart (Decision 3), shown only when a month has bills. Verify with `ui/src/screens/MonthlyScreen.test.tsx::shows the usual month, the cushion, cash ahead and one-time costs`, which gains the key's words.
- [x] 1.4 Update `CashAhead.stories.tsx` with a crowded case (5 bills with long names in 3 months next to each other). Verify that the stories test passes and that the story shows no text over text.

## 2. Net worth's held stretch (#34)

- [x] 2.1 Test first, then add the optional dashed stretch and its mark to `NetWorthLine` (design Decision 4): the edge cases where the day is at or before the first month end, or after today. Verify with `charts.test.tsx` cases for a day inside, before and after the line, and that the Accounts balance chart's tests pass unchanged.
- [x] 2.2 Test first, then replace the held sentences with the key and its box (Decision 5): pointing, focus, press, Escape; `aria-expanded` and `aria-controls`; "throughout" for a part held throughout; the home with no index keeps its sentence. Also add the held names to the pointer box of each month end still held. Replace the test "names the parts held at an earliest balance" with `ui/src/screens/NetWorthScreen.test.tsx::draws the held stretch dashed and names it when pointed at`, covering the spec's five scenarios.
- [x] 2.3 Update the Net worth stories: nothing held, 1 held, 8 held, and a home with no index. Verify that the stories test passes.

## 3. The demo's crowded August

- [x] 3.1 Test first, then add the yearly tuition bill to `engine/household/demo.py` (design Decision 6). Verify with `tests/test_demo_profile.py`: Recurring finds it as yearly, and Projections' cash ahead holds August 2027 with both the tuition and the cabin.
- [x] 3.2 Run every engine and screen test. Update only the expected figures that read the demo's balances or bills, and check each by hand against the new bill. Verify that `uv run pytest` and `npm test` pass.

## 4. #34's notes on the owner's profile

- [x] 4.1 Write the counts-only script (design Decision 7) in the session scratch folder. Run it on the demo profile's copy in a temporary folder only, to check that it runs and prints no names or amounts.
- [x] 4.2 Ask the owner to run it on their profile, and record the counts on #34 (by kind and months, never names). If an investment account with a history is still held, or the loan with a known payment, find the cause and fix it test first in `tests/test_net_worth_history.py`. If neither is still held, say so on #34.
  - Done 2026-12-18: the loan is no longer held. Accounts 1, 3 and 4 are held because one holding in each has no price for part of the period; account 2 is empty and unused. The owner chose to merge this change and handle the pricing as its own change, #83.

## 5. Docs, checks and look

- [x] 5.1 Update the docs:
  - the CashAhead and NetWorthLine rows and the NetWorthScreen row in `docs/style-guide.md`;
  - Calc 17 in `docs/calculations.md` (the day the held stretch ends);
  - `docs/screen-map.md`: the two charts marked as framed in round 9, and the boards not chosen set aside.

  Verify that the feature-docs and calculations checks pass.
- [x] 5.2 Verify that `uv run pytest` (the requirements check included), `ruff check`, `npm test`, `npm run build` and `npm run test:fill` at both sizes all pass, with no known gap and no overlapping text.
- [x] 5.3 Screenshot Projections › Monthly and Assets › Net worth in the demo at both sizes. Walk them by keyboard: move along the cash chart's months, and open and close the held key. Verify that each matches its board and that no text overlaps.
- [x] 5.4 Run the CI checks on the build pull request (Checks, Window, Secret scan). Verify that all are green.

## Workflow follow-up

- Open the plan pull request; the owner reviews and merges it on its own.
- When the owner says to apply it, build on a new branch with its own pull request, which closes #67 and #34.
- Remind the owner of the in-person check at their own window size (3840 × 2160, nearly maximized).
- After the build merges, archive the change, then plan change 4 (Overview categories, #18).
