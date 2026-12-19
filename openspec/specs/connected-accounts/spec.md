# connected-accounts Specification

## Purpose

Reads the owner's accounts from connected financial institutions and shows them: which
institutions are connected and how they are kept working, how a refresh stores what it
reads, and the accounts, transactions, holdings and connections views.

## Requirements

### Requirement: 10.1 Connections belong to a profile
Each profile SHALL hold its own list of connected institutions.

**Rationale:** Profiles are separate sets of data; a connection made for one must not feed another.
**Traces to:** 10, 3
**Verified by:** Test: `tests/test_connections.py::test_connections_belong_to_a_profile`

#### Scenario: Two profiles
- **WHEN** `home` holds 2 connections and `rental` holds 0, and `rental` is opened
- **THEN** the connections list is empty and a refresh contacts no outside service

#### Scenario: The demo profile
- **WHEN** the demo profile is built
- **THEN** it holds 0 connections

### Requirement: 10.2 A login already held on this PC is taken over
The app SHALL attach a Plaid login already held in Windows Credential Manager to the open profile without creating a login at Plaid.

**Rationale:** Plaid's free plan allows 10 logins for the life of the account; the 5 made in the trial are to be used, not made again.
**Traces to:** 10
**Verified by:** Test: `tests/test_connections.py::test_existing_logins_are_taken_over`

#### Scenario: Logins from the trial
- **WHEN** Credential Manager holds 5 logins that the open profile does not, and the owner takes them over
- **THEN** the profile lists 5 connections with their institutions' names and 0 linking requests were sent to Plaid

#### Scenario: Nothing to take over
- **WHEN** every login in Credential Manager is already in the open profile
- **THEN** the app says there is nothing to take over and the profile is unchanged

### Requirement: 10.3 An institution is connected in the owner's browser
The app SHALL start a new connection by opening Plaid's linking page in the owner's default browser.

**Rationale:** The owner signs in on the bank's own site; the app and its window never see a bank password or show an outside page.
**Traces to:** 10, 2
**Verified by:** Test: `tests/test_connections.py::test_connecting_runs_in_the_browser`

#### Scenario: The owner finishes linking
- **WHEN** the owner starts a connection and completes Plaid's page for `First Example Bank`
- **THEN** the profile lists `First Example Bank` within 10 seconds of the page finishing

#### Scenario: The owner abandons linking
- **WHEN** the owner starts a connection and closes Plaid's page without finishing
- **THEN** the profile's connections are unchanged and the app says no institution was connected

#### Scenario: Plaid's page is not finished in time
- **WHEN** 30 minutes pass after a connection is started with nothing finished
- **THEN** the app stops waiting and says no institution was connected

### Requirement: 10.4 A refresh reads every connected institution
A refresh SHALL read accounts, balances, transactions, positions, investment activity and card and loan details from each connection of the open profile.

**Traces to:** 10
**Verified by:** Test: `tests/test_refresh.py::test_refresh_reads_every_connection`

#### Scenario: A bank and a broker
- **WHEN** a profile with a bank connection and a broker connection is refreshed
- **THEN** the profile holds the bank's accounts, balances and transactions and the broker's accounts, balances, positions and investment activity

#### Scenario: A card and a mortgage
- **WHEN** a connection with a credit card and a mortgage is refreshed
- **THEN** the profile holds the card's statement balance, minimum payment and next due date, and the mortgage's interest rate and next payment date

### Requirement: 10.5 Plaid is contacted only when the owner asks
The app SHALL send requests to Plaid only while carrying out a refresh, a connection, a renewal or a take-over that the owner asked for, or a refresh started by the owner signing in or unlocking (10.30).

**Rationale:** The owner decides when data moves: by asking, or by opening the profile. Starting the app, opening views and anything else sends nothing.
**Traces to:** 10, 2
**Verified by:** Test: `tests/test_refresh.py::test_plaid_is_contacted_only_on_request`

#### Scenario: Starting and signing in
- **WHEN** the app is started and a profile with 0 connections is signed in to
- **THEN** 0 requests have been sent to Plaid

#### Scenario: Signing in with connections
- **WHEN** a profile with 5 connections is signed in to
- **THEN** requests are sent to Plaid until the refresh that sign-in started ends, and none after

#### Scenario: The owner asks for a refresh
- **WHEN** the owner asks for a refresh
- **THEN** requests are sent to Plaid until the refresh ends, and none after

### Requirement: 10.6 One failing institution does not stop the rest
A refresh SHALL store what it read from every connection that answered and name each connection that did not.

**Traces to:** 10
**Verified by:** Test: `tests/test_refresh.py::test_one_failure_does_not_stop_the_rest`

#### Scenario: One of three fails
- **WHEN** 3 connections are refreshed and `Second Example Bank` answers with an error
- **THEN** the other 2 are updated, `Second Example Bank` keeps its earlier data, and the result names `Second Example Bank` with the reason

#### Scenario: Plaid cannot be reached
- **WHEN** a refresh is asked for while the PC has no connection to the internet
- **THEN** the profile is unchanged and the app says Plaid could not be reached

### Requirement: 10.7 Repeated refreshes hold each record once
The app SHALL hold each transaction and each item of investment activity once, however many times it is read.

**Rationale:** Figures that double when the same day is read twice cannot be trusted.
**Traces to:** 10, 4
**Verified by:** Test: `tests/test_refresh.py::test_repeated_refresh_holds_each_record_once`

#### Scenario: The same data twice
- **WHEN** a refresh is run 2 times with nothing new at the institution
- **THEN** the number of transactions and of investment activity items is the same after both

#### Scenario: A pending payment posts
- **WHEN** a card payment read as pending is later read in its posted form
- **THEN** the profile holds 1 transaction for it, the posted one

#### Scenario: The institution withdraws a transaction
- **WHEN** an institution reports that a transaction read earlier no longer exists
- **THEN** the transaction is removed from the profile

### Requirement: 10.8 Balances and positions keep one record per day
The app SHALL keep 1 balance record per account per day and 1 record per position per day.

**Rationale:** Institutions give only today's balance and positions; keeping each day's builds the history that net worth over time will need.
**Traces to:** 10
**Verified by:** Test: `tests/test_refresh.py::test_balances_and_positions_keep_one_record_per_day`

#### Scenario: Two refreshes on one day
- **WHEN** an account is refreshed 2 times on 2027-01-10
- **THEN** it holds 1 balance record for 2027-01-10, with the later figures

#### Scenario: Refreshes on two days
- **WHEN** an account is refreshed on 2027-01-10 and on 2027-01-11
- **THEN** it holds 2 balance records, one for each day

### Requirement: 10.9 A value that is not given stays empty
The app SHALL store a value that an institution does not give as "not given".

**Rationale:** The trial met an account without a balance, positions without a cost basis and a security without a ticker symbol; a zero in their place would be a false figure.
**Traces to:** 10, 4
**Verified by:** Test: `tests/test_refresh.py::test_values_not_given_stay_empty`

#### Scenario: An account without a balance
- **WHEN** an institution gives an account with no current balance
- **THEN** the account is stored with its balance not given, and the accounts view shows `not given` in place of a figure

#### Scenario: A position without a cost basis
- **WHEN** an institution gives a position with a value and no cost basis
- **THEN** the position's value is stored and its cost basis is not given

### Requirement: 10.10 The owner's choice of account kind is kept
The app SHALL keep the kind the owner has set for an account when a later refresh reports a different kind.

**Rationale:** In the trial one account's reported kind changed between two reads minutes apart.
**Traces to:** 10
**Verified by:** Test: `tests/test_refresh.py::test_owner_kind_is_kept`

#### Scenario: The institution's label changes
- **WHEN** the owner has set an account to `investment` and the next refresh reports it as another kind
- **THEN** the account is still `investment`, and the reported label is stored beside it

#### Scenario: The owner has set nothing
- **WHEN** an account whose kind the owner never set is reported with a new kind
- **THEN** the account takes the reported kind

### Requirement: 10.11 A connection that needs attention is reported
The app SHALL report each connection whose permission has ended, ends within 30 days, or was refused at the last refresh.

**Rationale:** Each institution's permission lasts about 12 months; the owner should learn of it before the figures go stale.
**Traces to:** 10
**Verified by:** Test: `tests/test_connections.py::test_connections_needing_attention_are_reported`

#### Scenario: Permission ends soon
- **WHEN** today is 2027-11-20 and a connection's permission ends on 2027-12-08
- **THEN** the connection is reported as ending in 18 days

#### Scenario: The institution asks for a new sign-in
- **WHEN** a refresh is told that a connection needs the owner to sign in again
- **THEN** the connection is reported as needing renewal and keeps its earlier data

### Requirement: 10.12 A connection is renewed without a new login
The app SHALL renew a connection through Plaid's page in the owner's browser using the connection's existing login.

**Rationale:** A renewal that made a new login would use up one of the 10.
**Traces to:** 10
**Verified by:** Test: `tests/test_connections.py::test_renewal_keeps_the_login`

#### Scenario: A renewal is completed
- **WHEN** the owner renews `First Example Bank` and completes Plaid's page
- **THEN** the connection has the same login as before, its new permission date is stored, and the profile's number of connections is unchanged

### Requirement: 10.13 The accounts view lists every account
The accounts view SHALL list every account of the open profile, grouped by kind, with its institution, its latest balance, a small line of its month-end balances over the last 12 months and its change over those 12 months.

**Rationale:** The line and the change show which way each account is going without opening it (round 9, option B, 2026-12-17). The balance's date moves to the chosen account's panel.
**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/AccountsScreen.test.tsx::lists every account by kind with its latest balance and date`

#### Scenario: Accounts of several kinds
- **WHEN** the open profile holds 1 checking account, 1 credit card and 2 investment accounts
- **THEN** the view shows 3 groups, and each account shows its institution, balance, 12-month line and change

#### Scenario: A growing savings account
- **WHEN** a savings account held 15,358.00 USD at the end of the month 12 months ago and holds 19,045.41 USD now
- **THEN** its row reads +24%

#### Scenario: An account with less than 12 months
- **WHEN** an account's history begins 3 months ago
- **THEN** its line covers those 3 months and its change is measured from the first of them

#### Scenario: No accounts yet
- **WHEN** the open profile holds 0 accounts
- **THEN** the view says there are no accounts yet and points to the connections view

### Requirement: 10.14 The transactions view lists an account's transactions
The transactions view SHALL list the transactions of the chosen account, or of all accounts together, newest first, each with its date, description, category, amount and a mark when it is pending; with all accounts together, each transaction also names its account.

**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/TransactionsScreen.test.tsx::lists transactions newest first with date, description, category and amount`

#### Scenario: An account with pending and posted transactions
- **WHEN** the view shows an account with 2 pending and 40 posted transactions
- **THEN** all 42 are listed newest first and the 2 pending ones carry the word `pending`

#### Scenario: The oldest transaction held
- **WHEN** the view shows an account whose earliest transaction is dated 2026-10-14
- **THEN** the view says the history begins on 2026-10-14

#### Scenario: All accounts together
- **WHEN** the owner chooses `All accounts` and the profile holds transactions in a checking account and a credit card
- **THEN** the transactions of both are listed together newest first, each with its account's name

### Requirement: 10.15 The holdings view lists every position
The holdings view SHALL list the latest positions of every investment account rolled up by security, with the symbol, the name, the accounts holding it, the value, the gain, the gain as a percentage and the share of the total, and give the shares and the price once the row is opened.

**Rationale:** The 2-year line and the share bar need the room that the shares and price columns took (round 9, option B, 2026-12-17).
**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/HoldingsScreen.test.tsx::lists each holding rolled up across accounts`

#### Scenario: Positions in two accounts
- **WHEN** the open profile holds 3 positions in one investment account and 2 in another, one of the 2 in the same security as one of the 3
- **THEN** the view shows 4 rows, the shared security's row naming both accounts with their values added together and, once opened, their shares added together, and a total row

#### Scenario: A security without a symbol
- **WHEN** a position's security has no ticker symbol
- **THEN** the row shows the security's name and `not given` for the symbol

### Requirement: 10.16 The connections view shows each connection's state
The connections view SHALL show, for each connection, the institution, when it was last refreshed, and what needs attention.

**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/ConnectionsScreen.test.tsx::shows each connection with its last refresh and what needs attention`

#### Scenario: A healthy and a failing connection
- **WHEN** the view shows one connection refreshed today and one refused at the last refresh
- **THEN** the first shows today's date and time, and the second shows its earlier refresh and the reason it was refused

#### Scenario: A refresh is running
- **WHEN** the owner chooses `Refresh`
- **THEN** the `Refresh` control is unavailable until the refresh ends, and the connections view then shows what was updated and what was not

### Requirement: 10.17 Every refresh reads 2 years of investment activity
Each refresh SHALL ask Plaid for the investment activity of the 730 days before the refresh day, so an item Plaid adds late to any of those days is read.

**Rationale:** Plaid collects a new connection's older activity over hours or days, and a refresh that asks only for recent days never reads what arrived late, leaving past holdings and returns short.
**Traces to:** 10, 12
**Verified by:** Test: `tests/test_refresh.py::test_every_refresh_reads_two_years_of_activity`

#### Scenario: Older activity arrives after the first refresh
- **WHEN** the first refresh on 2027-01-10 reads 1 buy dated 2026-12-20, and Plaid then adds a buy dated 2025-06-01
- **THEN** the refresh on 2027-01-11 asks for 2025-01-11 to 2027-01-11, and the profile holds both buys

#### Scenario: An item falls out of the 2 years
- **WHEN** an item dated 2025-01-10 is read on 2027-01-10, and the refresh on 2027-01-11 no longer asks for that day
- **THEN** the profile still holds the item

### Requirement: 10.27 The net of all accounts takes away what is owed
The accounts view SHALL show the net of all accounts as the balances of the accounts that hold money less the balances owed on credit cards and loans.

**Rationale:** A card's or a loan's balance is what is owed; adding it overstated the net (#72, 2026-12-17).
**Traces to:** 10, 10.13
**Verified by:** Test: `ui/src/screens/AccountsScreen.test.tsx::takes what is owed away in the net`

#### Scenario: A checking account and a credit card
- **WHEN** the open profile holds 1 checking account of 100.00 USD and 1 credit card owing 30.00 USD
- **THEN** the net of all accounts reads 70.00 USD

#### Scenario: More owed than held
- **WHEN** the accounts hold 206,843.02 USD and the cards and loans owe 271,372.67 USD
- **THEN** the net of all accounts reads -64,529.65 USD

### Requirement: 10.28 The chosen account shows its last 12 months
Beside the list, the accounts view SHALL show the chosen account's balance and date, its 12-month change, a chart of its month-end balances, each month's money in, money out and month-end balance for 12 months, and its 6 latest transactions with a link to the Register.

**Rationale:** Round 9, option B (2026-12-17); the chart fills a large window (owner, 2026-12-18).
**Traces to:** 10, 10.13
**Verified by:** Test: `ui/src/screens/AccountsScreen.test.tsx::shows the chosen account's last 12 months`

#### Scenario: The current month
- **WHEN** today is 13 December 2026 and the checking account received 2,850.00 USD and paid out 2,144.48 USD so far this month, holding 51,254.53 USD
- **THEN** the table's first row reads "Dec 2026 so far", +2,850.00, -2,144.48 and 51,254.53

#### Scenario: A credit card
- **WHEN** the chosen account is a credit card that was paid 1,076.16 USD and charged 1,166.02 USD in November
- **THEN** November reads 1,076.16 in and -1,166.02 out, and its balance at the month's end is what was owed then

#### Scenario: An investment account
- **WHEN** the chosen account is an investment account
- **THEN** its holdings are listed in place of its latest transactions, with a way to open it in Investments

#### Scenario: Open in Register
- **WHEN** the owner chooses "Open in Register" for the checking account
- **THEN** the Register opens with the checking account chosen

### Requirement: 10.29 The last refresh's result is kept
The app SHALL keep the latest refresh result in the profile (its time, overall line, prices and home-values lines, and each connection's line) and show it under Last refresh after reopening or unlocking, leaving the earlier result in place when a refresh is stopped by locking.

**Rationale:** A refusal must stay readable after the app closes (#35).
**Traces to:** 10, 9
**Verified by:** Test: `tests/test_refresh.py::test_last_result_is_kept`

#### Scenario: Read after reopening
- **WHEN** a refresh ends with "1 of 2 connections were read." and RentCast refusing the key, and the profile is locked and signed in to again
- **THEN** Last refresh shows the same 2 lines, the time the refresh ran, and the line for each connection

#### Scenario: Only the latest
- **WHEN** 2 refreshes have finished
- **THEN** the profile holds the second one's result only

#### Scenario: Stopped by locking
- **WHEN** a refresh is under way and the app locks
- **THEN** the result kept is the one from the refresh before

### Requirement: 10.30 A refresh starts at sign-in and unlock
When a profile with 1 or more connections is opened (sign-in, unlock or password reset), the app SHALL start a refresh of it, after any refresh still ending; a profile with no connections starts none.

**Rationale:** The owner chose fresh data on every visit without pressing Refresh (2026-12-18).
**Traces to:** 10, 2
**Verified by:** Test: `tests/test_refresh.py::test_refresh_starts_at_sign_in`

#### Scenario: Unlocking
- **WHEN** a profile with 3 connections is unlocked
- **THEN** a refresh of that profile is under way, and the header says so

#### Scenario: The demo profile
- **WHEN** the demo profile, which holds 0 connections, is signed in to
- **THEN** no refresh starts and 0 requests are sent to Plaid, Tiingo, RentCast or Zillow
