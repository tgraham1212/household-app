# Design

## Context

See proposal.md for why. What the code does today:

- **Cash chart.**
  - `ui/src/charts/CashAhead.tsx` draws `cash_ahead`: today, then each of the next 12 month ends. Each point carries the bills due less often than monthly in that month (`engine/household/projections/views.py`), with their amounts as positive figures.
  - A month with bills gets a ringed `ReferenceDot` (`chartTheme.dotRadius`, 5). Their names, joined by commas, are written beside it in one of 4 rows (`placeNames`).
  - `placeNames` judges a name's width from its letter count, and puts a name that clears no row into the last row anyway. That is how names come to overlap.
  - The pointer box already lists the month's bills in its heading.
- **Net worth.**
  - `ui/src/screens/NetWorthScreen.tsx` draws `NetWorthLine` (an area under a line, one point per month end), then a `<ul>` of `heldText` sentences, then "Home values: Zillow".
  - `held` comes from `held_parts` (Calc 17, `engine/household/calculations/net_worth_history.py`). Each part has a name, a kind (account, loan, investment, property) and `worked_out_from`, the first day whose figure is worked out (null for never).
  - A property is listed only when it has no index, and then with null.
- **Other users.** `NetWorthLine` is also the balance chart on Assets › Accounts (fuller-views), which has no held stretch.
- **The demo's bills.** It has a water bill each quarter and a cabin booking each August (`engine/household/demo.py`). Each month's names fit, which is why the text-overlap check (7.23) never saw #67.

## Goals / Non-Goals

**Goals:**
- No bill name, and no held account's name, written on either chart. The names are read by pointing, or by focusing the key.
- One key per chart, a line long.
- The demo shows a crowded month, so the change can be seen and the overlap check exercises the cash chart's busiest case.

**Non-Goals:**
- The engine's answers. Both charts already get what they need.
- The rest of Projections › Monthly and of Net worth (change 4 and later rounds).
- Explaining why each account is held. #14 and the owner's data decide that. This change only confirms, by a counts-only script, whether #34's two notes still hold.

## Decisions

### 1. The cash chart's dots are sized by area

- **What.** A month with bills gets a ringed dot with radius `4 + 5 × √(total ÷ largest total)`, so from 4 to 9 pixels. Area grows with the money, and the smallest dot still meets the style guide's 8-pixel marker.
- **Dot style.** The ring keeps today's look: surface fill, value-coloured stroke.
- **Alternatives.**
  - A radius straight from the total: one large bill would make the others vanish.
  - Fixed sizes by count of bills: hides that one bill can be 20 times another.

### 2. The names move into a pointer box of the chart's own

- **What.** `CashAhead` gets a `content` box like `RangeLine`'s and `TradeDots`'s. It shows:
  - the month (or "Today" for the first point);
  - "Cash" with the figure;
  - for a month with bills, each bill's name and its amount as money out (−);
  - then "Beyond the usual month" and their total.
- **Removed.** `placeNames`, `nameWidth` and `NAME_ROWS` go, and so do their two tests ("names of bills due in months next to each other go either side of the line", "names of bills along the cash line never overlap, however close the bills").
- **Keyboard.** The chart keeps Recharts' accessibility layer, so the arrow keys move the pointer box along the months.
- **Why its own box.** The default box puts the bills in its heading as one comma-joined string, the same thing that was too long on the line.

### 3. The cash chart's key is HTML above the chart

- **What.** A line above the chart: a small ring, then "A month with bills beyond the usual, sized by their total".
- **Why above.** The x-axis and the "3 months of essentials" label sit below the line, so above is free.
- **Why HTML.** Text outside the SVG takes the page's type and wraps on a narrow window, and the overlap check reads it like other page text.
- **When.** Shown only when some month has bills.

### 4. The held stretch is a second, dashed area

- **What.** `NetWorthLine` gets an optional `heldUntil: string` (a day). The points are split in two series:
  - the held one: every month end before that day, plus the first month end on or after it, so the two parts join;
  - the rest.
- **Drawing.** The held series draws its line with `chartTheme.referenceDash` and a fainter area. The other is drawn as today.
- **The mark.** A small tick on the line at the first month end on or after the day, with the words "every balance known from {day}" above it.
- **Edge cases.**
  - When the day is on or before the first month end shown, nothing is dashed and no mark is drawn.
  - When the day is after today, the whole line is dashed and the mark is left out.
- **The day.** The latest `worked_out_from` among the held accounts, loans and investments. Parts held throughout (null) and properties do not move it.
- **Why not dash the whole line for a part held throughout.** One small account with no history would dash the line forever and hide which stretch is a guess. That part is named in the key with "throughout" instead (spec scenario "An account held throughout").
- **Alternatives.**
  - A shaded band behind the held stretch: it adds a second colour meaning to an area chart that already has one.
  - A vertical line only: it does not show which side is the guess.
- **Accounts.** The Accounts balance chart passes no `heldUntil`, so it is unchanged.

### 5. The held names are behind a key that opens on pointing or focus

- **What.** Under the chart, one line: a short dashed stroke, then the button "Some accounts held flat before their first known balance".
  - Pointing at it, focusing it, or pressing it opens a small box under it, headed "Held flat before the first known balance". The box lists each held account or loan with "before {day}", or "throughout".
  - The box closes on Escape, on leaving, or on pressing again. It stays open while the pointer is in the box.
  - The button names the box with `aria-expanded` and `aria-controls`, so a screen reader can reach the list.
- **On the line.** Pointing at the dashed part adds the same list to that point's box. Only the parts still held on that month end are listed.
- **The home with no index** keeps its one sentence (`heldText` for `kind: "property"`), above "Home values: Zillow". It is rare and holds the whole period, not a stretch.
- **Alternatives.** A hover-only `title`: it can't be reached by keyboard, and its look can't be set.

### 6. One yearly bill joins the demo in August

- **What.** "Northfield Tuition Payment", 3,200.00 USD on 20 August, from checking, with the bank label `GENERAL_SERVICES_EDUCATION`, which the app reads as "Tuition & school fees". With the cabin (950.00) and no water bill, August then has 2 bills with long names.
- **Ripples.**
  - The demo checking balance falls by 3,200.00 each August, from 2025 on.
  - Recurring, Projections and Accounts figures read from the demo move.
  - The apply step runs every engine and screen test, and updates only those that read the demo's figures, never their logic.
- **Why August.** It matches the board's example and needs no new pattern. The recurring finder already finds the cabin as yearly from two Augusts.

### 7. #34's notes are confirmed on the owner's profile by a counts-only script

- **Where.** `scratchpad/proj/cf/held_check.py`, in the session scratch folder, run by the owner with `uv run` from PowerShell. It skips the demo profile.
- **What it prints, for the 2-year period:**
  - how many parts are held, by kind;
  - for each held investment account: whether it has a rebuilt history, and the months between its history's first day and its `worked_out_from`;
  - for each held loan: whether its payment is known.
- **Never printed:** names, amounts or account numbers.
- **What follows.**
  - If an investment account with a history going back past the period's start is still held, its cause is found and fixed in this change, test first.
  - If the loan's payment is now known and it is still held, the same.
  - If both notes are gone, #34's card says so.

## Risks / Trade-offs

- **[Risk]** Pointing is the only way to read the cash chart's names with a mouse. → Mitigation: the arrow keys move the pointer box, and the Monthly view's tables keep the one-time costs. The owner chose this option knowing it.
- **[Risk]** The demo change moves figures that tests pin. → Mitigation: Decision 6; tests change their expected figures only, and each change is checked by hand against the new bill.
- **[Risk]** The script may find a real fault behind #34's first note. → Mitigation: it is fixed here, test first, with the same counts-only check to confirm. If the fault is large, it gets its own card and change.
- **[Trade-off]** A held account is no longer visible at a glance. The dashed line shows that some part is a guess; which part takes a point or a key press.
