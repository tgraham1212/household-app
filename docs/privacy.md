# Privacy: Keeping Personal Data Off GitHub

The app's code is stored in a public repository on GitHub, where anyone can read it. Your
financial data and credentials never are. This is not left to care and memory: several
independent safeguards each block a leak on their own, so one mistake is not enough.

- **Code:** `engine/household/config.py` (where data lives), `engine/household/backup.py`
  (where copies may be kept), `engine/household/secrets.py`
  (secrets), `engine/household/allowed_hosts.py` (outside connections),
  `engine/household/api/session.py` (answers marked "do not store"), `.gitignore`,
  `.pre-commit-config.yaml`, `tools/hooks/no_push_to_main.py`, `tools/checks/repository.py`
  (commit addresses and CI machines), `tools/real_data_scan.py` (the scan for your
  details), `tools/set_tiingo_key.py`
  (adding the Tiingo key), `tools/set_rentcast_key.py` (adding the RentCast key)
- **Runs:** before every commit and push on your PC, and on GitHub for every push and pull
  request (`.github/workflows/ci.yml`)
- **Tests:** `tests/test_privacy.py`, `tests/test_secrets.py`, `tests/test_real_data_scan.py`

## The safeguards, from strongest to weakest

| # | Safeguard | What it stops | Requirement |
|---|---|---|---|
| 1 | Data lives in `%APPDATA%\HouseholdApp\`, outside the project folder | Version control can only publish files inside the project folder, so it never sees a profile. The app refuses to start if the data folder is set to somewhere inside the project. | 2.1 |
| 2 | `.gitignore` lists profile, database, statement and export file types | A profile file (`*.household`), a bank statement or a database copied into the project folder by hand is ignored. | 2.2 |
| 3 | A secret scan (gitleaks) runs before every commit | A pasted token or key is caught before it is recorded, on your PC. One line is let through by a mark on the line itself: the recovery key of the invented profile in `tests/fixtures/profile-format-1.txt`, which the tests open as a file from another PC. It opens invented data only. The rest of that file is still scanned. | 2.3 |
| 4 | The same scan runs on GitHub over the full history on every push | Catches a secret if the scan on the PC was skipped. | 2.7 |
| 5 | Nothing that identifies you is in the repository, and every commit carries GitHub's no-reply address | Before the repository became public, a scan of every version of every file, every commit message and every issue and pull request found none of your institution names, account names, account-number endings, addresses, ZIP codes or amounts (see "Writing about your real accounts" below). A test fails if any commit carries an email address other than a GitHub no-reply one. | 2.14, 2.15 |
| 6 | Secrets are kept in Windows Credential Manager, never in a file | There is no secrets file to commit, copy or back up by accident. | 2.5 |
| 7 | Outside connections are limited to an allow list, which holds four hosts, `production.plaid.com`, `api.tiingo.com`, `api.rentcast.io` and `files.zillowstatic.com` | Data cannot be sent somewhere unexpected. Each future host is added by name with a reason. | 2.6 |
| 13 | Each connection's access token is kept in Windows Credential Manager alone, and a test searches the decrypted profile and every file in the data folder for one | A copy of a profile (a safety copy, a backup, a file moved to another PC) carries no credential that could read your accounts. See `docs/connected-accounts.md`. | 2.13 |
| 8 | Every answer that can hold data is marked "do not store" | A browser, and the window's browser part, keeps a cache of what it loads in its own folder on disk. Figures are never copied into it. See `docs/local-api.md`. | 2.8 |
| 9 | The window program holds no networking library, and its own code connects to this PC only | The program that starts the engine and shows the screen has no means to send anything to another computer. See `docs/desktop-window.md`. | 2.9 |
| 10 | The window's browser part is started with its own connections to Microsoft switched off, and a test watches real starts for any connection | Left to itself, Microsoft's WebView2 contacts Microsoft at every start (a configuration service, a sign-in library, an updater). In the window it makes no connection to another computer. See "Connections to other computers" in `docs/desktop-window.md`. | 2.10 |
| 11 | The backup folder is refused if it is inside the project folder | Backup copies are profile files. The rule that keeps profiles out of version control's reach applies to them too. See `docs/backups.md`. | 2.11 |
| 12 | The window's browser part is told to remember nothing typed into a form, and a test types into the real window and searches its files | Left to itself, the browser part kept typed recovery keys in plain text, and a fingerprint of each password, in a file of its own outside the encrypted profile. In the window it keeps neither. See "What is typed is not kept" in `docs/desktop-window.md`. | 2.12 |
| 14 | GitHub's push protection is on | GitHub refuses a push that holds a token or key before it is stored, even if the scans on your PC were skipped. | 2.16 |
| 15 | CI runs on GitHub's machines only, and a test checks every job | Anyone can open a pull request on a public repository, and that starts CI. CI never runs on your PC, so a stranger's code never runs beside your data. | 2.17 |
| 16 | A pull request from anyone else runs CI only after you approve it | A stranger cannot use the repository's CI unseen. | 2.18 |

## Where your data is

| What | Where |
|---|---|
| Profiles (one encrypted file each, `<name>.household`) | `%APPDATA%\HouseholdApp\profiles\` |
| Safety copies of profiles (encrypted, the 10 newest of each) | `%APPDATA%\HouseholdApp\safety-copies\` |
| Backup copies of profiles (encrypted, one a day for the 30 newest days of each) | The backup folder you set, for example `D:\Household backups\`. See `docs/backups.md`. |
| Which profile was used last, where the backup folder is, and how many requests were sent to RentCast this month | `%APPDATA%\HouseholdApp\settings.json` |
| How many wrong passwords were typed in a row for each profile, and when | `%APPDATA%\HouseholdApp\attempts.json` |
| The app's keys at Plaid (`plaid-client-id`, `plaid-secret`), a random label Plaid requires (`plaid-user-id`), the list of logins held on this PC (`plaid-items`) and one access token per login (`plaid-access:<login id>`) | Windows Credential Manager, under the name `HouseholdApp`. See `docs/connected-accounts.md`. |
| The app's key at Tiingo (`tiingo-key`), which you add with `uv run python -m tools.set_tiingo_key` | Windows Credential Manager, under the name `HouseholdApp`. The tool asks for the key without showing it and writes it nowhere else. See `docs/investments.md`. |
| The app's key at RentCast (`rentcast-key`), which you add with `uv run python -m tools.set_rentcast_key` | Windows Credential Manager, under the name `HouseholdApp`. The tool asks for the key without showing it and writes it nowhere else. See `docs/assets.md`. |
| For each profile made or opened with its password on this PC, the secret behind its Windows lock | Windows Credential Manager, under the name `HouseholdApp`, as `profile-lock:<the profile's random id>`. See `docs/profile-protection.md`. |
| The window's size and position | `%APPDATA%\HouseholdApp\.window-state.json` (numbers only) |
| The window's browser part: copies of the screen's own files and its settings, no figures | `%LOCALAPPDATA%\HouseholdApp\EBWebView\` |

To see the folder, paste `%APPDATA%\HouseholdApp` into the File Explorer address bar.

Only the synthetic demo profile is ever built from files in this project, and its contents
are invented.

**A bank's file you import is not kept.** When you import an OFX file in Settings ›
History, its bytes are read in memory and only the transactions it adds are written, into
the profile, after a safety copy. No copy of the file is made, and only the last 4 digits of
an account number are used, to match it to your account. The file stays wherever you
downloaded it; delete it there when you no longer need it. Two tests check this on every
run: `tests/test_statement_import.py::test_file_not_kept` looks through every table of the
profile, and every file the test wrote, for the file's text and the full account numbers, and
`::test_import_stays_local` checks that an import writes nothing but the profile and one
safety copy. See `docs/statement-import.md`.

## What leaves your PC

Four outside parties are contacted: Plaid, when you choose Take over, Connect, Renew or
Refresh, and Tiingo, RentCast and Zillow, during a refresh. A refresh also starts by itself
when you sign in or unlock a profile with at least one connection. Starting the app, signing
in to a profile with no connections, opening a view or importing a bank's file sends nothing: `test_import_stays_local` fails if
an import tries to contact anything.

| Sent to Plaid | Why |
|---|---|
| The app's keys and a login's access token, with each request | So Plaid knows which login is being read |
| A random label for "the user", and the name "Personal finance app" | Plaid requires both when a linking page is asked for. Neither says who you are |
| The dates between which investment activity is wanted, and a bookmark for transactions | To ask for what is new |

Nothing from your profile is sent: no balance, no transaction, no name. Your bank password
is typed on the institution's own site in your browser, and the app never sees it.

**Plaid holds a copy of what it reads.** To give the app your balances and transactions,
Plaid collects them from each institution and keeps them on its own servers. That is how
every service of this kind works, and it was accepted when Plaid was chosen. Plaid's
privacy policy says what it does with that data. The connection between the app and Plaid
is encrypted (https). See `docs/connected-accounts.md`.

| Sent to Tiingo | Why |
|---|---|
| The app's key, in a header | So Tiingo knows the request comes from your free account |
| A symbol, such as `AAPL`, and a start and end date | To ask for that symbol's daily prices |

Each symbol is asked for in its own GET request. No account, amount or number of shares is
sent, but Tiingo does learn which symbols you hold, and that the same key asks for them.
This was accepted when market prices were chosen. See `docs/investments.md`.

| Sent to RentCast | Why |
|---|---|
| The app's key, in a header | So RentCast knows the request comes from your free account |
| A property's address, and its bedrooms, bathrooms and square feet when you gave them | To ask for that home's estimated value |
| `suppressLogging=true` | Asks RentCast not to keep the request in its own log |

Only properties you add in Settings › Real estate with RentCast as their value source are
asked for, each at most once a month, and the app stops at 10 requests a month on this PC.
The address is the one personal detail sent; this was accepted when RentCast was chosen. No
name, balance or loan is sent. Keep the key on one PC, since each PC counts its own
requests. See `docs/assets.md`.

Nothing is sent to Zillow. The app downloads Zillow's public file of typical home values for
every ZIP code in the country, with no key and no question attached, and keeps only the rows
for your properties' ZIP codes and areas. Zillow cannot tell which rows were kept.

## Limits you should know about

- **What is public stays public.** Anyone can copy a public repository (forks, archives,
  search engines), and making it private again does not call those copies back. A mistake
  must be caught before it is pushed: safeguards 3 and 14 for secrets, and the habit in
  "Writing about your real accounts" for personal details.
- **The checks on your PC can be bypassed** by adding `--no-verify` to a git command. Do not
  use that flag. Safeguard 4 exists in case it is ever used anyway.
- **The window's browser part is Microsoft's, not the app's.** Its connections are
  switched off with settings Microsoft does not promise to keep, and WebView2 updates
  itself. Safeguard 10's test would fail if a connection came back; it is run with the
  other tests and on GitHub. What was found, what stops it and what is still unknown
  are in `docs/desktop-window.md`.
- **Safeguard 12 covers the window, not a browser tab.** Started the developer's way
  (`uv run household`), the screen opens in your everyday browser, which keeps its own
  memory of what is typed and is outside the app's control. Open your own profiles in
  the window; the demo profile is fine anywhere.
- **The access tokens are as safe as your Windows account.** Anyone signed in to Windows as
  you can read Credential Manager, and with a token and the app's keys could read the same
  accounts the app reads. They could not move money: the tokens are read-only
  (`docs/read-only.md`).
- **A profile is as safe as its password.** Each profile, and every copy of it, is
  encrypted (`docs/profile-protection.md`). Someone who gets hold of a file can try
  passwords against it for as long as they like, so the password should be long and
  not used anywhere else.
- **A backup folder on D: is in the same case as C:.** It covers a failed drive, a
  deleted profile and a damaged file. It does not cover theft of the PC, or a fire. See
  `docs/backups.md`.
- **Windows drive encryption is recommended, not required.** Windows keeps scratch
  files of its own on C: (the page file, the hibernation file), and what the app holds
  in memory while a profile is open can end up in them. Encrypting the C: drive covers
  those. It is yours to switch on; the app works the same either way.

## What runs before a commit and a push

`.pre-commit-config.yaml` lists the checks git runs on your PC:

| When | Check | What it does |
|---|---|---|
| Before every commit | Secret scan (gitleaks) | Safeguard 3 above. |
| Before a commit that holds Python files | Code style (ruff) | Keeps the engine's code in one style. Not a privacy check. |
| Before a commit that holds Rust files | Window program format (`cargo fmt`) | Keeps the window program's code in one style. Not a privacy check. See `docs/desktop-window.md`. |
| Before every push | Refuse a push straight to main | Next section. |

## What runs on GitHub

`.github/workflows/ci.yml` runs three jobs for every push and pull request. A pull request
is merged only when all three are green, and GitHub enforces this (next section). A pull
request from anyone else waits for your approval before the jobs run (safeguard 16).

| Job | What it does |
|---|---|
| Secret scan | Safeguard 4 above: gitleaks over the full history. |
| Checks | Code style, the screen's tests and builds, and the engine's tests and project-standard checks, the privacy tests among them. |
| Window | Builds the window program and runs its rules and the real-window tests, among them the watch for connections to other computers (safeguards 9 and 10). See `docs/desktop-window.md`. |

The jobs run on GitHub's machines (safeguard 15) with the project's code and invented data
only. No profile, secret or figure of yours is there to be used.

## Pushing straight to main is refused

Changes reach the `main` branch through a pull request whose checks have passed
(requirement 6.6). A hook on your PC, `tools/hooks/no_push_to_main.py`, refuses a push to
`main` before it leaves the PC. The one exception is the very first push, which creates
`main` on GitHub. GitHub's branch protection refuses such a push too, and will not merge a
pull request until its three jobs are green.

## Writing about your real accounts

Documents, plans, issues, pull requests and commit messages are all public. When they
record what one of your real institutions or accounts did, they use a neutral label
instead of its name: Bank A, Bank B, Brokerage A, and so on ("Bank C gives about 2 months
of history"). They never hold an account's name, the last digits of its number, an
address, a ZIP code or an amount from your profile.

The repository's earlier history was rewritten this way before it became public. The
labels stand for the same institution wherever they appear.

To check the repository, run the scan with the app closed:

```
uv run python -m tools.real_data_scan
```

It asks for your profile's password, reads every version of every file, every commit
message, and every issue and pull request with its edit history, and prints counts and
places only, never a value. Run it after a change that recorded findings from your real
accounts.

## If a secret is ever committed

Treat the secret as exposed from that moment: the repository is public, and copies of it
can be made within minutes.

1. **Revoke it first.** Sign in to the service that issued it and cancel or regenerate it.
   This is what makes the leaked copy harmless; everything else is tidying up.
2. Put the new secret in Windows Credential Manager through the app, not in a file.
3. Ask for the commit to be removed from the repository's history. Removing a file in a
   later commit is not enough, because the old commit still holds it.
4. Record what happened in `docs/inspection-checklist.md`.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The table of safeguards must match the requirements numbered 2.x in the
`data-privacy` spec.
