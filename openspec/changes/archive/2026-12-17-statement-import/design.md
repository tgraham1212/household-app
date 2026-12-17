# Design

## Context

See proposal.md for why. The decisions are on issue #50 (the comment of 2026-12-17) and the
screen is round 8's option C, revised, on the frame canvas; the requirements are in `specs/`.

What the app already has, and this change reuses:

- **Accounts** keep the last digits of their number in `accounts.mask` (written by every
  refresh, and by the demo profile), so matching by the last 4 digits needs no new column.
- **Transactions** are unique on `(account_id, source_id)`. A refresh writes them through
  `connections/refresh.py`, inside `profile.change()`, and calls
  `profiles.before_bulk_rewrite()` before its first write (requirement 9.4). If the safety
  copy fails, the block is undone.
- **Signs** (Calc 1, Calc 3): money out of any account is stored negative. A credit card's
  or loan's balance is stored as what is owed, positive.
- **Calc 5** (`calculations/categories.py`, `sort`) works out categories on demand from
  `Choices`, which `cashflow/records.py:read_choices` builds in one place.
- **Calc 17** (`calculations/net_worth_history.py`, `bank_balance`) works a bank or card
  account's balance back to any day from its stored balances and transactions.
- **History start** is the earliest `posted_on` (`cashflow/views.py`). So older imported
  rows lengthen the recurring items, the usual months (up to 12) and net worth over time
  with no change to those calculations.

Constraints found in the code that shape the approach:

- The engine has no file upload. `python-multipart` is not installed, and every request
  body is JSON. Requests that change data must start with a `LOCAL_RECORD_PATHS` prefix
  (`tests/test_app_shell.py`).
- `*.ofx`, `*.qfx`, `*.qif` and `*.csv` are git-ignored (requirement 2.2). A test file
  ending in `.ofx` would never be committed.
- Ruff's `S` rules flag the standard library's XML parsers.
- Only `protection/saving.py` writes files. Engine code may not hold an `http(s)://`
  string for a host outside the allow list, and an OFX 2 header can carry such an
  address.
- The page's requests time out after 5 seconds unless they pass `SLOW_TIMEOUT_MS`
  (30 seconds).

This is the second epic, built in three waves as the projections change was
(`openspec/changes/archive/2026-12-17-projections/design.md`, section 1).

## Goals / Non-Goals

**Goals:**

- Older history added without counting any day twice, and taken back whole if wrong.
- Every view that looks back gains the older months on its own, through the earliest
  `posted_on`, with no change to those calculations.
- A reader that handles both forms of OFX the owner's banks give, with no new library.

**Non-Goals:**

- Comparing a file's rows with Plaid's rows on the same days (the "only days before
  Plaid" rule makes this unnecessary).
- Investment statements (holdings, lots, activity).
- Keeping the file, or a link to where it was on the PC.
- Choosing the account by hand when the last 4 digits do not match (see Open Questions).

## Decisions

### 1. The epic's three waves

```
 WAVE 1 (Claude, on the change branch, before any helper starts)
   layout 8, the reader's output types, Calc 20's function names,
   routes answering 501, client types, sample answers, menu entry,
   tokens, an empty screen, test OFX builder, doc skeletons
        |
 WAVE 2 (helper agents, each on its own branch from wave 1's commit, all at once)
   A  the OFX reader (both forms, text encodings, refusals)
   B  Calc 20 and carrying out an import: matching, days, repeats,
      balance check, list, remove, the history answer
   C  Calc 5's new step: the vendor's usual category
   D  the History screen and its bar chart
        |
 WAVE 3 (Claude): merge A to D, the demo profile's import, the privacy and
   safety copy tests, documents, every check, screenshots, one pull request
```

Alternatives considered: one piece after another (slower; the four pieces share only the
shapes wave 1 fixes); letting B read real files through A (B would wait for A; instead B
works on the reader's output types, built by hand in its tests).

**What wave 1 lays down**, so that no two pieces edit the same lines:

| Shared file | Wave 1 puts in | Filled in by |
|---|---|---|
| `engine/household/storage/migrations/008_statement_import.sql` | the whole layout step (section 2) | (none) |
| `engine/household/imports/ofx.py` | the output types (section 3) and `read(data: bytes) -> Statement` raising "not built" | A |
| `engine/household/calculations/imported.py` | the docstring and the signatures of section 4, raising "not built" | B |
| `engine/household/imports/history.py` | `history(profile, today)`, `import_file(profile, data, today)`, `remove(profile, import_id)`, refusing with 501 | B |
| `engine/household/calculations/categories.py` | `USUAL` beside the other step names; `Choices.usual` (vendor key to category id) defaulting to empty | C |
| `engine/household/api/__init__.py` | the three routes (section 6) and their refusal table | (no piece edits routes) |
| `tests/ofx_samples.py` | a builder that writes OFX 1 or OFX 2 text from invented accounts and rows | A and B add cases, without changing what it writes |
| `docs/local-api.md` | the three rows | (none) |
| `docs/calculations.md` | the heading and Module line of Calc 20; Calc 5's step list with the new step | B (Calc 20), C (Calc 5's text) |
| `docs/statement-import.md` | the skeleton, registered in `docs/feature-docs.toml` | each piece its own section |
| `ui/src/api/client.ts` | every new type and request function (section 7) | (none) |
| `ui/src/fixtures/history.ts` | sample `History` and `ImportResult` answers | (none) |
| `ui/src/tokens/tokens.ts` | two colour tokens: from Plaid, imported (section 8) | (none) |
| `ui/src/menu.ts` | History after Connections in Settings, `built: false` | D sets it to `true` |
| `ui/src/SignedIn.tsx` | the screen wired to its requests | (none) |
| `ui/src/screens/HistoryScreen.tsx` | a component taking its answer, showing its title only | D |

A helper may not edit a shared file outside its own column. If it finds that it must, it
says so in its report and the change is made in wave 3.

### 2. Layout 8: `008_statement_import.sql`

```sql
CREATE TABLE imports (
  id            INTEGER PRIMARY KEY,
  account_id    INTEGER NOT NULL REFERENCES accounts(id),
  first_day     TEXT NOT NULL,          -- the earliest posted_on it added
  last_day      TEXT NOT NULL,          -- the latest posted_on it added
  transactions  INTEGER NOT NULL,       -- how many it added
  imported_on   TEXT NOT NULL,          -- the PC's date
  balance_on    TEXT,                   -- the file's balance date, if any
  file_minor    INTEGER,                -- the file's balance there, in the app's sign
  worked_minor  INTEGER                 -- the app's worked-out balance that day, if any
);
ALTER TABLE transactions ADD COLUMN import_id INTEGER REFERENCES imports(id);
```

- One `imports` row per account per file, so each can be removed alone (10.24). An account
  that gains 0 rows gets no row.
- `import_id` is NULL for every row a refresh writes, so "from Plaid" means
  `import_id IS NULL`. The demo profile's rows count as from Plaid in the same way.
- An imported row's `source_id` is `ofx:` followed by the file's FITID. The existing unique
  key then makes a repeat a no-op (10.21), and Plaid's ids can never equal it. A refresh
  drops Plaid's withdrawn rows by their own `source_id`, so it never touches an imported
  row.
- Nothing from the file beyond the transaction fields and these columns is stored (2.19).
  The account number is used only for its last 4 digits, in memory.

Alternative considered: keeping imported rows in a table of their own. Every view would
then have to read two tables; one table with `import_id` changes no view.

### 3. The OFX reader (`imports/ofx.py`, piece A)

One small tag reader handles both forms:

- It looks for `<OFX>` and ignores the header before it: OFX 1's `KEY:VALUE` lines, or
  OFX 2's `<?xml?>` and `<?OFX?>`. Any address in the header is never read or kept.
- It reads `<TAG>text` up to the next `<`. A tag with text is a value. In OFX 1 the value
  has no closing tag; in OFX 2 its closing tag is skipped.
- A tag without text opens a group, closed by `</TAG>`. The entities `&amp;`, `&lt;`,
  `&gt;`, `&quot;` and `&apos;` are decoded.
- It is not an XML parser, so the `S` rules do not apply. Entities beyond those five, a
  DTD and external references are never expanded.

The text encoding is read from the header (OFX 1's `CHARSET:1252`, `ENCODING:UTF-8`;
OFX 2's `encoding=`). If the header names none, the reader uses UTF-8 and falls back to
Windows-1252 when the bytes are not valid UTF-8. This is why the page sends the file's
bytes, not text (section 6).

Output types, fixed by wave 1:

```python
@dataclass(frozen=True)
class Entry:            # one STMTTRN
    fitid: str
    posted_on: date     # DTPOSTED, first 8 digits
    purchased_on: date | None   # DTUSER
    amount_minor: int | None    # TRNAMT in whole cents, sign as given; None when missing or unreadable
    description: str    # NAME, else PAYEE's NAME, else MEMO; empty when none

@dataclass(frozen=True)
class FileAccount:      # one STMTRS (bank) or CCSTMTRS (card)
    last4: str          # the last 4 digits of ACCTID; the rest is not kept
    kind: str           # "bank" or "card"
    currency: str       # CURDEF
    entries: tuple[Entry, ...]
    balance_minor: int | None   # LEDGERBAL BALAMT, sign as given
    balance_on: date | None     # LEDGERBAL DTASOF

@dataclass(frozen=True)
class Statement:
    accounts: tuple[FileAccount, ...]
    investment_accounts: int    # INVSTMTRS seen and not read
```

The reader raises `NotOfx` when there is no `<OFX>` or no statement at all, and
`InvestmentsOnly` when `accounts` is empty but `investment_accounts` is not. An amount is
turned into cents with `Decimal`, never `float`.

Alternatives considered:

- `ofxtools` or `ofxparse`: a new dependency for a small format; `ofxparse` is unmaintained.
- `defusedxml` with an SGML-to-XML pass for OFX 1: two steps where one reader does both.

### 4. Calc 20: what a file adds (`calculations/imported.py`, piece B)

Pure functions, no profile access:

- `match(file_accounts, accounts) -> Matches`. An account in the file matches the one
  checking, savings or credit card account whose `mask` ends in the same 4 digits. It is
  "none" when no account matches and "several" when more than one does (10.19).
- `plaid_begins(rows) -> date | None`: the earliest `posted_on` of the account's rows with
  `import_id IS NULL` and `pending = 0`.
- `to_add(entries, begins, known_ids) -> Added`: the entries before `begins` (or all, if
  `begins` is None), less those whose `ofx:` id is already stored. It counts repeats and
  unreadable amounts separately (10.20, 10.21, 10.22). The amount is stored as given: OFX
  already writes money out as negative, which is the app's sign for bank and card accounts
  alike.
- `balance_check(file_minor, kind, worked_minor) -> Check`. A card's file balance is turned
  to the app's sign: what is owed, positive, so −BALAMT. The answer is "agrees" when the
  two are equal, "off" with the difference in cents, or "unknown" when either is missing
  (10.23).

`imports/history.py` carries out the import in one `profile.change()` block:

1. Read the file.
2. Match the accounts.
3. For each matched account, work out what it adds.
4. Refuse with nothing changed when no account matches, or when nothing is added for any
   account and nothing was a repeat (10.19, 10.20).
5. Call `profiles.before_bulk_rewrite()` before the first write (9.4).
6. Insert each account's `imports` row and its transactions.
7. Work out the balance with Calc 17's `bank_balance` on `balance_on`, now that the rows
   are in, and store both figures.

Removing an import deletes its transactions and its row in one block, after a safety copy.
The owner's category changes live on those rows, so they go with them (10.24).

When only repeats are found, the import is answered as made with 0 added and is not
refused. The owner learns that the file was already in (10.21's scenario).

### 5. Calc 5's new step (piece C)

`read_choices` gains `usual`, built once for each read of the choices:

1. Take every posted transaction with `import_id IS NULL`.
2. Sort each by the first three steps only.
3. For each vendor key, count the categories found, and keep the most frequent; a tie
   goes to the category of the latest transaction.

In `sort`, after the bank label step and before To sort, a row with an `import_id` whose
vendor key is in `usual` takes that category, with the step name `USUAL`. The categories
view shows its source as "Vendor's usual" wherever it shows the step today.

Only imported rows take this step, as decided with the owner, so no figure for Plaid's
rows changes. The vendor name comes from the description through `vendor_name`, as for a
Plaid row without a merchant. A file's description that differs from Plaid's merchant name
for the same vendor gives a different key, and that row goes to To sort, where the owner
can set a rule. The import's message counts both outcomes (10.18's message and 11.1).

### 6. Requests

| Method | Path | Body | Answer |
|---|---|---|---|
| GET | `/api/accounts/history` | | `History` |
| POST | `/api/accounts/history/imports` | `{ "file": "<base64 of the file's bytes>" }` | `ImportResult` |
| DELETE | `/api/accounts/history/imports/{id}` | | 204 |

- The page reads the chosen file with `FileReader.readAsArrayBuffer`. Bytes, not text,
  because an OFX 1 file is often Windows-1252, and only the engine reads the header that
  says so.
- The body is limited to 20 MB of base64; a larger one is refused with 413 and "This file
  is larger than 15 MB, which is more than a bank's file for two years." A bank's file for
  24 months is under 2 MB.
- Refusals use 422 with the messages of 10.18, 10.19 and 10.20.
- The page sends the import with `SLOW_TIMEOUT_MS`.
- All three paths start with `/api/accounts`, an existing local-records prefix. No POST
  goes outside the PC, and `ALLOWED_POSTS` is unchanged.

### 7. Answer shapes (written into `ui/src/api/client.ts` by wave 1)

```ts
type HistoryAccount = {
  id: number; name: string; institution: string; mask: string; kind: string;
  plaid_from: string | null; plaid_to: string | null;      // days, ISO
  imports: { id: number; first_day: string; last_day: string;
             transactions: number; imported_on: string }[];
  begins_on: string | null;                                 // the earliest day it holds
};
type History = { from_month: string; to_month: string; accounts: HistoryAccount[] };

type ImportedAccount = {
  account_id: number; name: string; mask: string;
  added: number; repeats: number; unreadable: number;
  usual_category: number; to_sort: number;
  first_day: string | null; last_day: string | null;
  balance: { state: "agrees" | "off" | "unknown"; off_minor: number | null; on: string | null };
};
type ImportResult = {
  accounts: ImportedAccount[];
  skipped: { mask: string; reason: "none" | "several"; matches: number }[];
};
```

`from_month` is the earlier of the earliest month any account holds and 24 months before
this month. `to_month` is this month (10.25's scale).

### 8. The screen (piece D)

`HistoryScreen` follows round 8's option C, revised:

- **Top:** a hidden file input behind an "Import an OFX file" button, accepting `.ofx` and
  `.qfx`. The last import's message is shown in place under it, one line per account, then
  the skipped accounts. The message is kept in the screen's state only, never in browser
  storage (2.8).
- **Below:** "History by account", one row per bank and card account with:
  - its name and last 4 digits;
  - a `HistoryBar`: one SVG row on the shared month scale, from Plaid in one token colour
    and imported in the other, with a 2px surface gap between them;
  - the day its history begins;
  - "Remove the import" for each of its imports.
- Remove asks once, naming the account and its days, as other removals do.
- The chart has a legend (two series), month labels on the axis every 6 months, a tooltip
  on each bar segment giving its days and count, and the same figures in a table view
  (dataviz rules).
- The two new tokens are validated with the palette validator against the dark surface, in
  wave 1.

### 9. Demo profile

`demo.py` adds one import to Everyday Checking for the 6 months before its earliest
transaction, so the bar shows both colours and "Remove the import" can be tried. The rows
are invented, as the rest of the demo is, and carry `ofx:demo-NNNN` ids. Store Card stays
Plaid-only.

### 10. Documents

- `docs/statement-import.md`: how to download the file at a bank (in general terms, with no
  bank named), what is read, which days are added, the balance check, and removing an
  import.
- `docs/calculations.md`: Calc 20, and Calc 5's new step.
- `docs/local-api.md`: three rows.
- `docs/privacy.md`: the file is not kept; only the last 4 digits are used.
- `docs/profiles.md`: an import's safety copy.
- `docs/cash-flow.md`: where the older months come from.
- `docs/screen-map.md`: Settings › History.
- `docs/style-guide.md`: the two tokens.

### 11. The pieces as sub-issues

Each piece becomes a sub-issue of #50, written to the card rule. Each card gives:

- the goal and the requirements it meets;
- the files it owns (section 1) and the files it reads;
- the project rules that apply;
- how to run the checks on this PC;
- what "done" means: its tests pass, with every check, in its own copy, and a screen piece
  has screenshots.

Helpers branch from wave 1's commit and never push. Claude merges each finished branch into
`statement-import` in wave 3.

## Risks / Trade-offs

- **A bank whose file gives the card balance with the other sign.** The check would report
  "off" by twice the balance. Mitigation: B's tests cover both signs. If the difference is
  exactly twice the balance, the message names the sign rather than a missing transaction.
- **A FITID that changes between two downloads of the same days.** Some banks do this, and
  the rows would be added twice. Mitigation: the balance check then reports "off", and the
  owner removes the later import. Matching by date, amount and description as well was
  rejected: two genuine payments of the same amount on one day are common.
- **The first Plaid transaction is a little later than Plaid's real start**, when the
  account had no activity on its first days. Mitigation: the file then fills those quiet
  days, which hold nothing to double.
- **Removing an earlier import after a later one skipped its rows as repeats** leaves those
  days empty. Mitigation: the message names the account. Importing the later file again
  adds them back, since they are no longer repeats.
- **A description that cleans to a different vendor key than Plaid's merchant name.** The
  row goes to To sort rather than to a wrong category. The message counts To sort rows, so
  the owner sees how many to sort.
- **Very large files.** The 20 MB limit and a single pass keep memory small. 1,300 rows a
  year take well under a second.

## Migration Plan

- Layout 8 runs once on each profile when it is opened, after the usual safety copy.
- Rolling back: an older app ignores the `imports` table and `import_id`. Imported rows
  then read as ordinary transactions. Removing the imports first, on this version, gives a
  clean rollback.

## Open Questions

- Choosing the account by hand when no account matches by its last 4 digits. Left out
  until a real file needs it; the "matches none" message names the digits, so the owner
  can tell.
- Whether Bank C's file names the account with its full number or a masked one. Either
  works, since only the last 4 digits are read. The owner's first real import will show it.
