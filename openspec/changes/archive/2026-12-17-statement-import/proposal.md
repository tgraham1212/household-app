# Proposal

## Why

Plaid gives each account's history only from the day it starts. For most institutions that
is about 24 months; for Bank C it is about 2 months. Short history weakens every view that
looks back:

- Projections › Monthly: the usual month's income is weak, because the paychecks of only a
  few months are known (found in the owner's demonstration of the projections change,
  2026-12-17).
- Assets › Net worth: Bank C's accounts are held at their earliest balance before those 2
  months (requirement 13.28).
- Recurring items, usual months and the Year grid see fewer months than they could.

The owner can download an account's history from the bank's website as one OFX file (also
called QFX, or "Quicken" or "Web Connect"). Bank C's covers 24 months. Reading that file
fills in what Plaid cannot give.

This is the second epic (GitHub issue #50, which carries #17). The decisions were made in
exploration with the owner on 2026-12-17 and are recorded on #50. The screen is option C,
revised, of round 8 of the frame mock-ups (https://claude.ai/artifact/VFXvoACL9rKNpVuYQ1u4pa).

## What Changes

- **Import an OFX file** in a new Settings view, **History**, after Connections:
  - the owner chooses one file; the app reads every bank and card account in it;
  - each account in the file is matched to one of the owner's accounts by its last 4 digits;
    an account that matches none is named and skipped;
  - a file holding only investment accounts, or one that is not OFX, is refused with a plain
    message.
- **Only the days before Plaid** are filled: for each account, a transaction in the file is
  kept only when it is dated before the first transaction Plaid gave for that account. Plaid
  stays in charge from that day on, so nothing is counted twice.
- **Reading the same file again is harmless:** each transaction's own id in the file
  identifies it, and one already imported is skipped.
- **Categories:** an imported transaction has no bank label, so after the owner's own change
  and vendor rule it takes the category its vendor most often has in the owner's other
  transactions; a vendor never seen before goes to To sort.
- **A balance check:** the file's closing balance is compared with the balance the app works
  out for the same day. The result is reported after the import; it never blocks it.
- **Each import is listed** with its account, the days it covers and its number of
  transactions, and **Remove** takes all of its transactions out, with any category changes
  the owner made to them.
- **History by account:** each bank and card account's history as a bar, in two colours
  (from Plaid, and imported), on one time scale that reaches back to the earliest month any
  of them holds and at least 24 months.
- **Safe by default:**
  - a safety copy of the profile is made before each import, as before a refresh;
  - only the transactions and each import's details are kept, inside the encrypted profile;
    the file itself is not copied or kept;
  - the full account number in the file is never stored: only its last 4 digits are
    compared;
  - reading a file contacts nothing outside the PC.

Not in this change: CSV and PDF statements; brokerage and retirement statements (holdings and
lots); matching a file's transactions against Plaid's on the same days.

## Capabilities

### New Capabilities

- `statement-import`: reading an OFX file into the owner's accounts:
  - which accounts and which days a file adds to, and which it refuses;
  - repeated imports, the balance check, the list of imports and removing one;
  - the History view.

### Modified Capabilities

- `categories`: requirement 11.1 (the first category that applies) gains a step: an
  imported transaction takes its vendor's usual category before it falls to To sort.
- `data-privacy`: a new requirement, 2.19: an imported file is not kept, and none of its
  full account numbers is stored.
- `profile-backup`: requirement 9.4 (a safety copy before each operation that rewrites the
  profile in bulk) names an import among those operations and gains its scenario.

## Impact

- **Engine:**
  - **Layout step:** `008_statement_import.sql` adds an `imports` table (account, days
    covered, number of transactions, when imported, the balance check) and a link from each
    imported transaction to its import.
  - **New package** `engine/household/imports/`: reading an OFX file (`ofx.py`, a small
    reader of its own written for this format, with no new library), and carrying out an
    import and its removal (`history.py`).
  - **Calculations:** a new module `calculations/imported.py` (Calc 20: which transactions a
    file adds, matching accounts by their last 4 digits, the balance check), and Calc 5
    gains the vendor's usual category.
  - **Requests:** `GET /api/accounts/history`, `POST /api/accounts/history/imports` (the
    file's bytes, read by the page from the owner's choice and sent inside the request,
    since the engine takes no file uploads), `DELETE /api/accounts/history/imports/{id}`. All read or change
    local records only, under the `/api/accounts` paths the app already treats as local.
- **Screen:** a new `HistoryScreen` with a `HistoryBar` chart; History in Settings in
  `menu.ts`; two new colour tokens (from Plaid, imported).
- **Demo profile:** an import for one invented account, so the History view and the bar
  have something to show. Tests use invented OFX files only.
- **Documents:** new `docs/statement-import.md` (registered); `docs/calculations.md` gains
  Calc 20 and a step in Calc 5; `docs/local-api.md`, `docs/cash-flow.md`, `docs/privacy.md`,
  `docs/profiles.md`, `docs/screen-map.md` and `docs/style-guide.md` are updated.
- **Cost:** none. No outside service and no new host or POST address.
- **Way of working:** the second epic. Issue #50 is the parent; the pieces are its
  sub-issues; one branch and one pull request for the whole change.
