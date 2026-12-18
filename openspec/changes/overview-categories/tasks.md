# Tasks

This change is small enough to build without helpers. The plan merges on its own. The build goes in a new branch and pull request once the owner says to apply it.

The plan pull request holds `test.todo` entries for the two tests the spec names, so the requirements check passes before they are written.

## 1. The engine's answer

- [x] 1.1 Test first, then add `to_sort_count` and `latest_to_sort` to the Overview's answer (design Decision 1). Verify with a new test in `tests/test_cash_flow_api.py`, `test_overview_counts_what_is_to_sort_as_the_register_does`:
  - on the demo, the count equals the Register's `to_sort` for all accounts;
  - `latest_to_sort` holds the newest 10 of the Register's To sort list, in order;
  - after a category is saved for one of them, both drop by one.
- [x] 1.2 Add both fields to the `Overview` type in `ui/src/api/client.ts` and to the sample in `ui/src/fixtures/sample.ts`. Verify that `npx tsc --noEmit` passes.

## 2. The picker

- [x] 2.1 Test first, then build `ui/src/components/CategoryPicker.tsx` with its CSS module (Decisions 2 to 4). Verify with a new `ui/src/components/CategoryPicker.test.tsx`:
  - a click opens the list; a pick calls `onPick` once with the category and the box's state;
  - Down, End and Enter pick the last category; Escape closes with no call and puts the focus back on the button;
  - a letter jumps to the next category starting with it;
  - `aria-expanded`, `aria-haspopup`, `aria-activedescendant` and the named groups are set;
  - picking the current category with the box unticked closes with no call;
  - ticking the box shows the reach line for the active category ("No other transactions change", "1 other transaction changes too", "4 other transactions change too");
  - for a transaction to sort the button reads "Choose a category" and the list offers no "To sort";
  - with no groups yet, the button is plain text.
- [x] 2.2 Add `CategoryPicker.stories.tsx`: closed, closed and to sort, open with a long group, and open with the box ticked. Verify that the stories test passes and that the open stories show no text over text.

## 3. The Overview

- [x] 3.1 Test first, then put the picker in `TransactionsTable`'s Category column when given `groups` and `onSave`, with the highlighted rows to sort (Decision 5). Other users of the table are unchanged. Replace the `test.todo` with `ui/src/screens/OverviewScreen.test.tsx::changes a category in the transactions list`, covering the four scenarios of 11.38.
- [x] 3.2 Test first, then add the note, the "Only to sort" box and the focus rule after a save (Decisions 3 and 5). Replace the `test.todo` with `ui/src/screens/OverviewScreen.test.tsx::marks and lists the transactions to sort`, covering the four scenarios of 11.39.
- [x] 3.3 In `ui/src/SignedIn.tsx`, load the categories for the Overview and pass `groups`, `onReach` and `onSave`; the save goes through `setTransactionCategory`, then `changed` (Decision 6). Verify with a test in `ui/src/SignedIn.test.tsx` that a pick on the Overview sends one `PUT` to `categories/transactions/{id}` and asks the Overview again.
- [x] 3.4 Update `OverviewScreen.stories.tsx`: some to sort, none to sort, and "Only to sort" ticked. Verify that the stories test passes.

## 4. Docs, checks and look

- [x] 4.1 Update the docs:
  - the OverviewScreen row and a new CategoryPicker row in `docs/style-guide.md`;
  - the Overview row in `docs/screen-map.md` (round 9, option B revised, 2026-12-17; option A set aside);
  - `/api/overview` in `docs/local-api.md`;
  - the new component in `docs/feature-docs.toml`.

  Verify that the feature-docs and requirements checks pass.
- [x] 4.2 Verify that `uv run pytest`, `ruff check`, `npm test`, `npm run build` and `npm run test:fill` at both sizes all pass, with no known gap and no overlapping text.
- [x] 4.3 Screenshot the Overview in the demo at both sizes: closed, with a picker open, and with "Only to sort" ticked. Walk it by keyboard: open a picker, move, Escape; open, tick "every time", pick. Verify that it matches board B2 and that no text overlaps.
- [ ] 4.4 Run the CI checks on the build pull request (Checks, Window, Secret scan). Verify that all are green.
- [ ] 4.5 Remind the owner of the in-person check at 3840×2160: sort one transaction from the Overview, once and every time for its vendor.
