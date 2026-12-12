# Read-Only: Why the App Cannot Move Money

The app reads financial data. It has no way to spend, trade or transfer. That is guaranteed
by how the app is built, in three layers, so it does not depend on anyone remembering the
rule when a new data source is added.

- **Code:** `engine/household/sources/base.py` (what a data source can do),
  `engine/household/net.py` (the only module that contacts outside services),
  `engine/household/allowed_hosts.py` (which outside hosts are allowed),
  `tools/checks/read_only.py` (the checks)
- **Runs:** on every test run and on every push, as part of `uv run pytest`
- **Tests:** `tests/test_read_only.py`, `tests/test_privacy.py`

## The three layers

| Layer | Rule | How it is enforced | Requirement |
|---|---|---|---|
| 1. Shape | A data source has fetch operations only: accounts, balances, transactions, holdings, prices. | The shared definition has no operation that could change an account. A check fails if the definition, or any data source built on it, gains a public operation whose name does not start with `fetch_`. | 1.1 |
| 2. Requests | Outside services are sent read requests (HTTP GET) only, and only hosts on the allow list. | One module, `engine/household/net.py`, is allowed to contact outside services, and it offers a single `get`. A check reads the engine's code and fails if any other module imports a networking library, or if that module names a changing request (POST, PUT, PATCH, DELETE) or attaches a request body. | 1.2, 2.6 |
| 3. Credentials | A credential is accepted only if it grants read access alone. The app never asks for a bank password. | Arrives with the aggregator connection; no financial credential exists yet. | 1.3 |

Layer 3 matters because it holds even if the code were wrong: a read-only token cannot move
money no matter what request is sent with it.

## What "read-only" does not mean

The app does change its **own** records on your PC: it creates profiles, and later it will
save categories and settings. Those requests are listed in `docs/local-api.md`, and a check
confirms that every request that changes something touches local records only
(requirement 5.3).

## Adding a data source later

1. Create a module in `engine/household/sources/` with a class built on `DataSource`.
2. Give it only `fetch_` operations. Helper functions that are not part of what the source
   offers start with an underscore.
3. If it contacts an outside service, it does so by calling `net.get`, and its host is added
   to `engine/household/allowed_hosts.py` with the reason.
4. Run `uv run pytest`. The checks in `tests/test_read_only.py` find the new class by
   themselves and fail if any rule above is broken.

## Limits you should know about

The request check reads code; it does not watch the network. Unusual code could in principle
hide a request from it. That is why the check is strict about which module may import a
networking library at all, and why layer 3 exists.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. When the aggregator connection is added, describe how layer 3 is enforced and remove
the "arrives with" note.
