# Design

## Context

See proposal.md for why. What the code does today:

- **The Overview's list.**
  - `ui/src/screens/OverviewScreen.tsx` shows the 10 latest transactions in a panel "Transactions", through `TransactionsTable` (`ui/src/screens/views.tsx`).
  - The Category column is plain text, or "to sort" in a quiet style. `markToSort` turns "To sort" into the accent colour.
  - The engine sends `latest`, the 10 newest rows of all accounts (`LATEST = 10`, `engine/household/cashflow/views.py`). The rows are newest first.
- **The Register's save.**
  - `TransactionPanel` holds a `CategorySelect` (a native `<select>`), an "Every time for {vendor}" checkbox and Save.
  - Ticking the box asks `ruleReach` how many other transactions would change, and the panel says so.
  - Save calls `setTransactionCategory(id, categoryId, everyTime)`, a `PUT /api/categories/transactions/{id}` to the engine on the PC. `SignedIn.tsx` then bumps `changed`, which asks every open view again.
- **"To sort".** The Register's To sort filter is a row whose worked-out category is none (`held.sorted_by_id[id].category is None`). The answer also gives that count as `to_sort`.
- **Categories.** `SignedIn.tsx` loads the owner's groups and categories (`getCategories`) only for Settings › Categories, the Register and By category.
- **The demo** has transactions to sort ("Bigbox Superstore" and others), so the Overview shows some.

## Goals / Non-Goals

**Goals:**
- One small control per row, the same width as the text it replaces, so the list keeps its look.
- Everything works by keyboard and is read by a screen reader.
- The Overview and the Register agree on what is to sort.

**Non-Goals:**
- Setting a category back to "To sort" from the Overview. The Register keeps that.
- Changing the Register. A later change may reuse the picker there; this one does not.
- Choosing several transactions at once.

## Decisions

### 1. The engine sends the count and the 10 latest to sort

- **What.** `GET /api/overview` gains two fields:
  - `to_sort_count`: how many transactions are still to sort;
  - `latest_to_sort`: the 10 newest of them, in the same shape as `latest`.

  Both use the Register's rule, so the two screens always agree. They do not depend on the period: like `latest`, they cover all accounts and all time.
- **Why from the engine.** One answer, worked out once. The alternative, a second request from the screen for page 1 of the Register's To sort filter, would fetch 50 rows to show 10 and add a second wait.

### 2. The picker is a small button that opens a listbox, not a native drop-down

- **Look.** It matches board B2: the category's name and a small arrow, in the table's text style. For a transaction to sort, it reads "Choose a category" in the accent colour.
- **What it opens.** A compact list under the control:
  - the owner's groups as headings, with their categories beneath;
  - at most about 260 pixels tall, scrolling inside;
  - placed over the rows below it, or above the control when the window has more room there;
  - "Every time for {vendor}" under the list.
- **Keyboard.**
  - Enter, Space or Down opens the list, with the current category active, or the first one for a transaction to sort.
  - Up, Down, Home and End move. A letter jumps to the next category starting with it.
  - Enter picks.
  - Tab moves to the "every time" box; Tab past it closes the list.
  - Escape closes and puts the focus back on the control.
- **Roles.** The button has `aria-haspopup="listbox"` and `aria-expanded`. The list has `role="listbox"` with `aria-activedescendant`, each group is a `role="group"` named by its heading, and each category is a `role="option"`.
- **Alternatives.**
  - The existing `CategorySelect`, a native `<select>`. On Windows a closed `<select>` changes its value as the arrow keys move through it, and each change would be a save. A Save button beside it would undo the board's point.
  - A full panel like the Register's. The owner asked for smaller controls.

### 3. Picking a category saves it at once

- **What.** Picking calls the same `setTransactionCategory` as the Register, with the "every time" box's state. The list then closes, and `changed` asks the Overview again, so the figures and Spending by group follow.
- **No-op picks.** Picking the category the transaction already has, with the box unticked, closes the list and saves nothing.
- **Failure.** A failed save shows the app's usual problem line (`failed`), and the list shows what the engine still holds.
- **Focus.** After the answer, the focus goes back to the control of the same transaction. When its row has left the list (it was to sort and "Only to sort" is ticked), the focus goes to the next row's control, or to the list's heading when none is left.
- **Why no Save.** Board B2 has none, and a pick is a deliberate act: the list opens only on request and closes on Escape. The owner's choices stay in the profile and can be changed back at any time (11.7).

### 4. "Every time" says how far it reaches

- **What.** Ticked, a line under the box reads, as in the Register (11.22):
  - "No other transactions change"; or
  - "1 other transaction changes too"; or
  - "{n} other transactions change too".
- **For which category.** The count is for the active category in the list, asked again as the active one changes (`ruleReach`, at most one request at a time; a later answer replaces an earlier one).
- **Why.** The count depends on the category: transactions already in it do not change.

### 5. Rows to sort are highlighted; the note counts them; "Only to sort" lists them

- **Highlight.** A row to sort has a faint accent band, as on board B2, and its control reads "Choose a category" in the accent colour. Both come from the existing tokens; no new colour.
- **The note.** "10 most recent, {n} to sort" while something is to sort, or "10 most recent" when nothing is. With fewer transactions than 10, it reads "{count} most recent".
- **"Only to sort".**
  - A checkbox beside the note, shown only while something is to sort.
  - Ticked, the list shows `latest_to_sort`.
  - When the last one is sorted, the box goes and the list returns to the 10 latest.
  - It is kept while the period changes, and not kept when the Overview is left.

### 6. The Overview loads the owner's categories

- **What.** `SignedIn.tsx` also loads `getCategories` for the Overview. `OverviewScreen` gains `groups`, `onReach` and `onSave`, passed on to the table.
- **Before they arrive.** The control shows the category as plain text with no arrow. It works once they are there.

## Risks / Trade-offs

- **[Risk]** A pick saves at once, so a slip saves the wrong category. → Mitigation: the list opens only on request and closes on Escape or a click elsewhere. A wrong pick is put right with one more pick, as the choice stays in the profile.
- **[Risk]** The open list covers the rows below it. → Mitigation: it is small, scrolls inside, opens upward near the window's foot, and closes on Escape or a click outside.
- **[Risk]** Asking the Overview again after each save makes the figures flicker. → Mitigation: the screen keeps showing the old answer until the new one arrives, as other saves already do.
- **[Trade-off]** The screen-fill check does not open the picker, so the open list's text is not checked for overlaps. → The CategoryPicker stories show it open, including a long group, and the look check (task 5.3) opens it at both sizes.
