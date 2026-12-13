# Design

## Context

See `proposal.md` for why. What shapes the approach:

- **The app is read-only in three layers** (`docs/read-only.md`): data sources can only
  fetch (requirement 1.1), the one network module can only send GET (1.2), and a stored
  credential must be read-only (1.3, until now an open gap). Layer 2 cannot stay as it is.
- **The allow list is empty.** `engine/household/allowed_hosts.py` holds no host and
  `engine/household/net.py` is the only file allowed to import a networking library.
- **A profile is one encrypted file held in memory while open**
  (`engine/household/protection/opened.py`). Every change goes through its `change()`
  block, which commits and saves the whole file. A safety copy
  (`engine/household/backup.py::safety_copy`) precedes bulk rewrites.
- **The database has two tables**, `accounts` (three kinds) and `transactions`. Amounts are
  whole minor units with a currency; money going out is negative (the demo profile sets
  this convention).
- **The window shows the engine's pages only** and refuses every other address, so nothing
  of Plaid's can be shown inside the app.
- **Screens exist for sign-in only.** After sign-in the app shows a status panel. The
  header already supports two levels of navigation, and `DataTable`, `Panel`, `Money` and
  `Notice` exist.

### What the trial on 2026-12-13 established

A throwaway script outside the project linked the owner's five institutions on Plaid's free
Trial plan and read only the shape of the answers (counts, kinds, date ranges, field
names; no balance, amount, name or description).

| Finding | Consequence here |
|---|---|
| All five linked; "No action is needed to access banks through Plaid's free trial" | Plaid Trial is the aggregator |
| Linking ran from Plaid's hosted page in the default browser; the result was collected by asking Plaid, with no address for Plaid to call back and no return address for the bank | Decision 6 |
| 5 of 10 lifetime logins used; a removed login does not free its place | Decisions 5 and 6: take over, never remove |
| Bank A and Bank B returned 24 months of transactions within about 10 minutes of linking; Bank C returned about 2 months and said that was all | History length is the institution's; the views say where history begins |
| Brokerage A returned positions and 10 days of activity; Brokerage B returned positions and no activity, though the owner has biweekly contributions | Positions and balances are the dependable part for brokers; older activity is left to the later file-import change |
| 1 of 10 investment accounts had no balance; 6 of 77 positions no cost basis; 1 of 65 securities no ticker; half of checking transactions no merchant name | Requirement 10.9 |
| One account's reported kind changed between two reads | Requirement 10.10 |
| Pending card payments are included (14 at the time) | Requirement 10.7 |
| Permissions end about 12 months after linking (one institution states no end) | Requirements 10.11 and 10.12 |
| Every bank and card transaction carried a category; investment answers carry price, value and price date per position | No category rules and no outside prices are needed for these views |
| Plaid sent the first 30 days at once and the rest of the history minutes later | A first refresh may be partial; a later refresh completes it (Decision 7) |

The keys and tokens from the trial are in Windows Credential Manager under the app's own
service name, `HouseholdApp`: `plaid-client-id`, `plaid-secret`, `plaid-user-id`,
`plaid-items` (a list of login ids) and one `plaid-access:<login id>` per login.

## Goals / Non-Goals

**Goals:**

- Real accounts, balances, transactions, positions and investment activity in the owner's
  profile, read through Plaid when the owner asks.
- A read-only rule that is as strict after this change as before it.
- No test, build or demo ever contacts Plaid.
- No new login used for the five institutions already linked.

**Non-Goals:**

- Filling the history gaps the trial found (file import, a later change).
- Outside prices, the home value, charts, net worth over time, budgets, category editing.
- Refreshing without being asked.
- Removing a connection. Plaid's "remove" address is deliberately left off the written
  list, so the app cannot do it; a connection can only be left unused.
- Moving connections between PCs with the profile (Decision 5).
- Plaid's paid plan. Nothing here depends on it.

## Decisions

### 1. Plaid's free Trial plan is the aggregator

Chosen by the owner after the comparison in explore. SimpleFIN ($15 a year, read-only by
design, GET only) is the fallback if Plaid's Trial is withdrawn or an institution drops
out. Brokerage A's own API was ruled out because its token can place trades. Plaid's own Python
package is not used: it brings its own networking, which would be a second way out of the
PC beside `net.py`.

Facts of the plan that the design leans on: 10 logins for the life of the account; real
data; transactions, investments and liabilities included; no product that moves money or
holdings is available on it.

### 2. Layer 2 of read-only: a written list of POST addresses

`net.py` gains one function, `post_listed(url, body, headers)`. It sends a POST only if
the exact host and path are on a written list, `ALLOWED_POSTS`, kept beside the host list
in `allowed_hosts.py`, each with its reason:

| Address on `production.plaid.com` | Why |
|---|---|
| `/link/token/create` | Starts Plaid's linking page for a new connection or a renewal |
| `/link/token/get` | Asks whether the linking page was finished |
| `/item/public_token/exchange` | Turns a finished link into the login's access token |
| `/item/get` | Reads a login's state, products and permission date |
| `/accounts/get` | Reads accounts and balances |
| `/transactions/sync` | Reads new, changed and withdrawn transactions |
| `/investments/holdings/get` | Reads positions and securities |
| `/investments/transactions/get` | Reads investment activity |
| `/liabilities/get` | Reads card and loan details |

Three of the nine are not reads in the strict sense: they set up or renew a connection at
Plaid. None reaches an account. Left off on purpose: everything else Plaid offers,
including `/item/remove` and every transfer and payment address.

The check in `tools/checks/read_only.py` changes to match:

- `PUT`, `PATCH` and `DELETE` fail anywhere in the engine, as now.
- `POST`, and a request body, are allowed in `net.py` only inside `post_listed`, and
  `post_listed` must call the list check before it builds the request. Anywhere else they
  fail, as now.
- A new check fails if `ALLOWED_POSTS` names a host that is not on the host list, lacks a
  reason, or contains an address from a short "never" list (`/item/remove`, anything under
  `/transfer`, `/payment_initiation`, `/processor`, `/investments/auth`).

*Alternative considered:* keep GET-only by using SimpleFIN. Rejected by the owner on cost
and on Plaid's proven coverage. *Alternative:* let `net.py` POST to any path on an allowed
host. Rejected: the host is Plaid's whole API; the path is what separates a read from
"remove".

### 3. Layer 3 of read-only: only read logins are accepted

Before a login's token is stored, and again at each refresh, the engine reads the login's
product list from `/item/get`. If it holds anything outside `transactions`, `investments`
and `liabilities`, the login is refused (or, at a refresh, skipped and reported). This is
what "read access alone" means for Plaid and it is the test requirement 1.3 was waiting
for. The link request itself asks for transactions, with investments and liabilities as
consent only, exactly as the trial did.

### 4. The Plaid data source

`engine/household/sources/plaid.py` holds `PlaidSource`, built on `DataSource`, with fetch
operations only. `DataSource` (`sources/base.py`) gains three optional operations, each
returning nothing by default:

- `fetch_transaction_changes(cursor)`: added, changed and withdrawn transactions since a
  bookmark, and the next bookmark. Plaid's way of reading transactions; it is what makes
  pending-then-posted and withdrawals come out right.
- `fetch_investment_activity(start, end)`.
- `fetch_liabilities()`.

A source returns plain records in the app's own terms (Decision 8 does the conversion), so
nothing above the source knows Plaid's field names. One `PlaidSource` serves one login.

Plaid's errors are turned into four kinds the rest of the app understands: "needs the owner
to sign in again" (`ITEM_LOGIN_REQUIRED` and its relatives), "not ready yet" (history still
arriving), "refused" (with Plaid's code, never its free text, which may change), and "could
not reach Plaid".

### 5. Connections, and where the tokens live

A new table `connections` in the profile holds, per connection: Plaid's login id, the
institution's name, the permission end date, the transactions bookmark, the time and
outcome of the last refresh. The access token is not there (requirement 2.13). It stays in
Credential Manager as `plaid-access:<login id>`, read through `engine/household/secrets.py`.

**Taking over.** `plaid-items` in Credential Manager lists the login ids made in the
trial. "Take over" reads that list, drops ids the open profile already has, checks each
remaining login (Decision 3), and adds a `connections` row for it. No linking request is
sent. From then on the app keeps `plaid-items` up to date itself, so a login made in one
profile can be seen from another.

**Consequences accepted:**

- A profile restored or moved to another PC has its data but no tokens there. The
  connections view says "not connected on this PC". Connecting again there would use new
  logins, so the documents advise against it until the 10 are no longer a limit.
- Credential Manager is per Windows account, not per profile. A second profile on the same
  PC could take over the same login. That is harmless (it reads the same accounts) and is
  left to the owner.
- Deleting a profile does not delete its tokens. They are the owner's 10 logins and outlive
  any one profile.

*Alternative considered:* tokens inside the encrypted profile, so they travel with it.
Rejected: it breaks requirement 2.5 (every secret in Credential Manager) and would put a
live bank-data credential into every backup copy.

### 6. Connecting and renewing

Both use Plaid's hosted page, as the trial did:

1. The engine asks Plaid for a link (`/link/token/create`, with an empty `hosted_link`
   part; for a renewal, with the login's access token, which Plaid calls update mode).
2. The engine opens the returned address in the default browser (`webbrowser`, as the
   launcher already does for the screen in developer mode). It is Plaid's address, opened
   by Windows in the owner's browser, never in the app's window.
3. A background worker asks `/link/token/get` every 5 seconds, for at most 30 minutes.
4. On success it exchanges the result for an access token, checks the login (Decision 3),
   stores the token in Credential Manager and the connection in the profile. A renewal
   stores only the new permission date. On an abandoned or timed-out page it records that
   no institution was connected.

The connections view states, at the Connect control and nowhere else, that a new
connection uses one of Plaid's 10 logins, with the number used so far as the app knows it.

The request asks for 730 days of transactions (Plaid's maximum; it cannot be raised after
linking) and names the app to Plaid as "Personal finance app". The label Plaid requires
for the user is the random value already stored as `plaid-user-id`.

If the profile is locked or the PC sleeps while waiting, the worker stops. A page finished
after that is not collected; the owner connects again. Plaid creates a login only when the
page is finished, so an abandoned page costs nothing; a page finished after the worker
stopped does cost one. The view therefore says to finish the page before locking.

### 7. The refresh

One refresh at a time, in a background worker; the request that starts it answers at once
and the connections view follows its progress through the state the engine reports.

For each connection, in turn:

1. `/item/get`: state, products (Decision 3), permission date.
2. `/accounts/get`: accounts and balances. This is the free, cached read. The paid
   live-balance call is not on the list.
3. `/transactions/sync` from the stored bookmark until Plaid says there is no more.
4. If the connection has an investment account: `/investments/holdings/get`, then
   `/investments/transactions/get` for the window described below.
5. If it has a card or a loan: `/liabilities/get`.

Everything read is held in memory until every connection has been tried. Then, if anything
differs from what is stored: one safety copy, then one `change()` block that writes all of
it and saves the file once. If nothing differs, only the refresh times are written and no
safety copy is made. A connection that failed contributes nothing and keeps its earlier
data and bookmark (requirement 10.6). If the profile closes during a refresh (lock, sleep,
sign-out), the worker stops and nothing is written.

**Investment activity window.** Plaid has no bookmark for it. The first read asks for the
730 days before today. Later reads ask from 30 days before the newest item held, which
re-reads recent days in case of late corrections. Items are matched by Plaid's id, so
re-reading adds nothing twice. Items are never removed by a refresh: an item missing from a
later answer may only have fallen out of the window.

**History still arriving.** Plaid may answer "not ready" for investment activity, or give
only recent transactions, shortly after linking. The refresh treats that as an ordinary
partial answer: what came is stored, and the bookmark means the next refresh picks up the
rest. The result says so.

**A part that is not given.** Added while building: positions, investment activity, and
card and loan details are each read as a part of their own. If Plaid refuses one because the
institution does not offer it or it is not collected yet, the part is noted in the result
and the rest of the connection is stored. Any other refusal fails the whole connection, as
above. Without this, one institution that offers no card details would never be read at all.

**The demo profile.** Added while building: taking over, connecting and renewing are refused
in the demo profile, and it is never offered the logins held on this PC. Otherwise real
accounts could be read into the profile that tests and screenshots use.

### 8. Turning Plaid's answers into the app's records

Documented as "Calc 3" in `docs/calculations.md`, with the code in
`engine/household/connections/convert.py`:

- **Amounts** arrive as decimal numbers. They become minor units by requirement 4.6
  (`Money.from_decimal_number`, new in `engine/household/money.py`).
- **Sign.** Plaid gives money leaving an account as positive. The app's convention is the
  opposite, so bank and card amounts are negated. Investment activity amounts are negated
  the same way (a buy is money out of cash).
- **Balances.** For a card or a loan the stored balance is what is owed, as a positive
  figure, with the kind of account saying it is a debt. This keeps Plaid's meaning; a later
  net-worth calculation subtracts debts.
- **Quantities and unit prices** are not money: 12.3456 shares at 101.2345 each. They are
  stored as exact decimal text, taken from the number's shortest written form. A position's
  value and cost basis are money and follow requirement 4.6.
- **Dates.** A transaction's date is the posting date Plaid gives; the purchase date is
  kept beside it when given.
- **Not given** is stored as empty (SQL NULL), never as 0 (requirement 10.9).
- **Kinds.** Plaid's type and subtype map to the app's kinds (Decision 9). The reported
  pair is always stored; the app's kind follows it unless the owner has set one
  (requirement 10.10).
- **Currencies.** An amount with no ISO currency code (Plaid's "unofficial" currencies,
  such as crypto) is stored as not given, with the record kept.

### 9. The database layout (migration 2)

A second file under `engine/household/storage/migrations/`. Applied when a profile is next
opened, after the safety copy the existing upgrade path already makes.

| Table | Holds |
|---|---|
| `connections` | Decision 5 |
| `accounts` (rebuilt) | Adds: connection, the institution's own account id, official name, the last digits, reported type and subtype, whether the owner set the kind. Kinds become: checking, savings, credit card, investment, loan, other |
| `balances` | Per account per day: current, available and limit, each a minor-unit amount that may be empty; currency |
| `transactions` (extended) | Adds: the institution's own id (unique per account), pending or not, purchase date, merchant name, category and sub-category as reported, how it was paid |
| `securities` | Institution's id, ticker, name, kind, currency, whether it is cash-like |
| `positions` | Per account, security and day: quantity and price as decimal text, price date, value and cost basis in minor units (cost basis may be empty) |
| `investment_activity` | Institution's id, account, security (may be empty), date, kind and sub-kind, quantity and price as text, amount and fees in minor units, description |
| `card_details`, `loan_details` | Per account, the latest of: statement balance and date, minimum payment, next due date, last payment and date, purchase rate; and for a loan: interest rate, next payment date and amount, maturity date |

SQLite cannot widen a table's list of allowed kinds in place, so `accounts` is rebuilt
inside the migration: new table, rows copied, old table dropped, renamed. The demo's three
accounts carry over.

Per-day records (requirement 10.8) use the PC's local date at the time of the refresh. A
second refresh on the same day replaces that day's record.

### 10. The engine's requests

| Request | Changes data | Does |
|---|---|---|
| `GET /api/accounts` | no | Accounts with latest balance, grouped data for the accounts view |
| `PUT /api/accounts/{id}/kind` | yes | The owner sets an account's kind |
| `GET /api/accounts/{id}/transactions` | no | An account's transactions, newest first, in pages |
| `GET /api/transactions` | no | Every account's transactions together, newest first, in pages, each naming its account |
| `GET /api/holdings` | no | Latest positions per investment account |
| `GET /api/connections` | no | Connections, what needs attention, logins waiting to be taken over, and the state of any refresh or linking under way |
| `POST /api/connections/take-over` | yes | Decision 5 |
| `POST /api/connections` | yes | Starts connecting (Decision 6) |
| `POST /api/connections/{id}/renewal` | yes | Starts renewing |
| `POST /api/connections/refresh` | yes | Starts a refresh (Decision 7) |

All need a signed-in profile and the session key, as every data request does today. The
list of local-record paths checked by `tests/test_app_shell.py` grows by `/api/accounts`
and `/api/connections`. Amounts leave the engine as minor units with a currency, as the
existing rule for the screen requires (requirements 4.3 and 4.4).

A `household connections` command group mirrors the changing requests (`take-over`,
`refresh`, `list`), so the first real refresh can be run and watched from a terminal.

### 11. The views

The views go where the owner's chosen header already has room (`docs/screen-map.md`): the
five tabs settled in the look mock-ups (Overview, Spending, Investments, Assets,
Projections), not new tabs of their own.

| View | Where |
|---|---|
| Accounts (requirement 10.13) | Assets, Accounts |
| Transactions (10.14) | Spending, Register, for all accounts or one |
| Holdings (10.15) | Investments, Holdings |
| Connections (10.16) | Settings, Connections |
| Choosing an account's kind (10.10) | Settings, Account kinds |
| The status panel shown today | Settings, Status |

Setup that is done once or rarely lives in Settings. On 2026-12-13 the owner chose to reach it
from a gear button beside Lock, both drawn as icons in the app icon's style rather than words,
each with its name for screen readers and as a tooltip. Refresh is used often, so it sits in the header itself, with the time of the last
refresh and a mark when a connection needs attention. Tabs with nothing built yet are hidden
until their change builds them; the first tab shown after sign-in is Assets.

All the views are tables built from `DataTable`, `Panel`, `Money` and `Notice`, in the
look already chosen. Copy follows the owner's rule: no explanatory panels. A fact is said once,
where it matters (the 10-login note at Connect; "history begins on" in the Register).

Mock-ups: https://claude.ai/artifact/G9nCKfhAgwM9SnkkQXRUso (private). On 2026-12-13 the
owner preferred layout B of round 1 (accounts on the left, the chosen account on the right)
and set round 1 aside because it gave Accounts, Connections and Status tabs of their own.
Round 2 places the views as above; the owner chose it on 2026-12-13, with Settings and Lock
turned from words into icons. Round 3 drew the two icons; the owner chose set B on 2026-12-13:
a solid gear with a round hole, and a padlock whose shackle is the roof's round-ended stroke
and whose keyhole is the door's square.

### 12. Tests never reach Plaid

- `tests/plaid_double.py` is a stand-in for Plaid: it answers the nine addresses with
  invented data in the shapes recorded from the trial and from Plaid's documents, and can
  be told to play the awkward cases (pending then posted, a withdrawn transaction, a
  missing balance, a login that needs renewal, an error from one institution, history "not
  ready", a login carrying a forbidden product).
- `net.py` sends through one replaceable function. Tests hand in the stand-in. A fixture
  that applies to every test makes the real sender raise, so a test that forgot the
  stand-in fails loudly instead of calling Plaid.
- Credential Manager entries made by tests use test-only names and are removed, as the
  existing protection tests do. The owner's five entries are never read or written by a
  test.
- The demo profile gains invented investment, loan and balance data (requirement 3.5) so
  that screens, style-guide entries and the real-window tests have something to show.

What only the real thing can prove is shown once, with the owner: taking over the five
logins in the real profile and running a refresh, with the owner confirming that a few
balances match the institutions' own sites. Nobody but the owner sees the figures.

### 13. Documents

- New `docs/connected-accounts.md`, registered in `docs/feature-docs.toml`: what it does;
  where data comes from, how it is stored, how it is converted (citing Calc 3), where it
  shows; the trial's findings per institution; upkeep (the 10 logins, yearly renewal,
  another PC).
- `docs/read-only.md`: layer 2 and 3 as they now are, with the nine addresses.
- `docs/privacy.md`: Plaid as the first outside party, what is sent, that Plaid keeps a
  copy, the new Credential Manager rows.
- `docs/local-api.md`, `docs/profiles.md` (layout), `docs/calculations.md` (Calc 3),
  `docs/style-guide.md` (the views), `docs/inspection-checklist.md`, `README.md`.
- `openspec/config.yaml`: the "Read-only" standard is reworded to match requirement 1.2.

## Risks / Trade-offs

- [The read-only rule becomes a list to maintain] → The list is nine lines with reasons, a
  check fails on any POST outside it, and a "never" list guards against the dangerous
  addresses being added by mistake.
- [Plaid changes or withdraws the Trial plan] → Nothing stored depends on Plaid; the data
  already read stays in the profile. SimpleFIN is the named fallback and fits behind the
  same `DataSource`.
- [A login is used up by accident] → Taking over sends no linking request; renewing reuses
  the login; the Connect control states the cost; tests cannot reach Plaid.
- [Plaid holds a copy of the owner's financial data] → Accepted by the owner in explore;
  stated in `docs/privacy.md`.
- [Tokens are tied to this PC's Windows account] → Stated in the documents; a reinstall of
  Windows would lose them. Credential Manager is not backed up by the app.
- [A first refresh stores partial history] → Bookmarks make later refreshes complete it;
  the result and the views say where history begins.
- [An institution's answer has a shape the trial did not meet] → The source skips what it
  cannot read, counts it, and the refresh result says how many records were skipped for
  which institution, without their contents.
- [A refresh of 24 months for five institutions takes tens of seconds] → It runs in the
  background and reports progress.
- [The accounts table is rebuilt in a migration] → A safety copy precedes it; the owner's
  real profile is empty of accounts today; the demo is rebuilt by the tests.
- [The requirement-format check fails until the named tests exist] → Expected during the
  work, as in the last change; it must pass before the pull request.

## Migration Plan

1. Merge. The next time a profile is opened, the app takes a safety copy and applies
   layout 2.
2. The owner opens the real profile, chooses "take over" in the connections view, then
   "Refresh".
3. Rollback: restore the safety copy made in step 1 with the existing restore command, on
   the earlier version of the app. Tokens in Credential Manager are untouched either way.

## Open Questions

- Whether Brokerage A's older activity arrives later or never. It changes nothing in the
  design: whatever comes is stored.
- The exact arrangement of the four views, settled by the mock-up round.
