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

The owner downloads an account's history from the bank's website as OFX (or QFX, which is
the same thing). Banks give it in one of two forms, and the app reads both with one small
reader (`imports/ofx.py`):

- **OFX 1**: a few `KEY:VALUE` lines, then tags where a value has no closing tag.
- **OFX 2**: XML, where every value is closed.

**What is read.** For each bank account (checking, savings, money market, credit line) and
each credit card account in the file: the last 4 digits of its number, its currency, each
transaction (the bank's id for it, the day it posted, the day of purchase when given, the
amount and a description) and the closing balance with its day. The description is the
transaction's name, else its payee's name, else its memo. An amount is read into whole
cents with exact decimal arithmetic, never a fractional number; the sign is kept as the
bank wrote it. An amount missing or not a clean number is left empty rather than guessed.
A day is read from the first 8 digits of the bank's date. A transaction with no id or no
day is left out. A file may have accounts of several kinds: the reader keeps the bank and
card accounts, and counts any investment accounts without reading them.

**Text encoding.** The file's header says which one it uses. A header naming UTF-8 is read
as UTF-8 and one naming Windows-1252 as Windows-1252; with neither, the reader tries UTF-8
and falls back to Windows-1252, so accents in a description come out right.

**What is never kept.** Only the last 4 digits of the account number are kept; the rest
is dropped as the file is read. Nothing in the header is kept, and an address in the file
is never followed. The reader is not an XML parser: it expands only the five standard
entities (`&amp;`, `&lt;`, `&gt;`, `&quot;`, `&apos;`), never a DTD or a file reference,
and it contacts nothing. It is given the file's bytes, never a path.

**Files it refuses.** A file that is not OFX, or holds no statement, is refused with "This
is not an OFX file. Download it as OFX or QFX (Quicken) from the bank's website." A file
holding only investment accounts is refused with "This file holds only investment
accounts. Only bank and card accounts are read."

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

To be written with the History screen (piece D).

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
