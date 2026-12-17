# Statement Import

Plaid gives each account's history only from the day it starts: about 24 months for most
banks, about 2 for Bank C. Settings › History fills in the older months from a file the owner
downloads from the bank's website, an OFX file (also called QFX, "Quicken" or "Web
Connect"). The app reads every bank and card account in the file, matches each to one of
the owner's accounts by its last 4 digits, and adds only the days before Plaid's history for
that account, so nothing is counted twice. Each import can be removed whole. Reading a file
contacts nothing outside the PC, and the file itself is not kept (`docs/privacy.md`).

- **Code:** `engine/household/imports/__init__.py` (the messages for a file that cannot be
  imported), `engine/household/imports/ofx.py` (reading the file),
  `engine/household/imports/history.py` (an import, the list of imports, removing one),
  `engine/household/calculations/imported.py` (what a file adds, Calc 20),
  `engine/household/storage/migrations/008_statement_import.sql` (the imports and each
  transaction's import), `ui/src/screens/HistoryScreen.tsx` (Settings › History)
- **Runs:** when the owner imports a file or removes an import in Settings › History, and
  each time that view is opened
- **Tests:** `tests/test_layout.py`

## The file

To be written with the reader (piece A).

## Which days are added

To be written with the import (piece B).

## Categories

A file gives no bank label, so an imported transaction cannot take a category from one.
It takes the first of these that applies: your change to it, your rule for its vendor, then
the category its vendor has most often among your transactions that did not come from a
file; a tie goes to the category of the latest of them. A vendor seen only in files stays
"To sort", and so does a vendor whose description in the file differs from the name Plaid
gave it, until you set a rule. Only imported rows take this step, so the figures for
Plaid's transactions do not change. The Register shows this source as "Vendor's usual"
(Calc 5 in `docs/calculations.md`; `docs/cash-flow.md`).

## The balance check

To be written with the import (piece B).

## Removing an import

To be written with the import (piece B).

## Where it is stored

Each import is one row of `imports`: the account, the first and last day it added, how many
transactions, the day it was made, and its balance check (the day, the file's balance and
the balance the app worked out). Each imported transaction is an ordinary row of
`transactions` whose `import_id` names its import and whose own id is `ofx:` followed by the
id the file gives it. A transaction from Plaid has no `import_id`. Both live in the encrypted
profile (layout 8, `docs/profiles.md`).

## Where it shows on the screen

To be written with the History screen (piece D).

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
