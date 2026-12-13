# Privacy: Keeping Personal Data Off GitHub

The app's code is stored on GitHub. Your financial data and credentials never are. This is
not left to care and memory: several independent safeguards each block a leak on their own,
so one mistake is not enough.

- **Code:** `engine/household/config.py` (where data lives), `engine/household/secrets.py`
  (secrets), `engine/household/allowed_hosts.py` (outside connections),
  `engine/household/api/session.py` (answers marked "do not store"), `.gitignore`,
  `.pre-commit-config.yaml`, `tools/hooks/no_push_to_main.py`
- **Runs:** before every commit and push on your PC, and on GitHub for every push and pull
  request (`.github/workflows/ci.yml`)
- **Tests:** `tests/test_privacy.py`, `tests/test_secrets.py`

## The safeguards, from strongest to weakest

| # | Safeguard | What it stops | Requirement |
|---|---|---|---|
| 1 | Data lives in `%APPDATA%\HouseholdApp\`, outside the project folder | Version control can only publish files inside the project folder, so it never sees a profile. The app refuses to start if the data folder is set to somewhere inside the project. | 2.1 |
| 2 | `.gitignore` lists profile, database, statement and export file types | A profile file (`*.household`), a bank statement or a database copied into the project folder by hand is ignored. | 2.2 |
| 3 | A secret scan (gitleaks) runs before every commit | A pasted token or key is caught before it is recorded, on your PC. One line is let through by a mark on the line itself: the recovery key of the invented profile in `tests/fixtures/profile-format-1.txt`, which the tests open as a file from another PC. It opens invented data only. The rest of that file is still scanned. | 2.3 |
| 4 | The same scan runs on GitHub over the full history on every push | Catches a secret if the scan on the PC was skipped. | 2.7 |
| 5 | The repository is private | If everything above failed, the mistake is still not public. | 2.4 |
| 6 | Secrets are kept in Windows Credential Manager, never in a file | There is no secrets file to commit, copy or back up by accident. | 2.5 |
| 7 | Outside connections are limited to an allow list, which is empty today | Data cannot be sent somewhere unexpected. Each future host is added by name with a reason. | 2.6 |
| 8 | Every answer that can hold data is marked "do not store" | A browser, and the window's browser part, keeps a cache of what it loads in its own folder on disk. Figures are never copied into it. See `docs/local-api.md`. | 2.8 |
| 9 | The window program holds no networking library, and its own code connects to this PC only | The program that starts the engine and shows the screen has no means to send anything to another computer. See `docs/desktop-window.md`. | 2.9 |
| 10 | The window's browser part is started with its own connections to Microsoft switched off, and a test watches real starts for any connection | Left to itself, Microsoft's WebView2 contacts Microsoft at every start (a configuration service, a sign-in library, an updater). In the window it makes no connection to another computer. See "Connections to other computers" in `docs/desktop-window.md`. | 2.10 |

## Where your data is

| What | Where |
|---|---|
| Profiles (one database file each) | `%APPDATA%\HouseholdApp\profiles\` |
| Which profile is open | `%APPDATA%\HouseholdApp\settings.json` |
| Secrets, such as an aggregator token | Windows Credential Manager, under the name `HouseholdApp` |
| The window's size and position | `%APPDATA%\HouseholdApp\.window-state.json` (numbers only) |
| The window's browser part: copies of the screen's own files and its settings, no figures | `%LOCALAPPDATA%\HouseholdApp\EBWebView\` |

To see the folder, paste `%APPDATA%\HouseholdApp` into the File Explorer address bar.

Only the synthetic demo profile is ever built from files in this project, and its contents
are invented.

## Limits you should know about

- **GitHub's own secret scanning, push protection and branch protection** are offered on
  free personal accounts for public repositories only. This repository must be private, so
  safeguards 3 and 4 and the push hook below stand in for them.
- **The checks on your PC can be bypassed** by adding `--no-verify` to a git command. Do not
  use that flag. Safeguard 4 exists in case it is ever used anyway.
- **The window's browser part is Microsoft's, not the app's.** Its connections are
  switched off with settings Microsoft does not promise to keep, and WebView2 updates
  itself. Safeguard 10's test would fail if a connection came back; it is run with the
  other tests and on GitHub. What was found, what stops it and what is still unknown
  are in `docs/desktop-window.md`.
- **Profile files are not yet encrypted.** That, and backups, arrive in the
  `profile-protection` change, which must be finished before any real data is imported.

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
is merged only when all three are green.

| Job | What it does |
|---|---|
| Secret scan | Safeguard 4 above: gitleaks over the full history. |
| Checks | Code style, the screen's tests and builds, and the engine's tests and project-standard checks, the privacy tests among them. |
| Window | Builds the window program and runs its rules and the real-window tests, among them the watch for connections to other computers (safeguards 9 and 10). See `docs/desktop-window.md`. |

The jobs run on GitHub's machines with the project's code and invented data only. No
profile, secret or figure of yours is there to be used.

## Pushing straight to main is refused

Changes reach the `main` branch through a pull request whose checks have passed
(requirement 6.6). A hook on your PC, `tools/hooks/no_push_to_main.py`, refuses a push to
`main` before it leaves the PC. The one exception is the very first push, which creates
`main` on GitHub.

## If a secret is ever committed

Treat the secret as exposed from that moment, even though the repository is private.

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
