# Tasks

## 1. Branch and tools

- [x] 1.1 Create the branch `desktop-window` from an up-to-date `main` and commit this change's planning files to it; verify `git branch --show-current` prints `desktop-window` and `git status` is clean
- [x] 1.2 Confirm the tools from the trial are in place: `rustc --version` and `cargo --version` print 1.100.1 or newer, and the C: drive has at least 6 GB free; verify by the printed versions and free space, and stop to tell the owner if space is short
- [x] 1.3 Add `rust-toolchain.toml` at the project root naming the installed Rust version with the `rustfmt` and `clippy` components; verify `cargo fmt --version` and `cargo clippy --version` run from the project folder and report that version
- [x] 1.4 Add `window/src-tauri/target/` and `window/src-tauri/gen/` to `.gitignore`; verify `git check-ignore window/src-tauri/target/release/Household.exe` reports it ignored, and that `docs/privacy.md` (which describes `.gitignore`) is still accurate

## 2. Session key and answer protections (engine)

- [x] 2.1 Add the session key to `engine/household/api/` per design Decision 4 (`create_app` takes or makes a start-up key; `GET /enter`; every other request needs the session cookie; the host-name check stays in front), have the shared test fixture enter through `/enter`, and add `tests/test_app_shell.py::test_requests_without_the_session_key_are_refused` and `::test_start_up_key_works_once` covering every scenario of requirements 5.8 and 5.9; verify both pass and the rest of `tests/test_app_shell.py` still passes
- [x] 2.2 Have `engine/household/launcher.py` take the start-up key from `HOUSEHOLD_START_KEY` or make one, refuse a supplied key shorter than 32 bytes with a plain message, open the browser at the `/enter` address, and print that address with `--no-browser`; add a test for each of those behaviours; verify the tests pass, `uv run household` opens the status screen, and the plain address opened in a private browser window shows the refusal sentence
- [x] 2.3 Mark every `/api/` answer, including refusals, `Cache-Control: no-store` and add `tests/test_privacy.py::test_api_answers_are_marked_not_to_be_stored`; verify it passes
- [x] 2.4 Send the content security policy of design Decision 7 with every answer and add `tests/test_app_shell.py::test_pages_carry_a_content_security_policy`; verify the test passes, and that the built screen loaded through headless Edge shows the version and profile with 0 policy violations in its console
- [x] 2.5 Update `docs/local-api.md` (the `/enter` row in the request table, a "Session key" section, the developer route and its cookie limit, the two answer protections, the address no longer always being port 8321) and add the row for requirement 2.8 to the safeguards table in `docs/privacy.md`; verify `uv run pytest tests/test_app_shell.py tests/test_feature_docs.py` passes
- [x] 2.6 Repeat the demonstration of requirement 5.6 through the browser route (`uv run household` on the demo profile) and record the date and result in the "App starts with one command" row of `docs/inspection-checklist.md`; verify the row shows the new date

## 3. The window program: project and rules

- [x] 3.1 Create the Tauri project in `window/` per design Decision 1 (Tauri's build tool pinned in `package.json` with `build` and `icon` commands; `Cargo.toml` with the direct packages named in the design and no `devtools` feature; `tauri.conf.json` with the name `Household`, the identifier of Decision 8, no windows listed, no bundled pages if Tauri allows it and otherwise a one-line placeholder page); verify `npm --prefix window ci` and `npm --prefix window run build` exit 0, `window/src-tauri/target/release/Household.exe` exists, and both lock files are committed
- [x] 3.2 Make the icon files with `npm --prefix window run icon` from `ui/public/favicon.svg` and delete the icon sets for other systems; verify by viewing the 16, 32 and 256 pixel pictures beside the `AppIcon` catalogue entry, and that `Household.exe` shows the house icon in File Explorer after a rebuild
- [x] 3.3 Write `tools/checks/window.py` with the rules of design Decision 12 and `tests/test_window_rules.py` with `test_window_grants_the_page_nothing` and `test_window_program_has_no_network_library`, plus a test that runs each rule on a broken sample (a permission file, a registered command, the `devtools` feature, a networking package, an outside address); verify all pass and each sample's finding names the file
- [x] 3.4 Add a commit check to `.pre-commit-config.yaml` that runs `cargo fmt --check` on the window program when a Rust file is staged; verify `pre-commit run --all-files` passes, that a deliberately misformatted Rust file is refused, and that `docs/privacy.md` (which describes that file) is updated
- [x] 3.5 Add the window program standard and `window/` to `openspec/config.yaml`, add its row to "The other standards" in `docs/requirements.md`, and start `docs/desktop-window.md` (what the window program does; Code, Runs and Tests; how to build it; how to add a package) registered in `docs/feature-docs.toml`; verify `openspec list --json` prints no parse warning and `uv run pytest tests/test_feature_docs.py` passes

## 4. The window opens on the engine, and the engine stops with it

- [x] 4.1 Write the Rust pieces that find the app folder and check the engine's Python and the built screen exist (design Decisions 2 and 10), with unit tests on temporary folders; verify `cargo test` passes
- [x] 4.2 Write the Rust pieces that ask Windows for a free port on 127.0.0.1 and make the start-up key from 32 random bytes, with unit tests (the key's length and form; two keys differ; the port is on 127.0.0.1); verify `cargo test` passes
- [x] 4.3 Wire the start-up sequence of design Decision 3: join the job object, start the engine with no console and the key in its environment, wait up to 15 seconds, open the one window on the `/enter` address (title `Household`, content area 1280 by 800 pixels, dark title bar), and place the browser part's folder under `HOUSEHOLD_DATA_DIR` when that is set; verify by building and starting the program on the demo profile and viewing a picture of its window showing the status screen
- [x] 4.4 Write the shared parts of `tests/test_window_e2e.py` (skip with a reason when the program is not built, fail instead when `HOUSEHOLD_REQUIRE_WINDOW=1`, refuse to run while the app is already open, a temporary data folder, find the window by its class `Tauri Window`, list the programs the window program started) and the tests `test_window_opens_on_the_engine` and `test_engine_stops_however_the_window_ends` covering every scenario of requirements 5.11 and 5.13; verify both pass with the built program and are reported as skipped, with the reason, when the program is moved aside
- [x] 4.5 Add the start-up sequence and "where the window keeps its files" to `docs/desktop-window.md`, and the window's two folders to "Where your data is" in `docs/privacy.md`; verify the folders named exist on the PC after a start and `uv run pytest tests/test_feature_docs.py` passes

## 5. Locking the window down

- [x] 5.1 Add the navigation rule and the new-window rule of design Decision 6, with a unit test for the address rule (this start's address allowed; another port, another host name for this PC, an outside address and a non-web address refused); verify `cargo test` passes
- [x] 5.2 Write the stand-in engine and its probe page under `tests/window_probe/` and the test helper that builds a temporary app folder around a copy of `Household.exe` (design Decision 12); verify the window program started from that folder loads the probe page and the stand-in's report file appears
- [x] 5.3 Add `test_window_stays_on_the_engine_address` and `test_page_calls_to_the_pc_are_refused` to `tests/test_window_e2e.py`, covering every scenario of requirements 5.15 and 5.16; verify both pass, and that each fails when its protection is taken away for the moment (the navigation rule made to allow everything; a permission file added)
- [x] 5.4 Add "What the window allows" to `docs/desktop-window.md`, including the result for new windows found in 5.3; verify `uv run pytest tests/test_window_rules.py tests/test_feature_docs.py` passes on the finished code

## 6. One copy, the window's place, and failed starts

- [ ] 6.1 Register the one-copy add-on first and bring the open window forward when a second copy starts; add `test_second_start_hands_over_to_the_first`; verify it passes
- [ ] 6.2 Register the window-place add-on and set the minimum content area to 1100 by 700 pixels; add `test_window_reopens_where_it_was_left` covering the three scenarios of requirement 5.17, saving and restoring the owner's own `.window-state.json` around the test; verify it passes and the owner's file is unchanged afterwards
- [ ] 6.3 Check the case of a remembered position on a screen that is no longer attached, by starting with the saved position set far off-screen; verify the window appears on a visible screen, or record the fix (delete `.window-state.json`) in `docs/desktop-window.md`
- [ ] 6.4 Write the message function and the five messages of design Decision 10, capture the engine's last 20 lines of error output, and add the watch that ends the window program when the engine stops; add unit tests for the wording of each message and `test_failed_start_shows_a_message` covering both scenarios of requirement 5.18 with the stand-in engine; verify `cargo test` and the new test pass
- [ ] 6.5 Add "When a start fails" to `docs/desktop-window.md`, listing each message and what to do; verify each documented message matches the program's wording

## 7. The outside connection

- [ ] 7.1 Write `tools/window_watch.ps1` (design Decision 14, step 1) and register it under `docs/desktop-window.md`; verify that over 5 starts of the real window program it lists each outside connection with the program that made it
- [ ] 7.2 Name the connection (step 2): which WebView2 program makes it, and the site name from the browser part's network log; if the log does not show it, ask the owner before running any tool that needs administrator rights; verify the findings (what was seen, how, and what remains unknown) are written into `docs/desktop-window.md`
- [ ] 7.3 Try to stop it (step 3): private mode first, then the switch or setting for what 7.2 named, each judged by the watch over 5 starts, with every attempt and its result recorded; verify the record lists each attempt and the count of outside connections it left
- [ ] 7.4 Close the gap (step 4). If stopped: build the setting in, and replace the gap on requirement 2.10 with its real verification. If not: put the facts and the three options to the owner, and apply the owner's decision to requirement 2.10 and to the limits in `docs/privacy.md`. Verify requirement 2.10 no longer carries an open TBR, `docs/privacy.md` states the outcome, and `openspec validate desktop-window --strict` and `uv run pytest tests/test_requirements.py` report nothing about 2.10

## 8. The Start menu entry and the owner's use

- [ ] 8.1 Write `tools/window_shortcut.ps1` (create, `-Desktop`, `-Remove`, and a folder option for tests) with the `shortcut` command in `window/package.json`, and add `tests/test_window_rules.py::test_shortcut_points_at_the_window_program`, which creates the entry in a temporary folder and reads back its target, working folder and icon; verify the test passes and `-Remove` leaves the folder empty
- [ ] 8.2 Update `README.md`: Rust and the C++ Build Tools under "What you need installed", building the window and creating the Start menu entry under first-time setup, starting from the Start menu under everyday use, the window checks under "Checking the work", and `window/` under "Where things live"; verify each documented command runs as written
- [ ] 8.3 Add the demonstration rows "App starts from the Start menu" (requirement 5.12) and "Window starts with the network disconnected" (requirement 5.7) to `docs/inspection-checklist.md`; verify the rows are present and `uv run pytest tests/test_requirements.py tests/test_feature_docs.py` reports nothing about them
- [ ] 8.4 Demonstrate with the owner: build the window program, create the entry, and start the app from the Start menu. Confirm the window appears within 10 seconds with the house icon in its title bar and on the taskbar and no terminal window; that closing it leaves no `Household` or engine program in Task Manager; that starting it twice gives one window; and that it starts with the PC's network disconnected. Record the date and results in the two rows from 8.3

## 9. Checks on GitHub

- [ ] 9.1 Add the "Window" job to `.github/workflows/ci.yml` per design Decision 13, every step pinned to an exact version; verify the job is green on the pushed branch with the window tests run, not skipped. If GitHub's machine cannot show a window, apply the fallback in the design's risks and record it in `docs/desktop-window.md`
- [ ] 9.2 Measure the "Window" job's time on a first run and on a cached run and the time a pull request now waits in total, and write them into `docs/desktop-window.md`; update the "CI run on pull request" row of `docs/inspection-checklist.md` to name both jobs, and the description of the workflow in `docs/privacy.md`; verify the three documents agree with the workflow file

## 10. Integration check

- [ ] 10.1 Run `uv run ruff check`, `npm --prefix ui test`, `npm --prefix ui run build`, `npm --prefix ui run build-storybook`, `cargo fmt --check`, `cargo clippy` with warnings as errors, `cargo test`, `npm --prefix window run build`, `uv run pytest` with `HOUSEHOLD_REQUIRE_WINDOW=1`, and `pre-commit run --all-files`; verify all exit 0, including the named-test-exists check for every requirement of this change
- [ ] 10.2 Confirm the change's boundaries: `git diff --stat main -- ui/src` prints nothing, `git status` lists no build output, and no file in the change holds a path, name or address personal to the owner; verify by the three outputs
- [ ] 10.3 Run `openspec validate desktop-window --strict`, push the branch and open the pull request; verify the CI run is green and record it in the "CI run on pull request" and "CI secret scan" rows of `docs/inspection-checklist.md`

## Workflow follow-up

- Merge the pull request once the owner approves, then archive the change.
- After merging, the owner runs `npm --prefix window run build` and `npm --prefix window run shortcut` once on `main`.
- Next change on the roadmap: `profile-protection` (encryption and backup), which must be archived before any change that imports real data.
- Later changes noted in the design: packaging and an installer; an audit of all three package sets for known security faults.
