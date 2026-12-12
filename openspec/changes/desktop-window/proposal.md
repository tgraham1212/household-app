# Proposal

## Why

The app opens as a tab in whatever web browser is the default, started by typing a command
into a terminal that must stay open. That is fine for building the app and wrong for using
it: a finance app should open from the Start menu in a window of its own, and a general
browser (with its extensions, history and other tabs) is more company than financial figures
need. Any other program or web page on the PC can also ask the engine for data today, because
the engine answers every request that reaches it.

This is the right moment because the screen is still one status page. The window, and the
lock on who may talk to the engine, are in place before the first real figures exist.

The approach was settled with the owner in the explore stage and proven with a throwaway
trial on the owner's PC ("level 2 with Tauri"), so this change builds what was chosen; it
does not reopen those choices.

## What Changes

- Add a **window program**: a small Windows program, written in Rust with the Tauri
  framework, that is the everyday way into the app. It starts the engine, waits until the
  engine answers, and shows the screen in one window titled "Household" with the house icon.
  The screen's own code is unchanged; the window loads it from the engine, as a browser tab
  does today.
- Add a **Start menu entry** (and, if wanted, a desktop shortcut) with the house icon. No
  terminal window appears.
- **One copy at a time**: starting the app while it is open brings the open window forward.
- **The engine stops when the window does**, however the window ends: closed normally, or
  ended abruptly by a crash or by Task Manager. Nothing is left running in the background.
- **The window is locked down**: it shows the engine's pages and nothing else, it refuses to
  open other windows, and the page inside it is given no access to the PC (files, programs,
  window controls). The window program's own code contains no networking library.
- Add a **session key**, so the engine answers only the window (or browser tab) it was
  started for. Each start makes a new random key that works once. **BREAKING** for anyone
  typing the engine's address into a browser by hand: without the key the engine now answers
  "not for you". The developer command still opens a browser tab that works.
- **Keep figures out of the browser part's disk cache**: the engine marks every answer that
  carries data as "do not store", and tells the page it may load and contact the engine only.
- The window **remembers its size and position**, and **explains a failed start** in a plain
  message instead of showing an empty window.
- **Keep `uv run household`** (browser tab) as the developer's route.
- **Carry one open item from the trial as a named task**: on every start, the Microsoft
  browser component that draws the window made one encrypted connection to an outside
  address. This change identifies it and switches it off if that is possible; if it is not,
  the choice to accept it or not comes back to the owner before the change is finished.
- Add **checks for the new code** to the automated run on GitHub: Rust formatting, the Rust
  linter, the window program's tests, and tests that start the real window and watch what it
  does.

Out of scope: an installer or a single downloadable file (a later change; the window program
is built on the owner's PC from the project folder and runs from there), automatic updates,
a tray icon, a second window, real feature screens, and any real data.

## Capabilities

### New Capabilities

- `desktop-window`: the window program: how the app starts and stops, one copy at a time, what
  the window may show, what the page inside it may do, and how a failed start is reported.

### Modified Capabilities

- `app-shell`: adds requirements that the engine answers only requests carrying its session's
  key, that the start-up key works once, and that the engine tells the page to load from and
  talk to the engine alone.
- `data-privacy`: adds requirements that answers carrying data are marked "do not store",
  that the window program's own code connects to this PC only, and that the running window
  makes no outside connection (the open item above; recorded as a gap with a date until it
  is settled).
- `project-standards`: the list of automated checks run on every push gains the window
  program's checks.

## Impact

- **New code:** `window/` (the window program: Rust source, its settings, its icon files and
  the command-line tool that builds it), `tools/checks/window.py` with
  `tests/test_window_rules.py` (project-standard checks on the window program's code),
  `tests/test_window_e2e.py` with a stand-in engine under `tests/` (tests that run the real
  window), `tools/window_shortcut.ps1` (creates and removes the Start menu entry),
  `tools/window_watch.ps1` (lists any outside connection the running window makes),
  `rust-toolchain.toml` (pins the Rust version), `docs/desktop-window.md`.
- **Changed files:** `engine/household/api/__init__.py` (session key, "do not store",
  page rules), `engine/household/launcher.py` (takes or makes the key; the developer route
  opens the browser with it), `tests/test_app_shell.py`, `tests/test_privacy.py`,
  `.github/workflows/ci.yml` (a second job for the window program), `.pre-commit-config.yaml`
  (Rust formatting before a commit), `.gitignore` (the window program's build folder),
  `openspec/config.yaml` (a project standard for the window program), `docs/local-api.md`,
  `docs/privacy.md`, `docs/requirements.md`, `docs/feature-docs.toml`,
  `docs/inspection-checklist.md`, `README.md`.
- **Unchanged:** every file under `ui/src/`. The screen does not know whether it is in a
  browser tab or the window.
- **New tools on the owner's PC (already installed during the trial):** Rust (through
  rustup) and Microsoft's C++ Build Tools, which Rust needs on Windows.
- **New packages (all open-source):** from the Rust package registry, Tauri and its two
  official add-ons for "one copy at a time" and "remember the window's place", a small
  package for the Windows feature that stops the engine with the window, and the packages
  those depend on; from npm, Tauri's command-line build tool. Versions are pinned by lock
  files, as for the engine and the screen.
- **External systems:** none by design. The one known exception is the open item above: the
  Microsoft WebView2 component (part of Windows, shared with Edge) contacting a Microsoft
  address on start.
- **Data:** no profile data changes. Two small folders appear in the owner's Windows user
  profile: the browser component's working files, and one file holding the window's last
  size and position. Neither is inside the project folder.
- **Costs measured in the trial:** the window appears about 2.5 seconds after starting; the
  program is 8.8 MB; the app uses about 440 MB of memory in total; a first build takes about
  2 minutes and its build folder about 1.3 GB of disk. The C: drive had 10.6 GB free at the
  end of the trial, which is enough but not generous.
