# Proposal

## Why

Four views use only part of a wide window, so the screen-fill check lists them as known gaps (#65):

| View | 1280 × 800 | 2560 × 1440 |
|---|---|---|
| Cash flow › Recurring | within the limit | 38% empty |
| Cash flow › Register | 30% | 29% |
| Investments › Holdings | 28% | 63% |
| Assets › Accounts | within the limit | 56% |

On 2026-12-17 the owner chose a new layout for each from the round 9 mock-ups on the design canvas (page "Round 9"). On 2026-12-18 the owner added three things:
- a chart under Recurring and one on Accounts, so that both fill a large window;
- the Register's account list shows only accounts with transactions;
- "What it is in" on Holdings uses the kinds the bank connection gives.

The same views carry a bug: Accounts adds what is owed on cards and loans into "Net of all accounts" instead of taking it away (#72).

This is the second of four changes that build round 9 (epic #51).

## What Changes

- **Recurring (option B, "a line of dots").**
  - Figures across the top:
    - recurring money in a month;
    - recurring out a month, with how many bills;
    - what is left for everything else;
    - what is due in the next 30 days, with how many bills and the last day counted.
  - The To sort list stays as it is.
  - Each recurring item, grouped by how often it comes, shows:
    - its vendor, category, usual amount and amount over a year;
    - a line across the next 12 months with a dot on each day it is due, sized by its amount and coloured as money in, a bill, or a transfer that is not counted.
  - Group, account, last date and next date leave the rows; the dots show when each item comes next.
  - New (owner, 2026-12-18): under the list, a column chart of what the recurring bills come to in each of the next 12 months. It grows with the window.
- **Register (option A, two columns).**
  - The list stays on the left. On the right, the chosen transaction and its category change stay as they are.
  - Below them, a new panel shows the chosen transaction's vendor:
    - how many times it was seen, and since when;
    - its usual visit and how often it comes;
    - what it came to over 12 months;
    - a bar for each of the 12 months;
    - its other latest visits;
    - "Show all N in the list", which lists only that vendor's transactions until the owner clears it.
  - New (owner, 2026-12-18): the account drop-down lists only accounts that have at least one transaction, whichever filter is chosen. "All accounts" stays first.
- **Holdings (option B).**
  - The figures and the choices (All, Retirement, Brokerage; By holding, By account) stay. A row still opens to show its lots.
  - Each row gains:
    - a small line of its price over the last 2 years;
    - a bar for its share of the value.
  - Shares and price move from the table into the opened row.
  - Below the table, side by side:
    - "Gain by holding": a bar for each holding's gain since it was bought.
    - "What it is in": a bar split by kind and a table of each kind's value and share. The kinds are the ones the bank connection gives: Cash, Funds, Single stocks, Bonds and Other (owner, 2026-12-18).
- **Accounts (option B).**
  - Accounts are still grouped by kind. Each row shows:
    - the account and its institution;
    - its balance;
    - a small line of its 12 months;
    - its change over 12 months.
  - On the right, the chosen account shows:
    - its balance and date;
    - its change over 12 months;
    - "In and out by month" for 12 months, with the balance at each month's end;
    - its latest 6 transactions, with "Open in Register".
  - An investment account keeps its holdings list in place of the latest transactions.
  - New (owner, 2026-12-18): above "In and out by month", a line chart of the chosen account's balance over 12 months. It grows with the window.
  - **Fix (#72):** "Net of all accounts" takes away what is owed on credit cards and loans.
- The four views come off `ui/e2e/known-gaps.json`, and `docs/screen-map.md` records the choices.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cash-flow`: Recurring's rows and figures (11.20 changed; new 11.32 to 11.34). The Register's vendor panel, vendor filter and account list (new 11.35 to 11.37).
- `connected-accounts`:
  - the accounts list with its 12 months, and the net that takes away what is owed (10.13 changed; new 10.27);
  - the chosen account's balance chart, months and latest transactions (new 10.28);
  - the holdings columns (10.15 changed).
- `investments`: each holding's 2-year line, "Gain by holding" and "What it is in" (new 12.47 to 12.49).

## Impact

- **Engine:**
  - **Recurring:** each item's due days over the next 12 months, and the figures for bills and the next 30 days. This reuses the due-date reckoning that Projections uses. A twice-a-month item keeps the two days of the month it comes on.
  - **Register:** a new vendor answer, and a vendor filter on the transaction lists.
  - **Accounts:** each account's 12 month-end balances, built on the net-worth history calculation; whether it has transactions; and the chosen account's in and out by month.
  - **Holdings:** each row's 2-year price line and its kind.
  - **Docs:** Calc 4, 6, 10, 13 and 17 in `docs/calculations.md` gain the new sums, and `docs/local-api.md` gains the new routes.
- **UI:**
  - `RecurringScreen`, `TransactionsScreen` and `TransactionPanel`, `HoldingsScreen`, `AccountsScreen`, and the Register's account drop-down in `SignedIn.tsx`.
  - A shared small-line part (today it lives only inside the Overview).
  - The sample answers, stories and tests for all of these.
- **Checks:** the screen-fill check (`npm run test:fill`) passes the four views at both sizes, and the requirements and feature-doc checks pass. `AccountsScreen.tsx` and `TransactionsScreen.tsx` get registered in `docs/feature-docs.toml`.
- **Nothing outside the PC changes:** no new outside service, host or stored table. Prices, balances and transactions are already held.
- **Backlog:** a finer split of funds (US stocks, international, bonds) chosen by the owner in Settings goes on a backlog card.
