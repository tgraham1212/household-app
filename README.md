# Household

A home and personal finance app that runs entirely on your own Windows PC. It tracks
spending, investments and assets, and shows them in many ways.

## Two rules that never bend

1. **Read-only.** The app reads financial data. It has no way to spend, trade or transfer.
   See [docs/read-only.md](docs/read-only.md).
2. **Private.** Your financial data and credentials stay on your PC and never go to GitHub.
   One outside service, Plaid, reads your accounts for the app when you ask, and holds a
   copy of what it reads. See [docs/privacy.md](docs/privacy.md).

## What you need installed

| Tool | What it is for | Install |
|---|---|---|
| git | Version control | `winget install Git.Git` |
| uv | Runs the Python engine and installs its packages | `winget install astral-sh.uv` |
| Node.js 22 or newer | Builds the screen | `winget install OpenJS.NodeJS.LTS` |
| pre-commit | Runs checks before each commit | `uv tool install pre-commit` |
| gitleaks | Scans for secrets before each commit | `winget install Gitleaks.Gitleaks` |
| GitHub CLI | Talks to GitHub | `winget install GitHub.cli` |
| Rust | Builds the window the app opens in | `winget install Rustlang.Rustup` |
| Visual Studio Build Tools 2022, with "Desktop development with C++" | Rust needs its linker on Windows | `winget install Microsoft.VisualStudio.2022.BuildTools` |

After installing the Build Tools, open "Visual Studio Installer" from the Start menu, choose
Modify, and tick "Desktop development with C++". The window is shown by Microsoft's
WebView2, which is part of Windows 11. The first build installs the exact Rust version named
in `rust-toolchain.toml`.

## First-time setup

Run these once, from the project folder:

```powershell
uv sync                                  # install the engine's packages
npm --prefix ui ci                       # install the screen's packages
npm --prefix ui run build                # build the screen
npm --prefix window ci                   # install the window's build tool
npm --prefix window run build            # build the window program (about 2 minutes the first time)
npm --prefix window run shortcut         # add Household to the Start menu
pre-commit install                       # switch on the commit and push checks
```

Add `-- -Desktop` to the shortcut command for a desktop icon as well, and run it with
`-- -Remove` to take both away again. See [docs/desktop-window.md](docs/desktop-window.md).

## Everyday use

Choose **Household** in the Start menu. The app opens in its own window on the sign-in
screen: choose a profile and type its password. Closing the window stops the app. After a
change to the screen or the window program, build them again (`npm --prefix ui run build`,
`npm --prefix window run build`).

- **The demo profile** holds invented figures and is there from the first start. Its
  password is `household-demo`. It is published here on purpose: the demo holds nothing
  real.
- **Your own profile** is created from the sign-in screen (New profile) with a password of
  at least 12 characters. The app then shows a **recovery key** once. Keep it somewhere
  safe outside this PC: it sets a new password if the password is forgotten, and nothing
  else can on another PC.
- **Lock**, at the top right, closes the profile until the password is typed again.
- **Your accounts** are read from your banks and brokers through Plaid, when you choose
  Refresh and at no other time. Which institutions are connected, how to connect another
  and how to renew one are in [docs/connected-accounts.md](docs/connected-accounts.md).

Each profile is one encrypted file. How it is protected, what the sign-in defends against
and what it does not, is in [docs/profile-protection.md](docs/profile-protection.md).
Copies, restoring and moving to another PC are in [docs/backups.md](docs/backups.md).

## Everyday commands

```powershell
uv run household                         # the developer's way in: start the app in a browser tab
uv run household --demo                  # the same, with the demo profile already open
uv run household demo                    # rebuild the synthetic demo profile
uv run household profile list            # list profiles
uv run household profile create home     # create an empty profile named "home"; asks for a password
uv run household profile new-recovery-key home   # replace the recovery key of "home"; asks for the password
uv run household backup now home         # make a backup copy of "home" now
uv run household backup list home        # list the safety and backup copies of "home"
uv run household connections list home       # the institutions connected to "home"; asks for the password
uv run household connections take-over home  # attach the logins already held on this PC
uv run household connections refresh home    # read every connected institution now
```

The backup folder is set once, and a copy is put back with `restore`; both are described,
with examples, in [docs/backups.md](docs/backups.md). Open your own profiles in the app's
window, not in a browser tab: a browser keeps its own memory of what is typed.

To stop an app started with `uv run household`, press Ctrl+C in the terminal where it is
running.

## The style guide

```powershell
npm --prefix ui run storybook            # open the living style guide in the browser
npm --prefix ui run tokens               # rewrite the generated files after changing a token
```

The style guide shows every colour, typeface and component of the app with invented figures.
It does not need the app to be running. To stop it, press Ctrl+C. See
[docs/style-guide.md](docs/style-guide.md).

## Checking the work

```powershell
uv run pytest                            # engine tests and project-standard checks
uv run ruff check                        # code style
npm --prefix ui test                     # screen tests, including the colour rules
npm --prefix ui run build-storybook      # confirm the style guide still builds
cargo fmt --manifest-path window/src-tauri/Cargo.toml --check                           # window code layout
cargo clippy --manifest-path window/src-tauri/Cargo.toml --all-targets -- -D warnings   # window code faults
cargo test --manifest-path window/src-tauri/Cargo.toml                                  # window unit tests
uv run python -m tools.window_watch      # watch the window for connections to outside addresses
pre-commit run --all-files               # everything that runs before a commit
```

`uv run pytest` also starts the real window several times, once the window program is
built; close the app first. Those tests take about three and a half minutes, most of it
spent watching two starts for connections to other computers. Without a built window
program they are skipped and say so.

## Where things live

| Folder | Contents |
|---|---|
| `engine/` | The Python engine: local API, storage, profiles, money, data-source rules |
| `ui/` | The screen (TypeScript + React) |
| `window/` | The window program (Rust + Tauri) that starts the engine and shows the screen |
| `tools/` | Scripts and the checks behind the project standards |
| `tests/` | Engine tests and project-standard tests |
| `docs/` | Plain-language documents for each part of the app |
| `openspec/` | Requirements (specs) and the changes that deliver them |

Your own data is **not** in this folder. Profiles live in `%APPDATA%\HouseholdApp\profiles\`,
one encrypted file each. See [docs/profiles.md](docs/profiles.md).

## How changes are made

Every change is specified in `openspec/` first, built on its own branch, checked
automatically on GitHub, and merged through a pull request. Nothing is pushed straight to
`main`. The standards every change follows are in [docs/requirements.md](docs/requirements.md).
