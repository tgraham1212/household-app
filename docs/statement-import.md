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

To be written with the vendor's usual category (piece C).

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

Settings › History has two panels.

- **Import an OFX file** is one button that opens the file picker (`.ofx` and `.qfx`). Under it
  is the message of the last import, one line per account: how many transactions were added
  and their days, how many took their vendor's usual category and how many wait in To sort,
  how many were skipped because they were imported before, and whether the file's balance
  agrees with Plaid's. A line that needs a look (a balance that is off, a transaction with no
  readable amount, an account in the file that matches none or several of the owner's) starts
  with "!", and a good line starts with "ok", so colour is never the only sign. A file the
  engine refuses shows the engine's own words. The message lives in the screen only and is
  gone when the owner leaves it.
- **History by account** has a row for each bank and card account: its name and last 4
  digits, a bar on one month scale shared by every account (the `HistoryBar` chart, with
  the days from Plaid and the days imported in two colours), and the day its history begins.
  Each import has "Remove the import", which asks once, naming the account, the import's days
  and its number of transactions, before removing it. The bars can also be read as a table.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
