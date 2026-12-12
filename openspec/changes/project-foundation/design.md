# Design

## Context

See proposal.md for motivation. Facts found on the owner's PC that shape the approach:

- The project folder holds only `.agents/`, `.claude/` and `openspec/`. There is no code and
  no git repository.
- Installed: git, Python 3.13, Node.js with npm. Not installed: GitHub CLI (`gh`), `uv`,
  `pre-commit`, `gitleaks`.
- `openspec/config.yaml` does not parse (its `context:` text is missing the `|` marker), so
  OpenSpec currently ignores it. Its content refers to another project's files.
- The owner is not a software engineer. Commands the owner runs must be few and documented.

## Goals / Non-Goals

**Goals:**

- A running skeleton (engine, local API, one status screen) that later changes add features to.
- Guardrails that make leaking data or adding a money-moving action hard to do by accident.
- Every standard backed by an automated check from the first commit.

**Non-Goals:**

- Any visual design. The status screen is unstyled; the style guide change owns appearance.
- Real financial data, importers or an aggregator connection.
- Database encryption and backups (see Decision 9).
- An installer or a desktop window (the `desktop-window` change).

## Decisions

### 1. Layout: one repository, two halves

```
Household App/
  engine/          Python: API, storage, profiles, money, data-source definition
    household/
      api/         the local API (requests the screen can make)
      storage/     opening profile databases, schema migrations
      sources/     the fetch-only data source definition
      calculations/  empty for now; every module here must be documented
      money.py  profiles.py  secrets.py  config.py
  ui/              TypeScript + React screen
  tools/           demo seed script, checks that are not tests
  tests/           engine tests and project-standard tests
  docs/            calculations.md, inspection-checklist.md, feature documents
  openspec/        specs and changes
  .github/workflows/ci.yml
```

*Why:* one repository keeps a change to the engine and its screen in one pull request.
*Alternative:* separate repositories for engine and screen; rejected as overhead for one person.

### 2. Engine: Python 3.13, FastAPI, uv

FastAPI serves the local API and produces a machine-readable description of it, which the
screen's API client is checked against. `uv` manages the Python version and packages with a
lock file so the app installs identically every time. Code style is checked by `ruff`.

*Alternatives:* Flask (no built-in API description or data validation); plain `pip` (no lock
file, so installs can differ between days).

### 3. Screen: React + TypeScript, built with Vite, tested with Vitest

All requests go through one module, `ui/src/api/client.ts`. A check (requirement 5.5) fails
if any other screen file makes a network request. This single rule is what keeps the screen
able to run in its own window later.

In development the screen runs on Vite's local server and forwards API requests to the engine.
For normal use, the screen is built once and the engine serves the built files itself, so the
owner starts one program.

### 4. Storage: SQLite, one file per profile, numbered migrations

Each profile is `%APPDATA%\HouseholdApp\profiles\<name>.db`. The database layout is created
and upgraded by numbered SQL files in `engine/household/storage/migrations/`, applied in order
and recorded inside the profile, so an older profile is upgraded when opened. The foundation
layout holds only what the demo profile needs: accounts and transactions, with amounts as
integer minor units plus a currency code.

The data folder can be overridden with the `HOUSEHOLD_DATA_DIR` setting, which tests use to
point at a temporary folder. The app refuses to start if that folder is inside the project.

*Alternative:* one database with a profile column on every table; rejected because a missing
filter would mix profiles, and a single file per profile is simpler to back up or delete.

### 5. Read-only enforcement: three layers

1. **Shape:** `sources/base.py` defines the data source as an interface whose public
   operations all begin with `fetch_`. A test inspects it and every class that implements it.
2. **Static check:** a test reads the engine's code and fails on any outgoing request that is
   not a GET, and on any outside host that is not in `engine/household/allowed_hosts.py`
   (empty in this change). Outgoing requests are only permitted through one wrapper module,
   so the check has one place to look.
3. **Credentials:** read-scope tokens only (requirement 1.3), enforced when the aggregator
   change arrives.

The local API does accept changing requests (create a profile, switch profile). These are
listed in `docs/local-api.md`, and a test compares that list with the API's own description.

*Alternative:* rely on review alone; rejected because the owner cannot review code.

### 6. Secrets: the `keyring` library

`secrets.py` wraps `keyring`, which stores values in Windows Credential Manager. No secret
exists in this change; the wrapper and its test are added now so the first real secret has
exactly one approved place to go.

### 7. Privacy guardrails in git

- `.gitignore` covers data and statement file types and environment files.
- The `pre-commit` tool runs `gitleaks` (secret scan) and `ruff` before each commit, and a
  pre-push hook that refuses a push to `main`.
- CI runs `gitleaks` over the full history on every push.

**GitHub plan limits:** on a free personal account, GitHub's own secret scanning, push
protection and branch protection rules are available for public repositories only. The repo
must be private, so these are replaced by the local hooks and the CI scan above. If the owner
later moves to a paid plan, branch protection can be switched on with no code change.

### 8. Continuous integration: GitHub Actions on Windows

One workflow, `ci.yml`, runs on every push and pull request on a Windows runner (the app's
only target): `ruff`, `pytest`, the screen's tests and build, and `gitleaks`. Private
repositories get a monthly allowance of free minutes; Windows minutes count double, and this
project's usage is expected to stay well inside it.

### 9. Encryption and backup: deferred, with a gate

This change creates only synthetic data, so nothing sensitive is at rest yet. Encrypting the
profile file (SQLCipher, key in Credential Manager), an optional app password, and a backup
command are a separate change, `profile-protection`. **Gate:** no change that imports real
data may be applied until `profile-protection` is archived. All database opening goes through
one function (`storage.open_profile`), so encryption is added in one place.

*Why defer:* encrypted SQLite needs a non-standard database driver on Windows whose
installation deserves its own investigation, and it should not hold up the skeleton.

### 10. Standards: rewrite `openspec/config.yaml` for this stack

The file is rewritten so it parses, keeping each idea and renaming its files:

| Idea kept | Was | Becomes |
|---|---|---|
| Documented calculations | `Calculations.txt` | `docs/calculations.md`, checked by `tests/test_calculations_doc.py` |
| Living feature documents | `docs/<feature>.md` + Python-drawn SVG | same, checked by `tests/test_feature_docs.py`; diagram tooling arrives with the first feature that needs one |
| Requirement format | NASA Appendix C, hierarchical IDs | same format, checked by `tests/test_requirements.py`; retired numbers in `openspec/retired-requirements.md`; inspection rows in `docs/inspection-checklist.md` |
| OKLCH colour and contrast | `tools/team_palette.py` | stated as a standard now; tokens and the contrast test are delivered by `living-style-guide` |

The glossary of banned terms and the shrinking-baseline mechanism are dropped: there is no
legacy to baseline, so every check must simply pass.

### 11. Demo profile: seeded generator

`tools/seed_demo.py` builds the `demo` profile from Python's random generator with a fixed
seed: a checking account, a savings account and a credit card, with at least 12 months of
transactions (pay, rent, groceries, subscriptions, card payments). Names and merchants are
invented. Later changes extend the generator as they add investments and assets.

### 12. Version control workflow

`main` is always working. Each OpenSpec change is developed on a branch named after the
change, pushed, and merged through a pull request once CI passes. This change is the one
exception at its very start: the first commit creates `main`.

## Risks / Trade-offs

- [Two toolchains (Python and Node) to keep updated] → Lock files pin versions; CI proves
  both install from scratch on every push.
- [Local hooks can be bypassed with a flag] → CI repeats the secret scan and all checks on
  GitHub; data outside the project folder remains the primary safeguard.
- [A leaked secret in a private repo is still stored on GitHub] → The pre-commit scan stops
  it before it leaves the PC; if one ever gets through, the token is revoked and the history
  rewritten.
- [The static read-only check can be fooled by unusual code] → Outgoing requests are only
  allowed through one wrapper module, and the check also fails if any other module imports a
  networking library.
- [Real data arrives before encryption exists] → Decision 9's gate, recorded in the roadmap.
- [Deferring OKLCH checks leaves a stated standard unverified for one change] → No colour is
  defined in this change; the status screen is unstyled.

## Migration Plan

Nothing exists to migrate. Rollback is deleting the branch; the GitHub repository can be
deleted from its settings page if the owner abandons the project.

## Open Questions

- Whether the app later needs a password at start-up in addition to encryption. Decided in
  `profile-protection`; it does not affect this change.
