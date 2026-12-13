# Proposal

## Why

The app protects a profile but holds none of the owner's real figures yet. The owner wants
the accounts read automatically, "some sort of API like connection", at no cost if
possible. Banks do not offer private people an API, so the connection goes through an
aggregator. A trial on 2026-12-13 showed that Plaid's free Trial plan reaches all five of
the owner's institutions, so this change builds on what was proven there.

## What Changes

- **The app reads accounts through Plaid.** A refresh reads, for each connected
  institution: the accounts and their balances, bank and card transactions, investment
  positions, investment activity, and card and mortgage details. The answers are stored in
  the open profile, so the figures are there without Plaid being asked again.
- **The five logins made in the trial are taken over, not made again.** Plaid's free plan
  allows 10 logins for the life of the account and a removed login does not give its place
  back. The app attaches the logins already held in Windows Credential Manager to the
  owner's profile.
- **New institutions are connected in the owner's own browser**, on Plaid's page, where the
  owner signs in on the bank's own site. The app never sees a bank password. A permission
  that is running out (each lasts about a year) is renewed the same way without using
  another login.
- **A refresh happens only when the owner asks.** There is no refresh in the background or
  at sign-in in this change.
- **Reading twice adds nothing twice.** A transaction is held once however often it is
  read; a pending card payment is replaced by its final version; balances and positions
  keep one record per day, so history builds up from the first refresh.
- **Gaps are shown as gaps.** The trial found values that institutions do not give (a
  balance, a cost basis, a ticker symbol). They are stored and shown as "not given", never
  as zero.
- **Four plain views**, in the app's existing look: accounts with balances, transactions,
  holdings, and connections (what is connected, when it was last read, what needs
  attention). Their layout is chosen by the owner from mock-ups before they are built.
- **The read-only rule is reworded, not weakened.** Plaid uses the POST kind of request for
  every call, including pure reads, so "GET requests only" cannot stand. The new rule: GET,
  or POST to a written list of nine named Plaid addresses, none of which can change an
  account. A POST to any other address is refused before it leaves the PC, and a check
  fails if code tries. The open question of how a read-only credential is proven
  (requirement 1.3) is closed: a login that carries any Plaid product beyond transactions,
  investments and liabilities is refused.
- **The first outside host.** `production.plaid.com` joins the allow list, which has been
  empty until now.
- **The demo profile grows** an investment account with positions, a loan and a balance
  history, all invented, so the new views can be developed, tested and shown without real
  data. The demo profile has no connections and never causes a request to Plaid.
- **BREAKING (for the code, not for the owner):** the database layout gains tables and the
  accounts table is rebuilt to allow more kinds of account. Existing profiles are upgraded
  when they are next opened, after a safety copy, as the existing rule requires.

Things the trial showed that this change does not fix:

| Institution | What comes through | What does not |
|---|---|---|
| Bank A | Card, 24 months of transactions, card details | |
| Bank B | Checking, savings, mortgage, 24 months | |
| Bank C | Checking | History older than about 2 months |
| Brokerage A | Accounts, positions, recent activity | Activity older than about 10 days (so far) |
| Brokerage B | Accounts, positions | Any activity (contributions, dividends, trades) |

Out of scope, each a later change: prices from a market-data service, the home value
estimate, importing downloaded files (the remedy for the gaps above), refreshing
automatically, charts and totals over time, editing categories, removing a connection, and
deleting a profile from the profile screen.

## Capabilities

### New Capabilities

- `connected-accounts`: reading the owner's accounts from connected institutions and
  showing them: connections and their upkeep, the refresh, how repeated reads are stored,
  and the accounts, transactions, holdings and connections views.

### Modified Capabilities

- `needs`: adds the top-level need "the owner's accounts in one place", which the new
  requirements trace to.
- `read-only-access`: requirement 1.1 names the further kinds of data a source may fetch;
  requirement 1.2 allows POST to a written list of addresses; requirement 1.3 gains its
  test and loses its open gap.
- `data-privacy`: the allow list holds one host; access tokens stay out of the profile file
  and its copies.
- `app-shell`: connections and the data read through them join the local records that the
  engine's requests may change.
- `profile-backup`: a refresh joins the operations that take a safety copy first.
- `profiles`: the demo profile also holds an investment account, positions, a loan and a
  balance history.
- `money-representation`: an amount received as a decimal number is turned into whole
  minor units by one stated rule.

## Impact

- **New code:** `engine/household/sources/plaid.py` (the Plaid data source),
  `engine/household/connections/` (taking over, connecting and renewing logins; the
  refresh), a second database layout file under `engine/household/storage/migrations/`,
  four screens under `ui/src/screens/`, a stand-in for Plaid used by every test
  (`tests/plaid_double.py`), `docs/connected-accounts.md`.
- **Changed files:** `engine/household/net.py`, `allowed_hosts.py`, `sources/base.py`,
  `demo.py`, `api/__init__.py`, `launcher.py`, `money.py`; `tools/checks/read_only.py`;
  `ui/src/App.tsx`, `ui/src/api/client.ts`, `ui/src/fixtures/sample.ts`; the documents for
  read-only, privacy, the local API, profiles, calculations, the style guide, the
  inspection checklist and the README; the "Read-only" standard in `openspec/config.yaml`.
- **New packages:** none. Plaid is called with Python's own HTTPS library through the
  existing wrapper; Plaid's own package is not used, because it would bring a second way
  to reach the network.
- **Local API:** new requests under `/api/accounts` and `/api/connections`. The ones that
  change something are: refresh, connect, renew, take over existing logins, and set an
  account's kind.
- **Outside systems:** Plaid, for the first time. Plaid's servers see and keep a copy of
  the account data they pass on; the privacy document will say so. What the app sends to
  Plaid is its client id and secret, a login's access token, and date ranges. Nothing else
  about the owner is sent.
- **Secrets:** Plaid's client id and secret and one access token per login, in Windows
  Credential Manager under the names already used in the trial. They are not in the profile
  file, so a profile moved to another PC arrives without its connections.
- **Cost:** none on Plaid's Trial plan. 5 of its 10 logins are used.
- **Checks during the work:** the requirement-format check names tests that do not exist
  until they are written, so it fails until then, as in the last change.
