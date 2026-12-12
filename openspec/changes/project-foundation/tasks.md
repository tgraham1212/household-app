# Tasks

## 1. Tools and repository

- [x] 1.1 Install `uv`, GitHub CLI, `pre-commit` and `gitleaks` (winget / `uv tool install`); verify each prints a version number
- [x] 1.2 Run `git init` with `main` as the branch, add `.gitignore` (data, statement, environment, build and cache file types) and `.gitattributes`; verify a scratch `statement.csv` shows as ignored in `git status --ignored`, then delete it
- [x] 1.3 Create the Python project (`pyproject.toml`, `engine/household/` package, `ruff` and `pytest` configured, `uv.lock`); verify `uv run pytest` and `uv run ruff check` both exit 0
- [x] 1.4 Scaffold `ui/` with Vite + React + TypeScript + Vitest and a lock file; verify `npm test` and `npm run build` in `ui/` both exit 0
- [x] 1.5 Write `README.md` (what the app is, the read-only and privacy rules, how to install and start) and make the first commit on `main`; verify `git log` shows 1 commit and `git status` is clean

## 2. Privacy guardrails

- [x] 2.1 Add `tests/test_privacy.py::test_data_file_types_are_ignored` covering every file type in requirement 2.2; verify it passes
- [x] 2.2 Implement `engine/household/config.py` (data folder under `%APPDATA%\HouseholdApp\`, `HOUSEHOLD_DATA_DIR` override, refusal when the folder is inside the project) with `test_data_folder_is_outside_project`; verify the test passes
- [x] 2.3 Add `.pre-commit-config.yaml` running `gitleaks` and `ruff` on commit, and run `pre-commit install`; verify `pre-commit run --all-files` exits 0
- [x] 2.4 Demonstrate requirement 2.3: attempt a commit containing a planted fake token, confirm it is rejected, discard the file; record the date and result in `docs/inspection-checklist.md`
- [x] 2.5 Add a pre-push hook that refuses pushes to `main` and demonstrate requirement 6.6 by running the hook against a simulated push to `main` and seeing it refuse; record the date and result in `docs/inspection-checklist.md`
- [x] 2.6 Implement `engine/household/secrets.py` over `keyring` with `tests/test_secrets.py::test_secret_round_trip_uses_credential_store` (writes and removes a throwaway entry); verify the test passes
- [x] 2.7 Write `docs/privacy.md` explaining each safeguard in plain language and what to do if a secret is ever committed; verify every file path it cites exists

## 3. Project standards

- [x] 3.1 Rewrite `openspec/config.yaml` per design Decision 10 so it parses; verify `openspec list --json` prints no parse warning
- [x] 3.2 Add `tests/test_requirements.py` (`test_requirement_format`, `test_ids_unique_and_never_reused`) reading `openspec/specs/` and active change specs, plus `openspec/retired-requirements.md`; verify the format and uniqueness checks pass on this change's specs (the named-test-exists check is expected to pass by task 9.1)
- [x] 3.3 Create `docs/calculations.md` and `tests/test_calculations_doc.py::test_every_calculation_module_is_documented` over `engine/household/calculations/`; verify it passes, and fails when a scratch module is added
- [x] 3.4 Create `docs/inspection-checklist.md` with the rows named in the specs, and `tests/test_feature_docs.py::test_docs_registered_and_paths_exist` with `docs/privacy.md` registered; verify it passes, and fails when a cited path is changed to one that does not exist
- [x] 3.5 Write `docs/requirements.md` describing the requirement format with one worked example; verify `tests/test_feature_docs.py` passes with it registered

## 4. Money

- [x] 4.1 Implement `engine/household/money.py` (whole minor units plus currency, refusal of fractional input and mixed currencies, exact add and subtract, display formatting); verify `tests/test_money.py` passes with the four tests named in the money-representation spec
- [x] 4.2 Add a "Money" section to `docs/calculations.md` stating the representation and rounding rule; verify `tests/test_calculations_doc.py` passes

## 5. Storage and profiles

- [x] 5.1 Implement `storage.open_profile` and the migration runner with migration 001 (accounts, transactions; amounts as integer minor units with currency); verify a test opens a new profile in a temporary folder and finds both tables at version 1
- [x] 5.2 Implement `engine/household/profiles.py` (list, create with name rules, switch, one file per profile); verify `tests/test_profiles.py` passes with the four tests named in the profiles spec, including the refused names
- [x] 5.3 Implement `tools/seed_demo.py` per design Decision 11; verify `tests/test_demo_profile.py::test_seed_is_repeatable` passes and the profile holds at least 3 accounts and 12 months of transactions
- [x] 5.4 Write `docs/profiles.md` (where profiles live, how to create, switch and rebuild the demo) and register it; verify the documented commands run as written

## 6. Read-only enforcement

- [x] 6.1 Add `engine/household/sources/base.py` (fetch-only data source definition), the single outgoing-request wrapper module and `allowed_hosts.py` (empty); verify `tests/test_read_only.py::test_source_interface_is_fetch_only` passes
- [x] 6.2 Add `test_engine_sends_get_requests_only` and `tests/test_privacy.py::test_outbound_hosts_match_allow_list` as static checks over engine code; verify both pass, and each fails against a scratch module containing a POST request to an unlisted host
- [x] 6.3 Write `docs/read-only.md` explaining the three layers and how a future data source is added; register it and verify `tests/test_feature_docs.py` passes

## 7. Engine API

- [x] 7.1 Implement the FastAPI app with status, list profiles, create profile and switch profile requests; verify `tests/test_app_shell.py::test_status_reports_version_and_profile` passes
- [x] 7.2 Implement the engine launcher that binds 127.0.0.1 and refuses any other address; verify `test_engine_binds_loopback_only` passes
- [x] 7.3 Write `docs/local-api.md` listing every request and marking the data-changing ones; verify `test_changing_routes_are_local_only` passes by comparing that list with the API's own description

## 8. Screen and start command

- [x] 8.1 Implement `ui/src/api/client.ts` and the unstyled status screen (app name, version, open profile, engine-not-running message after 5 seconds); verify `ui/src/App.test.tsx` passes and `tests/test_app_shell.py::test_ui_has_single_data_client` passes
- [x] 8.2 Make the engine serve the built screen and add one start command (`uv run household`) that starts the engine and opens the screen; demonstrate requirement 5.6 by running it and seeing the status screen show `demo`, and record the result in `docs/inspection-checklist.md`
- [x] 8.3 Add the start, test and demo-rebuild commands to `README.md`; verify each documented command runs as written

## 9. CI and GitHub

- [x] 9.1 Add `.github/workflows/ci.yml` (Windows runner: ruff, pytest, UI tests and build, gitleaks over full history); verify the same commands all exit 0 locally, including the named-test-exists check from task 3.2
- [x] 9.2 Ask the owner to confirm, then sign in with `gh auth login` and create the private repository; verify `gh repo view --json visibility` reports PRIVATE and record it in `docs/inspection-checklist.md`
- [x] 9.3 Push `main`, then open this change's remaining work as a pull request from a branch; verify the CI run on the pull request is green and record the run in the "CI run on pull request" and "CI secret scan" rows of `docs/inspection-checklist.md`

## 10. Integration check

- [x] 10.1 From a fresh clone in a temporary folder, follow `README.md` to install, build the demo profile and start the app; verify the status screen shows `demo`, a second profile can be created and switched to, and `git status` in the clone shows no data files
- [x] 10.2 Run `openspec validate project-foundation --strict` and the full test suite; verify both pass

## Workflow follow-up

- Archive the change once the pull request is merged.
- Next changes, in order: `living-style-guide`, then `desktop-window`. `profile-protection` (encryption and backup) must be archived before any change that imports real data.
