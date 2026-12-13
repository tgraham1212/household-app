# Design

## Context

See proposal.md for motivation. Facts found in the project and in the trial that shape the
approach:

- The engine is started by `engine/household/launcher.py` (`uv run household`). It listens on
  127.0.0.1 only, on port 8321 unless told otherwise, opens the default browser one second
  later, and serves both the local API and the built screen (`ui/dist/`). It can also be run
  as `python -m household.launcher --no-browser --port N`.
- The local API (`engine/household/api/__init__.py`) checks the name a request is addressed
  to, and nothing else. Any program on the PC, and any browser tab, gets an answer.
- The screen talks to the engine through relative `/api/` paths in one file
  (`ui/src/api/client.ts`), so it works wherever the engine serves it. Nothing under
  `ui/src/` needs to change for a window.
- `.venv\Scripts\python.exe` is a small starter that launches the real Python as a second
  program. The engine is therefore a grandchild of whatever starts it, and stopping the
  starter alone leaves the engine running.
- Project-standard checks are small Python modules in `tools/checks/`, run by `tests/`, each
  also run against a deliberately broken sample. `tools/checks/requirements.py` reads the
  specs of changes in progress and fails while a named test does not exist yet; that is
  expected until the tasks are done.
- CI (`.github/workflows/ci.yml`) has two jobs: "Checks" on Windows and "Secret scan" on
  Linux. Every step is pinned to an exact version.

The trial (a throwaway Tauri 2.13 program, since deleted) showed, on the owner's PC:

| Checked | Result |
|---|---|
| Time from start to a loaded window | about 2.5 seconds |
| Calls from the page to functions of the PC, with no permission file | all refused ("not allowed by ACL"), including a function the program itself had registered |
| Page asks to load an outside site | refused; the window stayed on the engine |
| Second copy started | handed over to the first and ended |
| Window closed normally | engine gone in under 0.1 seconds, port closed |
| Window program killed by force | nothing left running |
| Window moved, closed, reopened | same size and position |
| Outside connections in 60 seconds | **1 per start**, from the Microsoft WebView2 component (Decision 14) |

Rust 1.100.1 and Visual Studio Build Tools 2022 are installed on the owner's PC.

## Goals / Non-Goals

**Goals:**

- The owner starts the app from the Start menu and never sees a terminal.
- Nothing the window program starts outlives it.
- The page in the window can do exactly what a page in a browser tab could do with the
  engine, and nothing more with the PC.
- Only the window (or the developer's browser tab) that an engine was started for gets
  answers from it.
- The new code is held to the same standard as the rest: formatted, linted, tested, and
  covered by project-standard checks that can fail.
- The owner sees and uses the tools a professional team would use for a desktop program.

**Non-Goals:**

- Packaging. The window program is built on the owner's PC and runs from the project folder;
  it needs the project's `.venv` and built screen beside it. An installer, a single file to
  copy to another PC, code signing and automatic updates belong to a later change.
- Protection from a program that already runs as the owner with bad intent. Such a program
  can read the engine's memory or the profile file directly. The session key closes the easy
  routes (another browser tab, a web page, a script that scans ports), not that one.
- Encrypting the profile or the browser part's working files (`profile-protection`).
- A tray icon, a second window, menus, keyboard shortcuts of the app's own.

## Decisions

### 1. A `window/` folder holding a standard Tauri project

```
window/
  package.json            the Tauri command-line tool, and the build, icon and shortcut commands
  package-lock.json
  src-tauri/
    Cargo.toml  Cargo.lock
    tauri.conf.json       name, identifier, icon; no windows listed (the code opens the one window)
    build.rs
    icons/                made from the house drawing
    src/                  seven small Rust files
rust-toolchain.toml       at the project root: the exact Rust version, with rustfmt and clippy
```

The program is called "the window program" in every document, because "shell" already means
something else in this project (`app-shell` is the engine plus screen). It is built with
`npm --prefix window run build`, which runs Tauri's own build tool without the packaging
step and produces `window/src-tauri/target/release/Household.exe`. The build folder is
ignored by git. `Cargo.lock` and `package-lock.json` are committed, so the same versions are
built on the PC and in CI.

*Why Tauri's build tool and not plain `cargo build`:* the tool switches the program into its
release form, in which the browser part's developer tools are off. A plain build leaves them
on.
*Alternatives:* putting `src-tauri/` inside `ui/` (Tauri's usual layout, for programs that
carry their screen inside them; ours loads the screen from the engine, and `ui/` stays a
pure screen project); pywebview (a Python library; one language fewer, but it needs
PyInstaller for a no-terminal start, has no ready "one copy" or "remember the window" parts,
and uses the same WebView2 component); Electron (carries its own 100 MB+ browser and a
Node.js process with full access to the PC that must be fenced off by hand).

### 2. The window program finds the app by walking up from its own location

It looks in the folder that holds `Household.exe`, then each folder above, for the first one
containing `pyproject.toml` and `openspec/`. That is the same rule the engine uses
(`config.project_root`). From that folder it uses `.venv\Scripts\python.exe` and checks that
`ui\dist\index.html` exists.

*Why:* no path is baked into the program and no setting is needed; moving the project folder
only means recreating the Start menu entry. It also gives the tests their seam: a copy of
the program placed inside a temporary folder with those two markers runs whatever stand-in
engine the test puts there (Decision 12), so the program needs no test-only switch.
*Alternative:* an environment variable naming the project (what the trial did); rejected
because a setting that tells the program what to run is one more thing to get wrong.

### 3. Start-up sequence

```
 Household.exe
   |
   |  1. Another copy running?  --yes-->  ask it to come forward; end
   |  2. Join a Windows "job" set to end all members when the job closes
   |  3. Find the app folder; check the engine's Python and the built screen exist
   |  4. Ask Windows for a free port on 127.0.0.1
   |  5. Make a start-up key: 32 random bytes from Windows
   |  6. Start  python -m household.launcher --no-browser --port P
   |        (no console window; key passed in the environment, not on the command line)
   |  7. Wait until 127.0.0.1:P accepts a connection (limit 15 seconds)
   |  8. Open the window on  http://127.0.0.1:P/enter?key=K
   |        engine: key correct and unused?  -> issue session cookie, send on to "/"
   |  9. Watch the engine; if it stops, say so and end
   v
 window closed, crash, or Task Manager  ->  job closes  ->  Windows ends the engine
                                                            and the browser part
```

- **Port:** the window program opens a listening socket on port 0, reads the port Windows
  chose, and closes it before starting the engine. Another program could take the port in
  that instant; the engine then fails to start and step 7 reports it. Starting again picks a
  new port.
- **Key in the environment:** the command line of a running program can be read by other
  programs; its environment cannot be read without the right to read its memory.
- **Wait:** the engine answered in 1.6 to 2.2 seconds in the trial. The 15-second limit is
  the figure in requirement 5.18.

### 4. The session key lives in the engine, and no start is keyless

Two requirements (5.8, 5.9) are met by a small piece placed in front of every request:

- `create_app` takes a start-up key; when none is given it makes one. The launcher takes the
  key from the environment variable `HOUSEHOLD_START_KEY` (set by the window program) or
  makes its own with Python's `secrets` module.
- `GET /enter?key=K` compares K with the start-up key in constant time. On the first correct
  use it makes a second random value, the session key, sets it as a cookie
  (`HttpOnly`, `SameSite=Strict`, path `/`, no expiry date) and answers with a redirect to
  `/`. From then on `/enter` refuses every key.
- Every other request must carry that cookie. Without it the answer is code 401 and one
  plain sentence. This covers the screen's files as well as `/api/`.
- The check on the name a request is addressed to stays in front of the key check.

Because the cookie goes with every request the page makes to its own origin, **the screen's
code does not change**, and page scripts cannot read the key.

The developer route keeps working: `uv run household` opens the browser at the `/enter`
address, and with `--no-browser` it prints that address. The screen's own development server
(`npm --prefix ui run dev`) also works once that address has been opened, because browsers
share a cookie between ports of one host.

Tests that drive the engine in-process (`tests/test_app_shell.py`) enter through `/enter`
in their shared fixture, so there is no "key off" mode anywhere to be left on by mistake.

*Alternatives:* a header added to each request by the window (Tauri offers no dependable way
to add one to pages it did not bundle, and the screen files themselves would stay open);
handing the key to the page's scripts (the screen would have to change, and scripts could
read the key); setting the cookie from the window program through Tauri's cookie interface
(keeps the key out of an address, but leaves the developer's browser route without a way in
and moves the logic to where it is harder to test).

### 5. Stopping: a Windows job object, and a watch on the engine

Before starting anything, the window program creates a Windows job object set to
"end every member when the job closes" and puts itself in it (crate `win32job`). Programs
started by a member join automatically, so the engine's starter, the real Python, and the
browser part's helper programs are all members. Windows closes the job when the window
program ends for any reason, including being killed, and ends the members. This is the only
approach that reaches the grandchild engine after a crash.

The engine is ended, not asked to finish. SQLite, which holds the profiles, is built to
survive this, and today the engine writes only when a profile is created or switched.

A background thread waits on the engine. If the engine ends while the window is open, the
window program shows a message and ends (requirement 5.18).

*Alternatives:* ending the engine in the window's "closing" event (misses crashes and Task
Manager); having the engine check that its parent is alive (the parent is the starter, not
the window program; and a polling loop in the engine is more code than the job object).

### 6. What the window allows

| Rule | How |
|---|---|
| The page can call no function of the PC | The program registers no commands and has no `capabilities/` folder. Tauri's own functions and the two add-ons' functions are refused for a page without a permission; the trial confirmed it. |
| The window stays on the engine | The window's navigation rule allows `http://127.0.0.1:P/...` for this start's port and refuses everything else. |
| Requests go to the engine only | A filter in front of every request the browser part makes for a page (WebView2's `WebResourceRequested`, reached through the handle Tauri gives for the window) answers any request that is not for `http://127.0.0.1:P/...` with "403 Refused" itself, so it is never sent. Added while building; see below. |
| No new windows | The window's new-window rule refuses every request. Tauri's default without a rule is not stated in its documentation, so the test for requirement 5.15 decides whether the rule is working. |
| Developer tools are off | The release form of the program, and no `devtools` feature in `Cargo.toml`. |
| No remote pages are granted anything | `tauri.conf.json` has no `remote` entry and no global Tauri script. |

*Found while building (2026-12-12):* the navigation rule alone does not keep a request from leaving. The first run of the test for requirement 5.15 showed it: when a page asked to go to another address, the window stayed where it was, but the stand-in engine's second address still received the request, session cookie included. Microsoft's documentation of the rule says the same ("for performance reasons, GET HTTP requests may happen, while the host is responding"). A page script could therefore have used refused navigations to carry figures out, which is exactly what requirement 5.15 exists to stop. The request filter above closes that: with it, the test hears 0 requests on the other addresses. It needs two more named packages, `webview2-com` and `windows-core` (both were already built in, as parts of Tauri), and a second small function marked `unsafe`, because calls into WebView2 are. Requirement 5.15 is reworded to cover requests as well as what is shown, with a scenario for each. If the filter cannot be put in place at a start, the window program shows a message and ends.

*Also found:* Tauri refuses new windows by default when a program gives no rule, so the test for new windows passes with or without the program's own rule. The rule is kept so that the behaviour is the program's own choice and not a default that a later Tauri version could change.

The browser part is started with Tauri's own default switches, which turn off Microsoft
SmartScreen checks of the pages shown. Any switches added by Decision 14 are added to those,
not put in their place.

### 7. Two answers-side protections in the engine

- **`Cache-Control: no-store`** on every answer under `/api/`, including refusals
  (requirement 2.8). The browser part keeps a cache on disk; this keeps figures out of it.
  The screen's own files (scripts, fonts) may still be cached; they hold no data.
- **A content security policy** on every answer (requirement 5.10): everything from the
  engine itself only; no inline scripts; inline style attributes allowed, because React and
  the chart library set sizes that way; `data:` allowed for images and fonts, because the
  screen's build tool turns very small files into them; no plug-ins, no framing by other
  pages. The exact text is settled by loading the built screen and seeing 0 violations
  reported.

Both protect the developer's browser route as well as the window.

### 8. One copy, and the window's place

- **One copy:** Tauri's official `single-instance` add-on, registered first. The second copy
  hands its start to the first and ends before it creates a job or starts an engine. The
  first restores its window if minimised and brings it to the front.
- **Size and position:** Tauri's official `window-state` add-on. First start: content area
  1280 by 800 pixels; minimum 1100 by 700, the width the style guide is built for. The title
  bar follows the dark theme.
- **Identifier:** `HouseholdApp`, so the files the window keeps sit under the folder name the
  project already documents. If Tauri's build tool refuses an identifier without a full
  stop, `local.household.app` is used and the documents name that folder instead.

Where the window keeps files:

| What | Where | Holds |
|---|---|---|
| Window size and position | `%APPDATA%\HouseholdApp\.window-state.json` | numbers only |
| The browser part's working files | `%LOCALAPPDATA%\HouseholdApp\EBWebView\` (about 35 MB) | cached copies of the screen's files, the browser part's settings; no API answers (Decision 7) |

When the existing setting `HOUSEHOLD_DATA_DIR` is present, the browser part's folder is
placed inside that folder instead. Tests use this so that they never touch the owner's own
folder.

### 9. The icon

`npm --prefix window run icon` runs Tauri's icon tool on `ui/public/favicon.svg`, the drawing
generated from the tokens, and writes the Windows icon file and the picture sizes Tauri needs
into `window/src-tauri/icons/`. Icon sets for other systems that the tool also writes are
deleted. The files are committed; the command is rerun if the drawing ever changes.

### 10. Messages when a start fails

The window program checks before it starts the engine, and says exactly what to do:

| Found | Message tells the owner to |
|---|---|
| No app folder above the program | rebuild the window program from the project folder |
| No `.venv\Scripts\python.exe` | run `uv sync` |
| No `ui\dist\index.html` | run `npm --prefix ui run build` |
| Engine not answering after 15 seconds | read the engine's last lines, which are quoted |
| Engine stopped while the window was open | start the app again |

Messages are standard Windows message boxes (crate `windows-sys`, one small function). The
engine's error output is captured and its last 20 lines kept for the fourth message; its
ordinary output is discarded.

*Alternative:* Tauri's dialog add-on; rejected because it adds page-callable functions that
would then have to be kept refused.

### 11. The Start menu entry

`npm --prefix window run shortcut` runs `tools/window_shortcut.ps1`, which creates
`Household.lnk` in the owner's Start menu folder, pointing at the built program, with the
project folder as its working folder. `-Desktop` adds one on the desktop; `-Remove` deletes
both. The entry is an ordinary Windows shortcut file; nothing is written to the registry and
no administrator rights are needed.

### 12. Checks and tests

| Layer | Where | What it covers |
|---|---|---|
| Rust unit tests | `window/src-tauri/src/` (`cargo test`) | Pure pieces: is an address the engine's; find the app folder from a path; key length and form; the wording of each message |
| Project-standard checks | `tools/checks/window.py`, run by `tests/test_window_rules.py`, each also on a broken sample | Requirements 5.16 and 2.9: no `capabilities/` files; no registered commands; no `devtools` feature; no `remote` or global-script setting; direct packages in `Cargo.toml` match a written list; the list of packages built into the Windows program (`window/packages.txt`) holds none of a list of packages that contact other computers; source and settings name no address but 127.0.0.1; socket code appears in one file only |
| Tests of the real window | `tests/test_window_e2e.py` | Requirements 5.11, 5.13 to 5.18: start the built program, find its window, close it, kill it, start a second copy, move it |

*Corrected while building (2026-12-12):* the package rule was first written as "`Cargo.lock`
holds none of a list of packages". The lock file also names packages that are built only on
other systems, among them an HTTP library (`reqwest`, `hyper`) that Tauri uses on Linux, so
that rule would have failed on a program that does not contain them. Rust's build tool can
say which packages go into the Windows program (`cargo metadata --filter-platform`); its
answer is committed as `window/packages.txt` with a fingerprint of the lock file, the rule
reads that list without needing Rust, and a test compares the list with the build tool's
own answer wherever Rust is installed. What the list shows: no web client, no web server
and no encryption layer (TLS) is built in. Tauri's own machinery does bring `tokio`, `mio`
and `socket2`, which hold plain socket code; the source rule keeps the window program's own
code from using them, and `docs/desktop-window.md` states this as a limit.

The window tests need the built program. They are skipped with a stated reason when it has
not been built, and fail instead of skipping when `HOUSEHOLD_REQUIRE_WINDOW=1`, which CI
sets. They refuse to run while the owner's own copy of the app is open, with a message
saying so, because the second-copy rule would otherwise hand the test's start to it.

Tests of what a page can do (5.15, 5.16, 5.18) use a **stand-in engine**: a few dozen lines
under `tests/window_probe/` that follow the same start-up contract (port argument, key in
the environment, `/enter`) and serve one probe page. The page tries to call functions of the
PC, to load another address, and to open a new window, and reports what happened back to the
stand-in, which writes it to a file the test reads. The test builds a temporary app folder
(the two marker files, a fresh virtual environment, the stand-in in place of the engine) and
puts a copy of `Household.exe` inside it (Decision 2). The addresses the probe tries are on
this PC or cannot exist, so the tests cause no outside traffic.

The window is found by its window class, `Tauri Window`. The "main window" that Windows
reports for the program is a hidden helper belonging to the one-copy add-on; the trial lost
time to that.

The window-position test saves the owner's `.window-state.json` first and puts it back
afterwards, because that one file's place cannot be redirected.

*Alternatives:* Tauri's WebDriver support (drives the page like a browser test tool; more to
install, and the things to prove here are about programs and windows, not page content);
`cargo-deny` for the package rules (the standard Rust tool for this; it needs installing on
the PC, and a Python check matches how every other project standard is checked. See Open
Questions).

### 13. CI and commit checks

A third CI job, "Window", runs beside "Checks" on Windows: install the pinned Rust version
with a build cache, format check (`cargo fmt --check`), linter with warnings as errors
(`cargo clippy`), unit tests, build the screen, build the window program, then the window
tests with `HOUSEHOLD_REQUIRE_WINDOW=1`. Running beside "Checks" keeps the wait for a pull
request close to what it is now. The job's time, cold and with the cache, is measured and
written into `docs/desktop-window.md`.

Outcome (2026-12-12): the job is green on GitHub with every window test run and none
skipped, so the fallback under Risks was not needed. The wait did not stay close to what
it was: "Checks" takes about 2 minutes, and "Window" takes 7 to 8 minutes with the build
cache and about 16 without it, so a pull request now waits 7 to 8 minutes. About half of
that is the tests of the real window, and most of that half is the two 75-second watches
of requirement 2.10. Changed while building: the job also sets the machine's screen size
and a machine-wide debugging port for the tests; `docs/desktop-window.md` says why.

Before each commit, `cargo fmt --check` runs when a Rust file is staged. The linter and the
tests stay in CI, as they take minutes.

### 14. The outside connection (the open item)

In 7 of 7 trial starts, one of the WebView2 programs opened a single encrypted connection to
an address in the ranges 52.96.x.x, 40.9x.x.x or 40.104.x.x. Four attempts did not stop it:
`--disable-background-networking`, `--disable-component-update`, a proxy setting pointing at
nothing, and a rule refusing all name look-ups. The last two suggest the connection is not
made by the browser's ordinary network code. What it is, and what it carries, is not known.
Requirement 2.10 records this as a gap with a date.

The work, in order:

1. **Reproduce** with the real window program and `tools/window_watch.py`, a kept version
   of the trial's watch: it lists every outside connection made by the programs the window
   starts over 60 seconds, and which of them made it.
2. **Name it.** Start the browser part with its own network log switched on and look for the
   address. If it is not there, record the name look-ups made during a start with Windows'
   own tools; those need administrator rights, so the owner is asked first.
3. **Try to stop it**, least intrusive first: the browser part's private mode, which also
   stops it writing history; then the switch or Microsoft setting for whatever step 2 named.
   Each attempt is judged by step 1's watch over 5 starts.
4. **Close the gap one of two ways:**
   - *Stopped:* the setting is built in, requirement 2.10 gets a real verification in place
     of the gap, and the watch becomes that verification.
   - *Not stoppable:* the owner chooses, with the facts from step 2: accept it (2.10 is
     reworded to name the exception and `docs/privacy.md` lists it under limits), or block
     it (a private copy of the WebView2 component beside the program plus one Windows
     Firewall rule against that copy, which needs administrator rights once and a few
     hundred MB of disk), or stop the change. The spec is edited to match before the change
     is finished.

A browser tab has the browser's own background traffic too, so this is probably not new
exposure; but in a window of our own it is ours to account for.

*Outcome (2026-12-12): stopped.* The watch found three kinds of connection, not one: Microsoft Edge's configuration service about a second after a first start, the browser's component updater 61 seconds after every start, and the trial's connection, which is Microsoft's sign-in library (`oneauth.dll`) loading in the browser part's main program at every everyday start and connecting to Microsoft's Outlook and Office servers. That library does not use the browser's network code, which is why the trial's four attempts could not touch it. It is kept from loading by switching off two of the browser part's features together (`msOneAuthWAM` and `msForceOneAuthWAM`); the other two connections are stopped by ordinary switches, and a rule that lets no site name resolve backs them up. Private mode had no effect and is not used. The switches live in a seventh source file, `browser.rs`; they are added to Tauri's default features, as Decision 6 requires, and Tauri's switch for playing sound without a click is left out because the screen has no sound. Requirement 2.10 is now verified by a test that watches a first-ever and an everyday start for 75 seconds each (60 would miss the updater), and its scenario is reworded to say so. What the sign-in library sent, and to which of Microsoft's site names, was not found out: that needs administrator tools, and the connection is gone. The full record of attempts is in `docs/desktop-window.md`.

*Changed while building:* the watch is `tools/window_watch.py`, in Python and not PowerShell, so that the test of requirement 2.10 runs the same code as the tool.

### 15. Documents

- New `docs/desktop-window.md`, registered in `docs/feature-docs.toml` with the window
  program's source files, its settings, `tools/checks/window.py`, `tools/window_shortcut.ps1`
  and `tools/window_watch.py`: what the window program does, the start-up sequence, what the
  window allows, where it keeps files, how to build it, how to add a package to it, what to
  do when a start fails.
- `docs/local-api.md`: the session key and `/enter`; the address is no longer always port
  8321; the two protections of Decision 7.
- `docs/privacy.md`: the window's two folders in "Where your data is"; safeguard rows for
  requirements 2.8 to 2.10; the outside connection under limits until it is settled.
- `docs/requirements.md` and `openspec/config.yaml`: a project standard for the window
  program (grants the page nothing; no networking library; packages match the written list),
  and `window/` in the description of the stack.
- `docs/inspection-checklist.md`: demonstrations for requirement 5.12 and for the offline
  start in the window; the "CI run on pull request" row names the new job.
- `README.md`: Rust and the C++ Build Tools under "What you need installed"; building the
  window and creating the Start menu entry; the everyday way to start the app.

## Risks / Trade-offs

- [The outside connection cannot be stopped] → Decision 14 ends in an owner decision, not a
  silent acceptance; the requirement stays a dated gap until then.
- [GitHub's Windows machines cannot show a window, or lack WebView2] → The first CI task
  finds out. If so, the "Window" job still formats, lints, unit-tests and builds, and the
  window tests are run on the owner's PC before each pull request and recorded in
  `docs/inspection-checklist.md`.
- [Disk space: 10.6 GB free; a release build is 1.3 GB and the test and linter builds add a
  second folder of similar size] → The first task checks for 6 GB free. `cargo clean` gives
  it all back and is documented.
- [Tauri pulls in several hundred Rust packages, far more code than the engine's own] → The
  page can reach none of it (Decision 6); versions are pinned by `Cargo.lock`; the direct
  packages are a written list that a check enforces; a wider audit of all three package sets
  is an open question.
- [A Tauri or WebView2 update changes a default this design relies on] → The window tests
  check behaviour, not settings: if pages become able to call functions or leave the engine,
  the tests fail.
- [The engine is ended abruptly on close] → Safe for SQLite. Revisited when a change adds
  long writes (imports), which may want the engine to be asked to finish first.
- [The saved window position is on a screen that is no longer attached] → Checked during the
  window-position task; the documented fix is deleting `.window-state.json`.
- [The start-up key appears in the browser part's history file] → It has been used up by
  then (requirement 5.9), and private mode, if adopted in Decision 14, stops history being
  written at all.
- [In the developer's browser route, the session cookie is also sent to other programs
  serving pages on 127.0.0.1, because cookies ignore ports] → Those are the owner's own
  programs; the limit is written into `docs/local-api.md`. It does not apply to the window,
  which never visits another address.
- [The requirement-format check fails until the named tests exist] → Expected while the
  change is in progress; the last task confirms the whole suite is green before merging.
- [Rust is a new language for the project] → The program is a few hundred lines with no
  `unsafe` code outside two small functions (the message box and the request filter), and the formatter and linter are part
  of every push.

## Migration Plan

The work happens on a branch named `desktop-window` and merges through one pull request once
CI is green. No stored data changes form.

After merging, the owner runs two commands once (`npm --prefix window run build`, then
`npm --prefix window run shortcut`) and from then on starts the app from the Start menu.
After a later update to the app, the first command is run again.

Rolling back is reverting the merge, running `npm --prefix window run shortcut -- -Remove`
before doing so, and optionally deleting the two folders in Decision 8. `uv run household`
then works as it did, without a key.

## Open Questions

- Whether to audit all three package sets (Python, npm, Rust) for known security faults on
  every push, with the standard tool for each (`pip-audit`, `npm audit`, `cargo-deny`). Worth
  its own small change, so that the three are treated alike.
- Whether pages may ever save a file (for a future "export to CSV"). Today the engine offers
  nothing to save, so the question does not arise; it is decided with the first export
  feature.
- Whether the engine should be asked to finish before being ended, once imports exist.
