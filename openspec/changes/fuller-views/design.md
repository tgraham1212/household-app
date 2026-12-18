# Design

## Context

See proposal.md for why. What is there today:

- **Recurring.**
  - `GET /api/cash-flow/recurring` (`recurring_view` in `engine/household/cashflow/views.py`) returns the money in and out a month, the items by rhythm, and the vendors to sort.
  - Each item already carries its rhythm, next date, usual amount and its "about" flag, `counts_as`, category and amount over a year.
  - No answer gives the due days over the next 12 months. Projections works them out with `due_dates(bill, start, end)` in `engine/household/calculations/usual_month.py`. That takes a `Bill`, guesses a twice-a-month item's days from its last and next dates, and Projections leaves transfers out.
- **Register.**
  - The list, the filters (All, To sort, Recurring, One-time), the account drop-down and the side panel for changing a category (11.22) all exist.
  - The filters and the drop-down live in the header row, drawn by `SignedIn.tsx`.
  - No answer gives a vendor's history, and the transaction lists cannot be narrowed to one vendor.
  - A vendor is `vendor_name(merchant, description)`, keyed by its casefolded form (Calc 4, `engine/household/calculations/vendors.py`).
- **Holdings.**
  - `GET /api/investments/holdings` already gives the figures, rows rolled up across accounts, paid and gain per holding, cash, and the All, Retirement and Brokerage and By holding and By account choices.
  - Two years of daily closes are held (`prices` table, `PriceBook`), but only the single-holding answer sends them.
  - Each security has the bank connection's kind (`securities.kind`: mutual fund, etf, equity, fixed income, cash and so on), but no answer reads it.
- **Accounts.**
  - `GET /api/accounts` gives each account's latest balance.
  - Month-end balances per account can be worked out with `net_worth_history.part_of`, which today is used only in sums across accounts (Calc 17).
  - No answer gives an account's money in and out by month.
  - "Net of all accounts" adds every balance (#72).
- **The screen-fill check.**
  - The band below a screen's content is not counted as empty when every growing chart is level with its row or at its largest height (7.22).
  - A small line under 60 pixels tall is a mark, not a chart.

## Goals / Non-Goals

**Goals:**
- Build the four round 9 boards with the owner's 2026-12-18 additions, so all four views pass the screen-fill check at 1280 × 800 and 2560 × 1440 and their 6 known gaps come off the list.
- Work every new sum out in the engine, in whole minor units, documented in its Calc section.

**Non-Goals:**
- A finer split of funds (US stocks, international, bonds) set by the owner. That goes on a backlog card.
- Changing how recurring items are found (Calc 6), or how the To sort list is decided.
- New stored tables or outside services. Everything is worked out from what is held.

## Decisions

### 1. Recurring due days come from the engine, transfers included

- Each recurring item in the answer gains `due`: the days after today, up to the end of the 12th calendar month from the current one, on which it falls due.
- The days are worked out by the same reckoning Projections uses (`due_dates`), called with a bill made from the item, so both screens agree.
- Two fixes make that reckoning fit:
  - **Transfers are included.** The Recurring view draws transfers; Projections still leaves them out of its own sums.
  - **A twice-a-month item keeps its two days.** The rhythm finder already works out the two days of the month; the found item keeps them, so a paycheck on the 1st and 15th is due on those days, not on days guessed from its last two visits.
- The answer also gains:
  - `bills`: how many recurring items count as spending;
  - `due_soon`: the sum, count and last day of the bills due on the 30 days after today;
  - `months_ahead`: the 12 calendar months from the current one, each with what the bills due after today come to.
- **Alternative:** working the days out in the screen from the rhythm and next date. Rejected: it would repeat the engine's date rules in a second language, and Projections' and Recurring's dates could drift apart.

### 2. How the dots are drawn

- Each row's line is a small drawing, under 60 pixels tall, sharing one month axis across all rows.
- A dot's area grows with the amount: its radius is in proportion to the square root of the amount, over the largest amount in the view, from 2.5 to 8 pixels.
- **Money in** is a filled dot in the colour the Calendar uses for money in, and **a bill** a filled dot in the bill colour. **A transfer that is not counted** is a hollow ring in the muted colour. The row's sign and "not counted" also say which is which, so colour is never the only cue.
- The dot colours come from tokens already in `tokens.ts`. If a pairing is missing it is added there with its contrast check.
- Under the list, "Bills ahead by month" is a column chart in a `ChartBox` with `grow="window"`, starting at about 190 pixels, like the Calendar's chart.

### 3. A vendor answer and a vendor filter for the Register

- `GET /api/transactions/{id}/vendor` answers for the chosen transaction's vendor (Calc 4's key) and direction, money in or out:
  - the count and first date of its transactions;
  - the usual amount, as the median;
  - its rhythm, when the recurring finder found one;
  - the total and 12 monthly totals of the last 12 whole months plus the current month so far;
  - its 8 latest other transactions, with the count of all of them.
- A refund at a shop is in the other direction, so it is not one of the shop's visits.
- The transaction lists (`/api/transactions`, `/api/accounts/{id}/transactions`) take `vendor=<key>`. "Show all N in the list" sets the account to All accounts, the filter to All, and the vendor. The header shows the vendor's name with a clear button beside the filters.
- The vendor's 12 bars are a chart in a `ChartBox` with `grow="window"`.
- **Alternative:** sending the vendor history with every transaction in the list. Rejected: 100 rows would each carry 12 months that are never shown.

### 4. The Register's account list

- `GET /api/accounts` gains `transactions`, each account's count of transactions.
- The drop-down offers All accounts, then the accounts with a count above 0, whatever the filter is.
- If a chosen account later has none, it stays chosen and shown, so the screen never jumps.

### 5. Holdings rows carry a 2-year line and a kind

- Each holding row gains:
  - `line`: its closes over the last 2 years, one a week (about 105 points), from the same prices as the opened row's chart;
  - `kind`: one of `cash`, `funds`, `single stocks`, `bonds` or `other`.
- **Weekly points:** a 64-pixel line cannot show daily points, and nine rows of 730 points would make the answer 15 times larger.
- **Kinds:**
  - mutual fund and etf → Funds;
  - equity → Single stocks;
  - fixed income → Bonds;
  - cash and cash-like securities → Cash;
  - anything else → Other.
- The figures gain `kinds`: each kind's value and share, cash held in the accounts included, for the holdings shown.
- "Gain by holding" is drawn from the rows' existing gains, as a horizontal bar chart in a `ChartBox` with `grow="row"`. The "What it is in" panel beside it stretches to the same height.
  - If the check cannot get the two level at both sizes, the chart uses `grow="window"` instead. That is a layout detail, not a change to the specs.
- The opened row gains shares and price, which leave the table.
- **The share bar** in the table is a plain bar in the cell, not a chart.

### 6. Accounts: 12 month-end balances for every account, and one account's months

- Each account in `GET /api/accounts` gains:
  - `months`: its month-end balances from `part_of`, oldest first, ending with today's balance;
  - `change`: the latest balance over the first, less 1.
- The months start at the later of 12 months ago and the account's first day of history (its first transaction or first recorded balance). Months filled by `part_of` holding a balance flat (`Part.held`) are not shown as history.
- `GET /api/accounts/{id}/months` gives, for each of those months, the money in (amounts above 0), the money out (amounts below 0) and the balance at the month's end. It uses posted transactions only, in the Register's signs, and the current month is marked "so far".
- **For a card**, money in is payments and refunds, money out is charges, and the balance is what is owed.
- **For an account with no transactions** (an investment account), In and Out read "—". The month-end balances still show, and its holdings list replaces the latest transactions.
- The balance chart sits above "In and out by month", in a `ChartBox` with `grow="window"`, from about 180 pixels.
- **#72:** the net counts credit and loan kinds as owed, the same kinds `net_worth_history` subtracts. Both read one shared list in the screen code, so they cannot disagree.

### 7. One shared small line

- The Overview has a private small line (`OverviewScreen.tsx`). It moves to `ui/src/charts/Sparkline.tsx`.
- Holdings, Accounts and the Overview all use it.
- It stays under 60 pixels tall, so the screen-fill check treats it as a mark.

### 8. How the work is split

This follows the waves that worked before (see the project's apply lessons).

- **Wave 1 (lead)** prepares everything the helpers share:
  - the answer shapes in `client.ts`;
  - sample answers in `ui/src/fixtures/sample.ts`;
  - engine stubs that return the new fields empty;
  - the shared `Sparkline`;
  - `test.todo` placeholders for every new test name;
  - one new engine test file per piece.
- **Wave 2:** four helpers, each in its own worktree, working test-first:
  - **A. Recurring:** the engine's due days and sums, and the screen.
  - **B. Register:** the vendor answer, the vendor filter, the account list, and the screen and header.
  - **C. Holdings:** lines and kinds in the engine, and the screen.
  - **D. Accounts:** months and the month table in the engine, the screen, and #72.
- **Wave 3 (lead):**
  - joining the four pieces;
  - the 6 known gaps off the list, the screen-fill check at both sizes, and screenshots;
  - docs: `docs/screen-map.md` rows, `docs/local-api.md`, and registering `AccountsScreen.tsx` and `TransactionsScreen.tsx` in `docs/feature-docs.toml`.

### 9. Docs move with the code

| Doc | What it gains |
|---|---|
| Calc 6 | due days, due soon and bills by month |
| Calc 4 | the vendor answer |
| Calc 17 | each account's months and in and out |
| Calc 10 | the weekly 2-year line |
| Calc 13 | the kinds, beside the Holdings figures' gain |
| `docs/cash-flow.md`, `docs/investments.md`, `docs/connected-accounts.md` | their screen rows |
| `docs/local-api.md` | the two new routes and the new fields |

## Risks / Trade-offs

- **[Risk]** "Gain by holding" and "What it is in" may not line up at both window sizes → the check names the gap. Fall back to `grow="window"` (Decision 5).
- **[Risk]** Real profiles have more items than the demo. Recurring with 40 items, or Holdings with 85 symbols, will be longer than the window, which the check allows. Nothing is cut off; the page scrolls.
- **[Risk]** The bank's kinds put most retirement money under Funds → accepted by the owner (2026-12-18). The finer split is a backlog card.
- **[Risk]** `part_of` holds a balance flat before an account's history → those months are left out of the line and the table (Decision 6), so a flat stretch never reads as real history.
- **[Trade-off]** The Recurring rows lose their account, last date and next date columns. The dots show the next date, and the Register shows the account.
