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
- **Tests:** `tests/test_layout.py`, `tests/test_ofx_reader.py`, `tests/test_statement_import.py`,
  `tests/test_categories.py` (the vendor's usual category), `ui/src/charts/HistoryBar.test.tsx`,
  `ui/src/screens/HistoryScreen.test.tsx`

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

Each account in the file is matched to one of the owner's checking, savings or credit card
accounts by the last 4 digits of its number. An account in the file that matches none of the
owner's, or more than one, is skipped and named in the message; if no account matches, the
whole import is refused and nothing changes.

For each matched account only the transactions dated before the first transaction Plaid
gave for it are added (a pending one does not count as Plaid's first). An account with
nothing from Plaid gets every transaction in the file. A transaction is kept once, under
`ofx:` followed by the id the file gives it, so the same file imported twice, or a longer
file later, adds only what is new, and the message counts the repeats. A transaction whose
amount cannot be read is skipped and counted. Amounts are kept as the file gives them: money
out negative, money in positive, for bank and card accounts alike. If nothing is added and
nothing was a repeat, the import is refused with "Nothing to add".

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

After the rows are in, the app compares each account's closing balance in the file with the
balance it works out for the file's balance day (Calc 17, as the net worth over time does).
A card's balance in a file is negative when money is owed; the app keeps what is owed as
positive, so it is turned over first. The answer is "agrees", "off" by an amount (the file's
less the app's), or "unknown" when the file gives no balance or the app can only hold a
figure for that day. An "off" answer never stops the import: it tells the owner a
transaction may be missing or doubled. Both figures are kept with the import.

## Removing an import

Settings › History lists each import: its account, the first and last day it covers, how
many transactions it added and the day it was made. A file that goes into two accounts is two
imports, each removed alone. Removing an import deletes its transactions, with any category
the owner set on them, and its entry in the list; the account's other transactions are
untouched. Both an import and a removal first make a safety copy of the profile
(`docs/backups.md`); if the copy cannot be made, nothing is changed. If a later import
skipped some days as repeats of the removed one, those days are empty until the file is
imported again.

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

## In the demo profile

The demo profile (`docs/profiles.md`) holds one import: Everyday Checking's 6 months before
its own 18, January to June 2025, invented as the rest of the demo is, with `ofx:demo-NNNN`
ids. Those rows have no bank label, so each takes its vendor's usual category. Rainy Day
Savings and Rewards Card are Plaid-only, and Store Card has no transactions. Removing the
demo's import changes only the demo; building the demo again puts it back.

## Keeping This Document Current

Update it with the code: a change to any file named under Code updates this document in the
same change.
