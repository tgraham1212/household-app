# Read-Only: Why the App Cannot Move Money

The app reads financial data. It has no way to spend, trade or transfer. That is guaranteed
by how the app is built, in three layers, so it does not depend on anyone remembering the
rule when a new data source is added.

- **Code:** `engine/household/sources/base.py` (what a data source can do),
  `engine/household/net.py` (the only module that contacts outside services),
  `engine/household/allowed_hosts.py` (which outside hosts are allowed, and which exact
  addresses may be sent a POST),
  `tools/checks/read_only.py` (the checks)
- **Runs:** on every test run and on every push, as part of `uv run pytest`
- **Tests:** `tests/test_read_only.py`, `tests/test_privacy.py`

## The three layers

| Layer | Rule | How it is enforced | Requirement |
|---|---|---|---|
| 1. Shape | A data source has fetch operations only: accounts, balances, transactions, holdings, investment activity, card and loan details. A price source (Tiingo) has one: daily prices. | The two shared definitions, `DataSource` and `PriceSource`, have no operation that could change an account. A check fails if either definition, or any source built on one, gains a public operation whose name does not start with `fetch_`. | 1.1 |
| 2. Requests | Outside services are sent HTTP GET requests, or an HTTP POST to one of nine written addresses, and only on hosts on the allow list. | One module, `engine/household/net.py`, is allowed to contact outside services. It offers `get`, `get_lines` (the same GET, read a line at a time, for a long file), and `post_listed`, which refuses any address that is not on the written list before anything leaves the PC. A check reads the engine's code and fails if any other module imports a networking library, if PUT, PATCH or DELETE is named, or if a POST or a request body appears anywhere but inside `post_listed`. | 1.2, 2.6 |
| 3. Credentials | A credential is accepted only if it grants read access alone. The app never asks for a bank password. | Before a Plaid login is stored, and again at every refresh, the app reads the login's list of products. A login carrying anything beyond transactions, investments and liabilities is refused. | 1.3 |

Layer 3 matters because it holds even if the code were wrong: a read-only token cannot move
money no matter what request is sent with it.

## Why POST is allowed at all

Plaid, the service that reads the accounts, uses POST for every call, including pure reads.
So the kind of request no longer tells a read from a change. The exact address does, and
the app keeps a written list of the only addresses it may POST to, all on
`production.plaid.com`:

| Address | Why |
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

The first three set up or renew a connection at Plaid. None of the nine reaches an account.

Tiingo, which gives market prices, is read with GET requests only, so it adds nothing to
this list.

Everything else Plaid offers is left off. A second, "never" list in
`tools/checks/read_only.py` makes the check fail if one of these is ever added:
`/item/remove` (removing a login, which on the free plan would use up one of the 10 for
good), and anything under `/transfer`, `/payment_initiation`, `/processor` or
`/investments/auth` (moving money or holdings). The check also fails if a listed address
is on a host that is not on the allow list, or has no stated reason.

## What "read-only" does not mean

The app does change its **own** records on your PC: it creates profiles, stores what a
refresh read, and later it will save categories and settings. Those requests are listed in `docs/local-api.md`, and a check
confirms that every request that changes something touches local records only
(requirement 5.3).

## Adding a data source later

1. Create a module in `engine/household/sources/` with a class built on `DataSource` (for
   accounts) or `PriceSource` (for market prices).
2. Give it only `fetch_` operations. Helper functions that are not part of what the source
   offers start with an underscore.
3. If it contacts an outside service, it does so by calling `net.get` (`net.get_lines` for a
   long file, or `net.post_listed` for a service that reads by POST), and its host, and each POST address, is added to
   `engine/household/allowed_hosts.py` with the reason.
4. Run `uv run pytest`. The checks in `tests/test_read_only.py` find the new class by
   themselves and fail if any rule above is broken.

## Limits you should know about

The request check reads code; it does not watch the network. Unusual code could in principle
hide a request from it. That is why the check is strict about which module may import a
networking library at all, and why layer 3 exists.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above.
