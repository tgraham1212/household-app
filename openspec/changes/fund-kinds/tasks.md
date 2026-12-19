# Tasks

I build groups 1 and 2 (the engine) alone and in order. In group 3, I write the shared screen types and sample answers first (3.1). Then two helpers work in parallel, each test-first in its own worktree:
- one on Holdings (3.2, 3.3);
- one on Account kinds (3.4, 3.5).

I join their work and run group 4. This plan merges on its own; the build goes in a new branch and pull request once the owner says to apply it.

## 1. The owner's choice for each fund (12.60, 12.62)

- [x] 1.1 Test first: write `tests/test_fund_kinds.py::test_the_owner_sets_a_funds_kind` and `::test_a_split_must_add_up_to_100`, replacing the plan's placeholders. Use the fake Plaid that `tests/test_refresh.py` uses. They cover:
  - what is listed (design Decision 2): a mutual fund and an ETF are listed; a single stock, a cash-like fund and a fund no longer held are not; a fund the owner set stays listed after the bank calls it something else;
  - setting a kind, then back to the bank's kind (`{ "kind": null }`);
  - a refresh that reports the fund again keeps the choice;
  - splits refused with "Shares add up to 100%.", leaving the earlier kind: 54/36/9, a share of 12.5, a share below 0 or above 100, and an unknown kind;
  - a split of 100% US stocks is stored as US stocks;
  - an unknown security id is refused.

  Verify that they fail before the build.
- [x] 1.2 Add `engine/household/storage/migrations/010_fund_kinds.sql` (layout 10) with the `fund_kinds` table (Decision 1), and raise the layout the app brings a profile up to. In `tests/test_layout.py`, raise `LATEST` and `LATEST_TABLES`, and add a test that a layout 9 profile gains the table. Verify with the layout, open-profile and profiles tests.
- [x] 1.3 Add `engine/household/investments/fund_kinds.py` (the list and the setting, Decisions 2 and 5), and the routes `GET /api/funds` and `PUT /api/funds/{security_id}/kind` in `create_app`. Verify with 1.1, `tests/test_read_only.py` and `tests/test_privacy.py`.
- [x] 1.4 Docs:
  - `docs/local-api.md`: rows for the two routes;
  - `docs/profiles.md`: layout 10 and migration 010;
  - `docs/investments.md`: Settings › Account kinds now also sets each fund's kind; its row in "Where it shows on the screen".

  Verify that the feature-docs check passes.

## 2. What it is in, by kind and account type (12.49, 12.61)

- [x] 2.1 Test first: write `tests/test_fund_kinds.py::test_a_split_fund_counts_by_its_shares` and `tests/test_holding_lines.py::test_what_it_is_in_by_account_type`, replacing the placeholders.
  - The split: the spec's two scenarios, and a fund split and held in two accounts. Each column adds up exactly, and All is the sum of Retirement and Brokerage.
  - The columns (Decision 4): All with both types; All with one type only; Retirement chosen; the kind order; a kind left out of one column; a fund not yet set under Funds.

  Move `test_every_bank_kind_has_its_kind_and_the_order_is_fixed` and `test_the_kinds_cover_only_the_accounts_chosen` to the new answer. Verify that the new cases fail before the build.
- [x] 2.2 In `engine/household/investments/views.py`:
  - read `fund_kinds` with the securities;
  - divide split funds per holding, by largest remainder (Decision 3);
  - replace `figures.kinds` with `figures.what_it_is_in` (Decision 4).

  Verify with 2.1 and the whole `tests/test_holding_lines.py`.
- [x] 2.3 Demo: set its four funds' kinds (Decision 8). Verify with the demo tests, and that the demo's Holdings answer shows US stocks, International stocks and Bonds.
- [x] 2.4 Docs: `docs/calculations.md`, Calc 13: the kinds, the owner's choice, the split and its cents, the columns; with a worked example. `docs/investments.md`: the Holdings row. Verify that the feature-docs check passes.

## 3. The screens (12.49, 12.60, 12.62)

- [ ] 3.1 Shared first:
  - in `ui/src/api/client.ts`, the new Holdings answer's types, the funds list's type, `getFunds()` and `setFundKind(id, choice)`;
  - the sample answers: a Holdings answer with three columns, one with one column, and a funds list with one fund not set and one split.

  Verify that `npx vitest run` still passes, with the screens unchanged except for where they read `figures.kinds`.
- [ ] 3.2 Test first: rewrite `HoldingsScreen.test.tsx::shows what the money is in` for the columns: each column's heading, value and shares; an empty cell; the Total row; one column when one type is chosen; the bars named for screen readers. Add the stories (both window sizes). Verify that it fails before the build.
- [ ] 3.3 Holdings (Decision 6):
  - redraw "What it is in" as on `R11-Hold-C2`;
  - put "Gain by holding" and "What it is in" each at full width;
  - set the kind colours (Decision 7).

  Verify with 3.2, the whole `HoldingsScreen.test.tsx`, and `npm run test:fill`.
- [ ] 3.4 Test first: `AccountKindsScreen.test.tsx::sets each fund's kind` and `::sends a split only when it adds up to 100`, replacing the plan's placeholders. They cover:
  - the Funds table's columns and "N funds";
  - choosing a kind sends it;
  - "As reported: Funds" sends none;
  - "Split by share" shows the four boxes, with the stored shares when there are some;
  - the split is sent only when the boxes add up to 100;
  - the rule is shown in the warning colour while they don't.

  Verify that they fail before the build.
- [ ] 3.5 Account kinds (Decision 6): add the Funds panel as on `R11-Kinds-B`. In `SignedIn.tsx`, load the funds with the accounts, send the choices, and ask the open views again after a change. Verify with 3.4, `SignedIn.test.tsx` and `npm run test:fill`.

## 4. Join and check

- [ ] 4.1 Verify that every check passes:
  - `uv run pytest`;
  - `uv run ruff check`;
  - `npx vitest run`;
  - `npm run build`;
  - `npm run test:fill`.

  Check that no placeholder is left in the named tests. Run the palette check of Decision 7 on the colours as built.
- [ ] 4.2 On the demo profile, take screenshots of Investments › Holdings and Settings › Account kinds. Then open the pull request, with "Closes #77." in its body.
- [ ] 4.3 Remind the owner of the in-person check on their own profile:
  - in Settings › Account kinds, set each fund's kind, and split any target-date fund;
  - on Holdings, see the money split against All, Retirement and Brokerage;
  - after a refresh, the choices are still there.
