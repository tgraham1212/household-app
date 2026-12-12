# Household

A home and personal finance app that runs entirely on your own Windows PC. It tracks
spending, investments and assets, and shows them in many ways.

## Two rules that never bend

1. **Read-only.** The app reads financial data. It has no way to spend, trade or transfer.
   See [docs/read-only.md](docs/read-only.md).
2. **Private.** Your financial data and credentials stay on your PC and never go to GitHub.
   See [docs/privacy.md](docs/privacy.md).

## What you need installed

| Tool | What it is for | Install |
|---|---|---|
| git | Version control | `winget install Git.Git` |
| uv | Runs the Python engine and installs its packages | `winget install astral-sh.uv` |
| Node.js 22 or newer | Builds the screen | `winget install OpenJS.NodeJS.LTS` |
| pre-commit | Runs checks before each commit | `uv tool install pre-commit` |
| gitleaks | Scans for secrets before each commit | `winget install Gitleaks.Gitleaks` |
| GitHub CLI | Talks to GitHub | `winget install GitHub.cli` |

## First-time setup

Run these once, from the project folder:

```powershell
uv sync                                  # install the engine's packages
npm --prefix ui ci                       # install the screen's packages
npm --prefix ui run build                # build the screen
pre-commit install                       # switch on the commit and push checks
```

## Everyday commands

```powershell
uv run household                         # start the app and open its screen
uv run household demo                    # rebuild the synthetic demo profile
uv run household profile list            # list profiles
uv run household profile create home     # create an empty profile named "home"
uv run household profile open home       # choose which profile the app opens
```

To stop the app, press Ctrl+C in the window where it is running.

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
pre-commit run --all-files               # everything that runs before a commit
```

## Where things live

| Folder | Contents |
|---|---|
| `engine/` | The Python engine: local API, storage, profiles, money, data-source rules |
| `ui/` | The screen (TypeScript + React) |
| `tools/` | Scripts and the checks behind the project standards |
| `tests/` | Engine tests and project-standard tests |
| `docs/` | Plain-language documents for each part of the app |
| `openspec/` | Requirements (specs) and the changes that deliver them |

Your own data is **not** in this folder. Profiles live in `%APPDATA%\HouseholdApp\profiles\`.
See [docs/profiles.md](docs/profiles.md).

## How changes are made

Every change is specified in `openspec/` first, built on its own branch, checked
automatically on GitHub, and merged through a pull request. Nothing is pushed straight to
`main`. The standards every change follows are in [docs/requirements.md](docs/requirements.md).
