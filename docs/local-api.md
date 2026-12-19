# The Local API

The app has two halves: the **engine**, which holds the data and does the calculations, and
the **screen**, which shows them. The screen asks the engine for everything through the
local API described here. Nothing else on the screen fetches data, which is what will let
the screen run in its own window later without being rewritten (requirement 5.5).

- **Code:** `engine/household/api/__init__.py` (the requests),
  `engine/household/protection/signin.py` (the sign-in state), `engine/household/api/session.py`
  (the session key and the rules sent with every answer),
  `engine/household/connections/views.py` (what the accounts, transactions and holdings
  views are given), `engine/household/investments/views.py` (what the Investments views
  are given), `engine/household/launcher.py`
  (starting the engine), `ui/src/api/client.ts` (the screen's one data client)
- **Runs:** whenever the app is running, on 127.0.0.1. Started with `uv run household` the
  port is 8321; started by the window program it is a free port chosen at that start.
- **Tests:** `tests/test_app_shell.py`, `tests/test_sign_in.py`, `tests/test_privacy.py`,
  `tests/test_connected_api.py`, `tests/test_investments_api.py`,
  `ui/src/App.test.tsx`

## Who can reach it

Only this PC. The engine listens on the loopback address 127.0.0.1 and refuses to start on
any other address (requirement 5.1), so other devices on your home network and the internet
cannot connect. It also refuses requests that are addressed to any name other than
`127.0.0.1` or `localhost`, which stops a web page from reaching it under a disguised name.

Being on this PC is not enough either. The engine answers only the one window or browser tab
it was started for, which proves itself with a key (next section).

## The session key

Other programs on the PC, and pages open in a browser, can all send requests to 127.0.0.1.
So that none of them gets figures from the engine, every start of the engine has a key
(requirements 5.8 and 5.9):

1. Whoever starts the engine has a **start-up key**: 32 random bytes. The window program
   makes one and hands it to the engine through the setting `HOUSEHOLD_START_KEY`; with
   `uv run household` the engine makes its own.
2. The window (or the browser tab that `uv run household` opens) first loads
   `/enter?key=...`. If the key is right and has not been used, the engine makes a second
   random value, the **session key**, hands it over as a cookie, and sends the window on to
   the screen. The start-up key is now used up; presenting it again is refused.
3. Every later request carries the cookie automatically. A request without it gets code 401
   and one sentence saying the address answers only the window it was started for. That
   applies to the screen's own files as well as to `/api/`.

The cookie is marked so that page scripts cannot read it (`HttpOnly`) and so that it goes
only with requests made from the engine's own pages (`SameSite=Strict`). It has no expiry
date and each start makes new keys, so nothing from one start works on the next. The
screen's code knows nothing about any of this.

`uv run household --no-browser` prints the `/enter` address instead of opening it. Open it
once and that browser is the engine's session.

**A limit of the browser route:** browsers share a cookie between every port on one host, so
a browser that has entered also sends the session cookie to any other program serving pages
on 127.0.0.1 on this PC. Those are your own programs, and the window is not affected,
because it never visits another address. It is also what lets the screen's development
server (below) work.

## Rules sent with every answer

| Rule | What it does | Requirement |
|---|---|---|
| `Cache-Control: no-store` on every answer under `/api/`, on `/enter` and on every refusal | A browser, and the window's browser part, keeps a cache on disk. This keeps figures out of it. The screen's own files may be cached; they hold no data. | 2.8 |
| A content security policy on every answer | Tells the browser part that a page may load scripts, styles, fonts and images from the engine only, and may contact the engine only. No address is named in it. Scripts written into a page are refused; style attributes are allowed, because the screen sets sizes that way. | 5.10 |

## Signing in

The session key says *which program* may ask. Sign-in says *which person*. It is checked
after the session key, by the engine itself, so neither a screen nor another program can
skip it (requirement 8.3). The engine is in one of three states, and `/api/status` reports
which:

```
            sign in (password)                      Lock, PC locked, PC asleep
 signed out ------------------>  open: <profile>  ---------------------------> locked: <profile>
     ^                               |    ^                                        |
     |                               |    +------------- unlock (password) --------+
     +---- "Switch profile" ---------+----------------------------------------------+
```

"Locked" and "signed out" are the same inside the engine: it holds nothing of the profile.
The difference is only that the engine remembers which profile to offer, so the screen can
say "home is locked". Profile names can be listed before sign-in, because the sign-in
screen needs them; nothing else about a profile can. How the password is checked, the wait
after a wrong one and the recovery key are described in `docs/profile-protection.md`.

Passwords travel from the screen to the engine in the body of a request, over the loopback
address on this PC. Reading that traffic needs administrator rights on the PC. The engine
logs warnings only, and never the body of a request.

## Every request the engine accepts

| Method | Path | Changes data | What it does |
|---|---|---|---|
| GET | `/enter` | no | Exchanges the start-up key for the session key, once, and sends the caller on to the screen. |
| GET | `/api/status` | no | Reports the app name, the version, the name of the open profile or of the locked one, whether a new recovery key is waiting to be saved, when the newest backup copy was made or why this sign-in made none, and how many requests this PC sent to RentCast this month, beside RentCast's 50 free and the app's stop at 10 (read from this PC's settings, so it shows signed out too). |
| GET | `/api/profiles` | no | Lists the profile names, says which was used last, and gives the demo profile's published password. |
| POST | `/api/profiles` | yes | Creates a profile from a name and a password, opens it, and answers with its recovery key. |
| PUT | `/api/profiles/open` | yes | Signs in: opens the named profile with its password. Any other open profile is closed. If the profile has a connection, a refresh starts in the background (requirement 10.30). |
| DELETE | `/api/profiles/open` | yes | Locks: closes the open profile. |
| POST | `/api/profiles/open/recovery-key/copy` | yes | Puts the recovery key that was just issued on the Windows clipboard, marked to stay out of clipboard history. The request carries no text. |
| DELETE | `/api/profiles/open/recovery-key` | yes | The owner has saved the key and continued; the engine forgets it. |
| GET | `/api/accounts` | no | Lists every account of the open profile with its kind, institution, latest balance and that balance's date, and for an investment account whether it is Retirement or Brokerage; each also carries how many transactions it has, its balance at each of the last 12 month ends and their change (requirement 10.13, Calc 17). |
| PUT | `/api/accounts/{account_id}/kind` | yes | The owner sets an account's kind, which later refreshes keep. With no kind given, the account goes back to what its institution reports. |
| PUT | `/api/accounts/{account_id}/investment-type` | yes | The owner sets an investment account to `retirement` or `brokerage`, which later refreshes keep. With no type given, the account goes back to following its reported subtype (`docs/investments.md`). Refused for an account that is not an investment account. |
| GET | `/api/funds` | no | Settings › Account kinds: each fund held today, largest first (one the bank calls a mutual fund or an ETF, or one the owner has set; never a cash-like one), with its symbol, name, accounts, value, the bank's word for it, and the owner's choice: `kind` (one kind), or `split` (the shares of US stocks, International stocks, Bonds and Cash), or neither (requirement 12.60, `docs/investments.md`). |
| PUT | `/api/funds/{security_id}/kind` | yes | The owner sets a fund's kind, which later refreshes keep. The body is `{ "kind": "us_stocks" }` (or `international_stocks`, `bonds`, `cash`, `other`); `{ "kind": null }` to go back to the bank's kind; or `{ "split": { "us_stocks": 54, "international_stocks": 36, "bonds": 10, "cash": 0 } }`. A split's shares are whole numbers from 0 to 100 adding up to 100, or it is refused with "Shares add up to 100%." and nothing changes; a split with one share of 100 is stored as that kind (12.61, 12.62). Refused for a security that is not a fund. |
| GET | `/api/accounts/{account_id}/months` | no | One account's last 12 months, newest first: money in, money out and the balance at each month's end, the current month so far (requirement 10.28, Calc 17). |
| GET | `/api/accounts/{account_id}/transactions` | no | One page (100) of an account's transactions, newest first, with the number of pages and the date its history begins. Each one carries its category and where that came from (you, a rule, the bank's label, or none), its vendor, its bank label and how often it repeats. `?show=all`, `to_sort`, `recurring` or `one_time` filters them; `?vendor=` with a vendor's key, and `&direction=in` or `out`, narrows them to that vendor's transactions that way. Then `?q=` (up to 100 characters) searches descriptions, vendors and amounts, `?categories=` (category ids, comma separated) keeps only those categories, and `?sort=date`, `account`, `description`, `category` or `amount` with `&order=asc` or `desc` sorts them (requirements 11.40 to 11.42). The answer counts those to sort, and gives `of`, how many there are before the search and the categories (11.43). |
| GET | `/api/accounts/history` | no | Settings › History: each bank and card account with the days it holds from Plaid and from imports, the day its history begins and each of its imports (its days, how many transactions, the day it was made), on a month scale from the earliest month any account holds, and at least 24 months back (`docs/statement-import.md`). |
| POST | `/api/accounts/history/imports` | yes | Imports a bank's OFX file, sent as `{ "file": "<the file's bytes in base64>" }`. Each bank and card account in it is matched to one of the owner's by its last 4 digits, and only the days before Plaid's history for that account are added, each transaction once. A safety copy of the profile is made first. Answers what each account gained, the vendor's usual category and To sort counts, the balance check, and the accounts in the file that were skipped. The file is read in memory and not kept. |
| DELETE | `/api/accounts/history/imports/{import_id}` | yes | Removes an import: its transactions, with any category the owner gave them, after a safety copy. |
| GET | `/api/transactions` | no | The same for every account together; each transaction names its account. |
| GET | `/api/transactions/{transaction_id}/vendor` | no | The chosen transaction's vendor, in the same direction: how many transactions and since when, the usual amount and rhythm, the 12 months to this one with their total, and its 8 latest other transactions (requirement 11.35, Calc 4). |
| GET | `/api/overview` | no | The Overview for `?period=mtd`, `3m`, `6m`, `ytd` or `1y` (MTD when none is given): net worth, spending, income and the usual, spending by group, the latest transactions, how many transactions are still to sort and the 10 latest of them (as the Register's To sort filter counts), and for MTD what is still to come this month. |
| GET | `/api/cash-flow/year-grid` | no | Spending of each group and its categories in each of the last 12 months, and income from each source over the same months. |
| GET | `/api/cash-flow/calendar` | no | Spending on each day of `?month=YYYY-MM` (this month when none is given), split by group, with each day's money in and bills due, the month's transactions, and a usual month added up by day. |
| GET | `/api/cash-flow/by-category` | no | One group's (`?group=`) or category's (`?category=`) last 12 months against its usual month, and its transactions. |
| GET | `/api/cash-flow/income` | no | Income from each source in each of the last 12 months against a usual month, with the deposits of the 12 months; shown in By category with Income chosen. |
| GET | `/api/cash-flow/recurring` | no | Recurring items by how often they come, each with its due days over the 12 calendar months from this one, the recurring money in and out a month, what is due in the next 30 days, the bills ahead by month, and the vendors to sort (requirements 11.32 to 11.34, Calc 6). |
| GET | `/api/categories` | no | The groups in the owner's order with their categories, each with whether it is Essential and whether it is Everyday, the vendor rules, and the bank labels seen in the last 12 months with their categories. |
| GET | `/api/categories/transactions/{transaction_id}/reach` | no | How many other transactions a rule "every time" for this transaction's vendor would move into `?category=`. |
| POST | `/api/categories/groups` | yes | Adds a group, last in the owner's order, with what it counts as. |
| PUT | `/api/categories/groups/{group_id}` | yes | Renames a group, changes what it counts as, or moves it to a place in the order. |
| POST | `/api/categories` | yes | Adds a category, last in the group it names. |
| PUT | `/api/categories/{category_id}` | yes | Renames a category, marks it Essential or Discretionary, or marks it Everyday or not; any of the three may be given. |
| PUT | `/api/categories/transactions/{transaction_id}` | yes | Sets one transaction's category, or with `every_time` the rule for its vendor. A category of null clears the change. |
| DELETE | `/api/categories/vendor-rules/{rule_id}` | yes | Removes a vendor rule. |
| PUT | `/api/categories/bank-labels/{label}` | yes | Matches a bank label to a category, or with null sends it to "To sort". |
| PUT | `/api/recurring/vendors` | yes | Marks a vendor Recurring or One-time, or with null forgets the mark. |
| GET | `/api/assets/net-worth` | no | Net worth for `?period=1Y`, `2Y` or `All` (2Y when none is given): today's figure, its change over the period and its percent, the period's saved, markets and home values, each month end of the line, each month's parts, a table of each kind at 5 month ends with its change, the parts held at an earliest balance or today's value, and whether Zillow is named as the source (`docs/assets.md`). |
| GET | `/api/assets/debts` | no | Each loan, the one linked to a primary residence first and the rest by amount owed, with what is owed, its rate, its payment split into principal and interest and escrow, its next due date, the month it is paid off and its principal and interest for each year; then each card with what is owed, its statement, minimum, due date and rate, and the cards' total. |
| GET | `/api/properties` | no | Each property with its address and details, its value, latest RentCast estimate, what is owed on its loan, its equity and its area's slowest, typical and fastest yearly growth; the loan accounts a property can be linked to; and whether Zillow is named as the source. |
| POST | `/api/properties` | yes | Adds a property: a name, a use (`primary` or `second`), the street, city, 2-letter state and 5-digit ZIP code, optional beds, baths, square feet and month bought (`YYYY-MM`), a value source (`rentcast` or `own`, with `own_value_minor` for the latter), and a loan account or null. Answers its id. |
| PUT | `/api/properties/{property_id}` | yes | Replaces a property's record with the same fields. Its estimates are kept. |
| DELETE | `/api/properties/{property_id}` | yes | Removes a property and its estimates. A linked loan account is not changed. |
| GET | `/api/holdings` | no | The latest positions of each investment account, with each account's total value. |
| GET | `/api/investments/holdings` | no | Holdings: every holding of `?accounts=all`, `retirement` or `brokerage`, rolled up `?by=holding` or grouped `?by=account`, with the value, what was paid, the gain, today's change and the largest holding; each row carries its weekly closes over 2 years and its kind (Cash, Funds, Single stocks, Bonds or Other), and the figures what the money is in by kind (requirements 12.47 to 12.49, `docs/investments.md`). |
| GET | `/api/investments/holdings/{security_id}` | no | One holding opened, for the same `?accounts=`: the average paid, the gain by term, 24 months of closes with each buy, and its lots by account. |
| GET | `/api/investments/performance` | no | Performance for `?period=3m`, `6m`, `ytd`, `1y` or `2y` (2Y when none is given) and `?accounts=all`, `retirement`, `brokerage` or an account's id: the figures, each account's daily return and value with the S&P 500's, the breakdown, the by-account table, and any account whose past value is far from its balance. |
| GET | `/api/investments/trades` | no | Trades for `?accounts=`, `?term=any`, `long` or `short`, and `?sold=last-2-years` or a year: the figures, each trade sold, the groups, and for Brokerage whatever the filters, the tax for each year and the lots long term soon. `?q=` (up to 100 characters) narrows the trades to those whose symbol, security name or account holds every word, and `?gain=any`, `gains` or `losses` to those with a gain or with a loss or none (requirements 12.55, 12.56); the answer repeats both and gives `of`, how many trades there are before them (12.58). |
| GET | `/api/settings/tax-rates` | no | The tax rates for income, long term and state, and their defaults. |
| PUT | `/api/settings/tax-rates` | yes | Keeps the tax rates `{income, long_term, state}`, each a percent from 0 to 60 with at most 2 decimal places; `{defaults: true}` puts back 22, 15 and 5. |
| GET | `/api/settings/assumptions` | no | The projections' assumptions: the market return low, expected and high, income raises and inflation, each a percent a year, where money left over goes, and their defaults (`docs/projections.md`). |
| PUT | `/api/settings/assumptions` | yes | Keeps the projections' assumptions `{return_low, return_expected, return_high, raise, inflation, left_over}`: returns from -20 to 30 with low ≤ expected ≤ high, raises from -10 to 20, inflation from 0 to 20, each with at most 2 decimal places, and `cash` or `investments`; `{defaults: true}` puts back 4.5, 7.5, 9.5, 3.5, 2.5 and `cash`, leaving the tax rates as they are. |
| GET | `/api/projections/monthly` | no | Projections › Monthly: a usual month from income to cash growth with its six kinds of spending, the set-aside for one-time costs, the cash cushion, each of the last 12 months and the next 6 by kind, cash at each of the next 12 month ends with the bills named, and the one-time costs of the last 12 months. Worked out on request; nothing is kept. |
| GET | `/api/projections/long-term` | no | Projections › Long term: net worth and each of its parts today and every year for 20 years, expected, low and high, with today's dollars; the assumptions used, the contributions, the year the mortgage is paid off, the parts held level, and the first year cash falls below 0. Worked out on request; nothing is kept. |
| GET | `/api/connections` | no | Lists the connected institutions and what needs attention, how many logins held on this PC are waiting to be taken over, how many of Plaid's 10 logins are used, and how a refresh or a linking page under way is going. With no refresh since the profile was opened, the result kept from the last one (requirement 10.29). Contacts nothing outside the PC. |
| POST | `/api/connections/take-over` | yes | Attaches the logins already held on this PC to the open profile. Asks Plaid once about each; creates no login. |
| POST | `/api/connections` | yes | Starts connecting a new institution: opens Plaid's page in the owner's default browser and waits for it in the background. |
| POST | `/api/connections/{connection_id}/renewal` | yes | Starts renewing a connection on Plaid's page, with the login it already has. |
| POST | `/api/connections/refresh` | yes | Starts a refresh in the background: reads every connection of the open profile and stores what was read. |
| POST | `/api/profiles/{name}/password` | yes | Sets a new password, given the recovery key or the Windows account, and opens the profile, starting a refresh if it has a connection. For the Windows account the engine first checks that the account can open the profile on this PC, then has Windows show its own prompt; it answers 403 if the account cannot open it or Windows does not confirm, and the password is unchanged. |

`tests/test_app_shell.py::test_changing_routes_are_local_only` compares this table with the
engine's own description of itself. It fails if a request is added without being listed
here, if the "Changes data" column is wrong, or if a request that changes data touches
anything other than the owner's local records: profiles, accounts, connections and the
data read through them, categories, settings and properties (requirement 5.3). No request reaches a
financial account. See `docs/read-only.md`.

The four `/api/connections` requests that change data are the only ones that make the engine
contact anything outside the PC, and what they send is a read or sets up a read-only
connection (`docs/connected-accounts.md`). They answer at once with code 202; the work goes
on in the background and `GET /api/connections` reports how it is going. Amounts are sent
as whole minor units with a currency code, and an amount the institution did not give is
sent as nothing at all, never as 0.

## When a request is refused

A refused request comes back with a short message in plain language and one of these codes:

| Code | Meaning |
|---|---|
| 400 | A period, month, filter, kind of group or recurring mark is not one the app knows, a name is empty or too long, the profile name uses characters that are not allowed, a new password is shorter than 12 characters, what was typed cannot be a recovery key, the request was badly formed, or it was addressed to a name other than this PC's. |
| 401 | The request did not carry the session key, or `/enter` was given a wrong or used-up key. |
| 403 | A wrong password or recovery key, or Windows did not confirm the person. After a wrong password the answer states the wait in seconds. Also: a connection was asked for in the demo profile. |
| 404 | There is no profile with that name, or no account, connection, transaction, group, category, vendor rule or import with that number. |
| 409 | A profile with that name already exists, or the profile is open in another copy of the app. Also: a group or category with that name already exists, capital letters ignored. Also: a refresh or a linking page is already under way, there is nothing to take over, or Plaid's keys or a connection's token are not on this PC. |
| 502 | Plaid refused a request or could not be reached. |
| 413 | A bank's file sent for import is larger than 15 MB. |
| 422 | The profile's file is damaged, or was written in a format this version does not know. Also: a bank's file cannot be imported: it is not an OFX file, it holds only investment accounts, no account in it matches one of the owner's, or it holds nothing before Plaid's history. |
| 423 | The request needs an open profile and none is open. |
| 429 | A wait after wrong passwords is in force. The answer states the seconds left, and the password offered was not looked at. |
| 503 | The change could not be saved, so it did not happen. |

A badly formed request is answered with one fixed sentence. The usual answer would repeat
what was sent, which for these requests could be a password.

## How the screen is served

For normal use the screen is built once (`npm --prefix ui run build`) and the engine serves
the built files itself, so starting the engine is all it takes to use the app. During
development the screen can instead run on its own local server with instant reloading
(`npm --prefix ui run dev`), which forwards `/api` requests to the engine. Start the engine
with `uv run household --no-browser`, open the `/enter` address it prints once in the same
browser, and the development server's requests then carry the session key.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. Every request the engine accepts must appear in the table, in the same row format,
because a test reads the table.
