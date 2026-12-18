# Proposal

## Why

New transactions that wait in "To sort" can be given a category only in Cash flow › Register (#18). The owner looks at the Overview first and wants to label things there, without a trip to the Register each time.

On 2026-12-17 the owner chose option B from the round 9 mock-ups on the design canvas (page "Round 9", last row, revised) and widened it: every transaction on the Overview can have its category changed in place, not only the ones to sort, with smaller controls. This is the last of four changes that build round 9 (epic #51).

## What Changes

- **A category changed in place.**
  - In the Overview's Transactions list, each category becomes a small control: the category's name and an arrow. A transaction still to sort reads "Choose a category" in the accent colour.
  - Choosing the control opens a compact list of the owner's categories under it, by group, with "Every time for {vendor}" beneath the list. Ticked, that line says how many other transactions change too, as in the Register.
  - Picking a category saves it at once, for that transaction alone or, when ticked, for every transaction of the vendor (a vendor rule). The Overview's figures follow.
  - Escape, or choosing elsewhere, closes the list and changes nothing.
- **Transactions to sort stand out.**
  - Rows still to sort are highlighted.
  - The list's note says how many transactions are still to sort, such as "10 most recent, 3 to sort".
  - An "Only to sort" box, shown while something is to sort, lists the 10 latest transactions still to sort in place of the 10 latest of all.
- **Nothing else changes.** The Register keeps its panel and its Save button. A category can be set back to "To sort" only from the Register.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `overview`: two new requirements. 11.38: a transaction's category is changed in place on the Overview. 11.39: the transactions to sort are highlighted, counted and can be listed on their own.

## Impact

- **Screen:**
  - A new component, `ui/src/components/CategoryPicker.tsx`: the small control and its compact list, with the "every time" line.
  - `ui/src/screens/OverviewScreen.tsx` and `ui/src/screens/views.tsx` (`TransactionsTable`): the picker in the Category column, the highlighted rows, the note and the "Only to sort" box.
  - `ui/src/SignedIn.tsx`: the Overview also loads the owner's categories, and saves through the same call as the Register.
  - Tests in `ui/src/screens/OverviewScreen.test.tsx` and a new `ui/src/components/CategoryPicker.test.tsx`; stories for both.
- **Engine:**
  - The Overview's answer (`GET /api/overview`) gains how many transactions are still to sort and the 10 latest of them, worked out as the Register's To sort filter does. A test in `tests/test_cash_flow_api.py`.
  - Saving uses the existing `PUT /api/categories/transactions/{id}`. No new route; nothing leaves the PC.
- **Docs:** the OverviewScreen row and a CategoryPicker row in `docs/style-guide.md`; the Overview row in `docs/screen-map.md`; `/api/overview` in `docs/local-api.md`; `docs/feature-docs.toml` lists the new component.
