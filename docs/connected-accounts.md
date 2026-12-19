# Connected Accounts

The app reads your accounts from the institutions that hold them: balances, transactions,
investment positions and activity, and card and loan details. It reads them through Plaid, a
service that holds the connection to each bank and broker. It reads when you ask, and when
you sign in or unlock, and it has no way to change anything at an institution
(`docs/read-only.md`).

- **Code:** `engine/household/sources/plaid.py` (reads one login at Plaid),
  `engine/household/connections/convert.py` (turns Plaid's answers into the app's records),
  `engine/household/connections/store.py` (the list of connections, taking over, the
  read-only check), `engine/household/connections/linking.py` (connecting and renewing),
  `engine/household/connections/refresh.py` (the refresh),
  `engine/household/connections/views.py` (what the views are given),
  `engine/household/launcher.py` (the `household connections` commands),
  `engine/household/allowed_hosts.py` (the one host and the nine addresses the app may use),
  `engine/household/storage/migrations/002_connected_accounts.sql` (the tables)
- **Runs:** when you choose Take over, Connect, Renew or Refresh, and at no other time
- **Tests:** `tests/test_connections.py`, `tests/test_refresh.py`,
  `tests/test_connected_api.py`, `tests/test_launcher.py`,
  `tests/test_plaid_source.py`, `tests/test_convert.py`, `tests/test_layout.py`,
  with `tests/plaid_double.py` standing in for Plaid

## Where the data comes from

Plaid, on its free Trial plan. The plan allows 10 logins for the life of the Plaid account.
One login is one sign-in at one institution, and it covers every account you have there. A
login that is removed does not give its place back, so the app has no way to remove one.

For each login the app asks Plaid for:

| What | Plaid address | Notes |
|---|---|---|
| The login's state, products and the date its permission ends | `/item/get` | Asked first, every time |
| Accounts and balances | `/accounts/get` | The balance Plaid last collected; the paid live-balance call is not used |
| Bank and card transactions | `/transactions/sync` | Only what was added, changed or withdrawn since the last read |
| Positions and securities | `/investments/holdings/get` | Only for a login with an investment account |
| Investment activity | `/investments/transactions/get` | Only for a login with an investment account |
| Card and loan details | `/liabilities/get` | Only for a login with a card or a loan |

Plaid's own software package is not used. It brings its own way of contacting the internet,
which would be a second way out of the PC beside `engine/household/net.py`.

### What each institution gave when first tried (2026-12-13)

| Institution | Accounts | What came | What did not |
|---|---|---|---|
| Bank A | 1 credit card | 24 months of transactions, pending ones included; statement details | |
| Bank B | 2 savings, 1 checking, 1 mortgage | 24 months of transactions; mortgage details | |
| Bank C | 1 checking | About 2 months of transactions | Older history, which Bank C does not give to Plaid |
| Brokerage A | 2 retirement, 2 brokerage | Positions with prices and cost basis | Activity older than 10 days, so far |
| Brokerage B | 6 investment | Positions with prices | All investment activity; cost basis on some positions; the balance of one account |

Plaid sends the newest 30 days of transactions at once and the rest of the history some
minutes later, so a first refresh straight after connecting may hold only part of the
history. The next refresh brings the rest.

## How Plaid's answers become the app's records

By the rules of Calc 3 in `docs/calculations.md`: amounts become whole cents, money going
out becomes negative, shares and unit prices are kept as exact text, and anything the
institution did not give is stored as "not given", never as 0.

Plaid's error messages are reduced to four kinds the rest of the app understands:

| Kind | Meaning | Example of Plaid's code |
|---|---|---|
| Needs a new sign-in | The institution wants you to sign in again | `ITEM_LOGIN_REQUIRED` |
| Not ready | Plaid is still collecting this; a later refresh will have it | `PRODUCT_NOT_READY` |
| Refused | Anything else Plaid refuses. Its code is kept; its free text is not, because the text may hold anything | `INSTITUTION_DOWN` |
| Could not reach Plaid | No internet, or no answer in time | |

A record the app cannot read (an amount sent as text, a missing date) is skipped and
counted. The count is reported; the record's contents are not.

## Connections

A connection is one login at Plaid. The profile keeps a row for it: Plaid's id of the
login, the institution's name, the date the permission ends, a bookmark for transactions,
and when it was last refreshed and how that went. Connections belong to the profile that
made them; another profile does not see them. The demo profile never takes a connection.

**The access token is not in the profile.** Each login has a token, which is what lets the
app read it. Tokens stay in Windows Credential Manager on this PC, so no copy of a profile
(a safety copy, a backup, a file moved to another PC) carries one. Credential Manager
holds, under the name `HouseholdApp`:

| Entry | Holds |
|---|---|
| `plaid-client-id`, `plaid-secret` | The app's own keys at Plaid. You typed these in yourself; the app never writes them |
| `plaid-user-id` | A random label Plaid requires. It says nothing about you |
| `plaid-items` | The ids of the logins held on this PC |
| `plaid-access:<login id>` | One access token per login |

The app never deletes any of these, and it has no way to remove a login at Plaid.

### Taking over

The five logins made when Plaid was first tried are already in Credential Manager. "Take
over" attaches every login held on this PC that the open profile does not have yet. For
each one the app asks Plaid once for the login's state, to learn the institution's name and
to check that the login is read-only. No login is created, so none of the 10 is used.

### The read-only check

A login is accepted only if its products at Plaid are among transactions, investments and
liabilities. Anything else, and the login is refused by name and its token is not kept. The
check runs before a login is stored and again at the start of every refresh: a login that
has gained another product is not read, and the connections view says why.

### Connecting a new institution

1. The app asks Plaid for a linking page and opens it in your default browser. The page is
   Plaid's own; the app's window never shows it, and the app never sees your bank password.
   The app opens the page only if its address is https and Plaid's.
2. You pick the institution and sign in on the institution's own site.
3. Meanwhile the app asks Plaid every 5 seconds whether the page was finished, for at most
   30 minutes.
4. When it was, the app collects the new login, runs the read-only check, puts the token in
   Credential Manager and adds the connection to the profile.

**Finishing the page uses one of the 10 logins, for good.** Closing the page without
finishing uses none. If the profile is locked while the page is open, the app stops
waiting: a page finished after that still uses a login, but the app does not collect it. So
finish the page before locking the PC.

The app asks for 730 days of transactions, which is the most Plaid gives and cannot be
raised later. It names itself to Plaid as "Personal finance app".

### Renewing

An institution's permission lasts about 12 months (one of the five states no end). The
connections view says when one ends within 30 days, has ended, or when the institution asks
for a new sign-in. Renewing opens Plaid's page for that same login. It keeps the login, so
none of the 10 is used, and stores the new date the permission ends.

### On another PC

A profile restored or moved to another PC has all its data but no tokens there, and each
connection shows "Not connected on this PC". Connecting again on that PC would use new
logins. Until the 10 are no longer a limit, refresh on the PC that holds the tokens. A
reinstall of Windows loses the tokens too: Credential Manager is not backed up by the app.

## The refresh

A refresh starts when you choose Refresh, and by itself each time you sign in, unlock or set
a new password, if the profile has at least one connection (requirement 10.30). A profile
with none, such as the demo, starts none. If the app was locked during a refresh and is
unlocked straight away, the new refresh waits for that one to stop, then starts.

One refresh runs at a time, in the background. For each connection in turn:

1. The login's state and products (`/item/get`). A login that is no longer read-only, or
   that needs a new sign-in, is not read further.
2. Accounts and balances.
3. Transactions since the stored bookmark, page by page, until Plaid has no more.
4. If the connection has an investment account: positions, then investment activity.
5. If it has a card or a loan: card and loan details.

When every connection has been tried, daily market prices are read from Tiingo for the
days no one priced: a symbol's first 2 years, `SPY`, and the trading days a holding has no
price from Tiingo or the broker (`docs/investments.md`). Then home values: RentCast is
asked for each property due for an estimate, and Zillow's home value index is read when
it is due (`docs/assets.md`). A failure at Tiingo, RentCast or Zillow never stops the
refresh: the result names what was not read, and the rest is stored as usual.

Everything read is held in memory until then. Then:

- If anything differs from what the profile holds, a safety copy of the profile is made
  (`docs/backups.md`) and everything is written and saved in one go.
- If nothing differs, only the times of the refresh are written and no copy is made.
- A connection that failed contributes nothing. Its earlier data and its bookmark stay, so
  the next refresh picks up where the last good one ended.
- If Plaid could not be reached for any connection, or the profile was locked during the
  refresh, nothing at all is written, and no prices or home values are asked for.

**The result is kept.** When a refresh ends, what it said is kept in the profile, in place of
the one before: when it ran, the overall line, the prices and home-values lines, and one line
for each connection (requirement 10.29). Settings › Connections › Last refresh shows it, also
after the app is closed or locked and opened again. This is a small save of its own, with no
safety copy. Every result is kept, including "There are no connections to refresh.", Plaid
not being reached and an unexpected error. A refresh stopped by the profile locking is not
kept, since a locked profile cannot be written, so the result before it stays.

Step 4 or 5 may be refused on its own: the institution does not offer it, or Plaid is still
collecting it. That part is then noted in the result and the rest of the connection is
stored.

**Investment activity** has no bookmark at Plaid. Every read asks for the 730 days before
today, because Plaid can add older items, and correct recent ones, after the first read. An
item is matched by its id, so reading it twice stores it once. A refresh never deletes an activity item: one that is missing from a later
answer may only have fallen out of the days asked for.

## What is stored

In the profile's database (`docs/profiles.md`), converted by Calc 3:

| Table | Holds | Kept how |
|---|---|---|
| `connections` | One row per login | |
| `accounts` | Name, kind, currency, last digits, the institution's own id and its reported type and subtype | The kind follows the reported type unless you have set it yourself; then yours is kept and the reported one is stored beside it |
| `balances` | Current, available and limit | One record per account per day (the PC's date). A second refresh on the same day replaces that day's record |
| `transactions` | Date, description, amount, merchant, category, pending or not | Once each, by the institution's id. A pending payment is replaced by its posted form, which keeps the owner's own category for it (`docs/cash-flow.md`). A transaction the institution withdraws is removed |
| `securities` | Ticker, name, kind | Once each |
| `positions` | Quantity, price and its date, value, cost basis | One set per account per day, replaced as a whole by a second refresh that day |
| `investment_activity` | Date, kind, quantity, price, amount, fees | Once each; never removed |
| `card_details`, `loan_details` | Statement balance, minimum payment, due dates, interest rate; for a loan, also its maturity date, original amount and term | The latest only |
| `last_refresh` | What the latest refresh said: when it ran, its lines, and each connection's line, as JSON | One row; each finished refresh replaces it |

## From a terminal

The same things can be done without the screen. Each command asks for the profile's
password without showing it, opens the profile, does its work and closes it again. Close
the app's window first: a profile is open in one place at a time.

```powershell
uv run household connections list home       # the connected institutions and what needs attention
uv run household connections take-over home  # attach the logins already held on this PC
uv run household connections refresh home    # read every connected institution now
```

`refresh` names each institution as it is read, then says for each what was stored, in
counts only (accounts, transactions, positions), and whether a safety copy was made.
Connecting a new institution and renewing are done from the screen.

The requests the screen uses are listed in `docs/local-api.md`.

## Where it shows on the screen

The views sit in the tabs already chosen for the app (`docs/screen-map.md`):

- **Assets, Accounts** (`ui/src/screens/AccountsScreen.tsx`): every account by kind, with
  its institution, latest balance, a small line of its last 12 months and their change, and a
  subtotal for each kind. Under the list, the net of all accounts: what the accounts hold less
  what credit cards and loans owe. The chosen account sits beside the list: its balance and
  that balance's date, its change over the 12 months in money, a chart of its month-end
  balances, a table of each month's money in, money out and balance at the month's end (the
  current month reads "so far", and an account with no transactions shows a dash for in and
  out), and its 6 latest transactions with a way into the Register, or its positions for an
  investment account. The months come from the engine (`GET /api/accounts` for the lines,
  `GET /api/accounts/{id}/months` for the table); how they are worked out is in
  `docs/calculations.md`, Calc 17.
- **Cash flow, Register** (`ui/src/screens/TransactionsScreen.tsx`): every account's
  transactions together, newest first, each naming its account; the picker at the right of
  the views row narrows it to one account.
- **Investments, Holdings** (`ui/src/screens/HoldingsScreen.tsx`): each investment account's
  positions.
- **Settings**, reached from the gear beside Lock: Connections
  (`ui/src/screens/ConnectionsScreen.tsx`), Account kinds
  (`ui/src/screens/AccountKindsScreen.tsx`) and Status.
- **The refresh line** at the right of the header (`ui/src/components/RefreshLine.tsx`): when
  the data was last refreshed, Refresh, and a "!" mark with how many connections need
  attention, which leads to Settings, Connections. It is shown once the profile has a
  connection.

`ui/src/SignedIn.tsx` asks the engine for each view's data when it is opened, and asks about
the connections every 2 seconds while a refresh or a link is under way. When the profile is
locked, all of it is dropped from the screen.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above.
