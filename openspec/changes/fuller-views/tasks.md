# Tasks

Waves (see design.md, Decision 8):
1. Group 1 is done first, by me.
2. Groups 2, 3, 4 and 5 can run side by side in their own worktrees, each test-first.
3. Group 6 joins them and checks the whole.

This plan merges on its own. The build goes in a new branch and pull request once the owner says to apply it.

## 1. Shared shapes and test files (wave 1)

- [x] 1.1 Widen the answer types in `ui/src/api/client.ts`:
  - `RecurringItem` gains `due`;
  - `Recurring` gains `bills`, `due_soon` and `months_ahead`;
  - a new `VendorHistory` type;
  - `Account` gains `transactions`, `months` and `change`;
  - a new `AccountMonths` type;
  - `HoldingRow` gains `line` and `kind`;
  - the Holdings figures gain `kinds`;
  - the transaction list queries take `vendor`.

  Give the engine stubs that return the new fields empty, and the two new routes (`/api/transactions/{id}/vendor`, `/api/accounts/{id}/months`) answering with empty shapes. Verify that `npm run build` and `uv run pytest` pass.
- [x] 1.2 Add sample answers for every new field to `ui/src/fixtures/sample.ts`, using invented names and amounts that fit the demo:
  - due days for every recurring item;
  - a vendor history for a weekly vendor;
  - 12 months for each account and one account's month table;
  - a 2-year line and a kind for each holding.

  Verify that the existing stories and tests still pass with `npm test`.
- [x] 1.3 Move the Overview's small line into `ui/src/charts/Sparkline.tsx` and use it from the Overview (design Decision 7). Verify that `OverviewScreen.test.tsx` and the stories test pass unchanged.
- [x] 1.4 Create the test files the pieces write into:
  - `test.todo` entries for every test named in the specs' **Verified by** lines;
  - one engine test file per piece: `tests/test_recurring_ahead.py`, `tests/test_vendor_history.py`, `tests/test_holding_lines.py` and `tests/test_account_months.py`.

  Verify that `uv run pytest tests/test_requirements.py` finds every named test.

## 2. Recurring (wave 2, piece A)

- [ ] 2.1 Test first, then keep a twice-a-month item's two days of the month in the found item, and let the due-date reckoning use them and accept transfers. Projections must keep leaving transfers out (design Decision 1). Verify with `tests/test_recurring_ahead.py`, including the 1st-and-15th paycheck (23 days from 13 December 2026), and that `tests/test_projections*.py` still passes.
- [ ] 2.2 Test first, then fill `due`, `bills`, `due_soon` and `months_ahead` in the recurring answer. Verify with the spec's cases:
  - -1,677.47 for 2 bills to 12 January;
  - January 2027 at 251.00 for the quarterly bill;
  - money in and transfers left out of the chart.
- [ ] 2.3 Test first, then rebuild `RecurringScreen` (requirements 11.20, 11.32, 11.33, 11.34):
  - the four figures;
  - To sort as now;
  - rows of vendor, category, usual amount, dots and amount over a year, grouped by rhythm;
  - "Bills ahead by month" in a `ChartBox` with `grow="window"`.

  Verify with the four `RecurringScreen.test.tsx` tests and the stories.
- [ ] 2.4 Write up Calc 6 (due days, due soon, bills by month) and the Recurring part of `docs/cash-flow.md`. Verify that the calculations and feature-docs checks pass.

## 3. Register (wave 2, piece B)

- [ ] 3.1 Test first, then add the vendor answer and the `vendor` filter (design Decision 3). Verify with `tests/test_vendor_history.py`:
  - a weekly vendor's count, first date, median, rhythm and 12 monthly totals;
  - a vendor seen once;
  - a refund kept out of a shop's visits;
  - the filtered list holding only that vendor's transactions.
- [ ] 3.2 Test first, then fill `transactions` on each account. Make the account drop-down offer All accounts and the accounts with transactions, whatever the filter, keeping a chosen account shown (requirement 11.37, Decision 4). Verify with `TransactionsScreen.test.tsx::names only accounts with transactions`.
- [ ] 3.3 Test first, then add the vendor panel under the chosen transaction (requirement 11.35), with its 12 bars in a `ChartBox` with `grow="window"`. Add "Show all N in the list" with the vendor shown and cleared in the header (requirement 11.36). Verify with `::shows the chosen transaction's vendor` and `::lists one vendor's transactions on request`.
- [ ] 3.4 Write up Calc 4 (the vendor answer) and the Register part of `docs/cash-flow.md`. Verify that the calculations and feature-docs checks pass.

## 4. Holdings (wave 2, piece C)

- [ ] 4.1 Test first, then add each row's weekly 2-year `line`, its `kind`, and the figures' `kinds` (design Decision 5). Verify with `tests/test_holding_lines.py`:
  - a fund and an ETF both counted as Funds;
  - cash counted as Cash;
  - a security with no prices giving no line;
  - shares to the cent.
- [ ] 4.2 Test first, then rebuild the Holdings table:
  - symbol, name, accounts, value, gain, gain %, the 2-year line, and share with a bar;
  - shares and price in the opened row (requirements 10.15, 12.47).

  Verify with `HoldingsScreen.test.tsx::lists each holding rolled up across accounts` and `::draws each holding's price over 2 years`.
- [ ] 4.3 Test first, then add "Gain by holding" (a `ChartBox` with `grow="row"`) beside "What it is in" (requirements 12.48, 12.49). Verify with `::charts the gain by holding` and `::shows what the money is in`.
- [ ] 4.4 Write up Calc 10 (the weekly line), Calc 13 (the kinds) and the Holdings row in `docs/investments.md`. Verify that the calculations and feature-docs checks pass.

## 5. Accounts (wave 2, piece D)

- [ ] 5.1 Test first, then add each account's `months` and `change`, and the months answer (design Decision 6). Verify with `tests/test_account_months.py`:
  - a checking account's December so far;
  - a card's payments as money in;
  - an account whose history begins 3 months ago;
  - an investment account with no transactions.
- [ ] 5.2 Test first, then fix the net (#72) from one shared list of kinds that are owed (requirement 10.27). Verify with `AccountsScreen.test.tsx::takes what is owed away in the net`: 100.00 less 30.00 reads 70.00, and the demo's figures give -64,529.65.
- [ ] 5.3 Test first, then rebuild `AccountsScreen`:
  - the grouped list with each account's 12-month line and change (requirement 10.13);
  - the chosen account's balance and date, its 12-month change, the balance chart in a `ChartBox` with `grow="window"`, "In and out by month", and its latest 6 transactions with "Open in Register";
  - an investment account's holdings in place of its transactions (requirement 10.28).

  Verify with `::lists every account by kind with its latest balance and date` and `::shows the chosen account's last 12 months`.
- [ ] 5.4 Write up Calc 17 (each account's months) and the Accounts part of `docs/connected-accounts.md`. Register `AccountsScreen.tsx` in `docs/feature-docs.toml`. Verify that the calculations and feature-docs checks pass.

## 6. Join, checks and look (wave 3)

- [ ] 6.1 Merge the four pieces. Verify that `uv run pytest` (the requirements and feature-docs checks included), `ruff check`, `npm test` and `npm run build` all pass.
- [ ] 6.2 Take the 6 #65 entries off `ui/e2e/known-gaps.json`. Verify that `npm run test:fill` passes at both sizes, with no new gap and no overlapping text.
- [ ] 6.3 Record the choices in `docs/screen-map.md`:
  - the four views marked as framed in round 9;
  - the boards not chosen set aside;
  - the bills-ahead and balance charts noted as the owner's additions.

  Add the new routes and fields to `docs/local-api.md`. Register `TransactionsScreen.tsx` in `docs/feature-docs.toml`. Verify that the feature-docs check passes.
- [ ] 6.4 Screenshot the four views in the demo app at both sizes, and walk them by keyboard: choose a row, open a holding, Show all and clear, and choose an account. Verify that each matches its board with the additions, and that no text overlaps.
- [ ] 6.5 Run the CI checks on the build pull request (Checks, Window, Secret scan). Verify that all are green.

## Workflow follow-up

- Open the plan pull request; the owner reviews and merges it on its own.
- When the owner says to apply it, build on a new branch with its own pull request, which closes #65 and #72.
- Remind the owner of the in-person check at their own window size (3840 × 2160, nearly maximized).
- After the build merges, archive the change, then plan change 3 (chart fixes #67 and #34).
- File the backlog card for a finer split of funds set by the owner.
