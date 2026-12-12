# The Desktop Window

The app opens in a window of its own, started from the Start menu, with no browser tab and
no terminal. A small Windows program, **the window program**, does that: it starts the
engine, waits until the engine answers, and shows the screen the engine serves. It is built
with Tauri, a toolkit for desktop programs written in the Rust language, and it shows pages
with WebView2, the browser part that comes with Windows.

The window program is deliberately thin. It holds no figures and no screen code, and the
page inside the window can use nothing on the PC but the engine's local API
(`docs/local-api.md`).

- **Code:** `window/src-tauri/src/main.rs` (the start-up sequence and the window),
  `window/src-tauri/src/engine.rs` (starting, waiting for and stopping the engine),
  `window/src-tauri/src/address.rs` (which addresses the window may show),
  `window/src-tauri/src/requests.rs` (which requests the browser part may make),
  `window/src-tauri/src/app_folder.rs` (finding the app on disk),
  `window/src-tauri/src/message.rs` (the messages shown when a start fails),
  `window/src-tauri/Cargo.toml` and `window/src-tauri/tauri.conf.json` (settings),
  `window/package.json` (the build commands), `rust-toolchain.toml` (the Rust version),
  `tools/checks/window.py` (the rules below)
- **Runs:** on your PC, each time the app is started from the Start menu
- **Tests:** `tests/test_window_rules.py` (the rules), `tests/test_window_e2e.py` (the real
  window, with its helpers in `tests/window_tools.py`), and the unit tests inside each Rust
  file (`cargo test`)

## What happens at a start

```
 Household.exe
   |
   |  1. Another copy running?  --yes-->  ask it to come forward; end
   |  2. Join a Windows "job" set to end all its members when the job closes
   |  3. Find the app folder; check the engine's Python and the built screen exist
   |  4. Ask Windows for a free port on 127.0.0.1
   |  5. Make a start-up key: 32 random bytes from Windows
   |  6. Start the engine on that port, with no console window
   |        (the key is passed in the environment, not on the command line)
   |  7. Wait until the engine accepts a connection (limit 15 seconds)
   |  8. Open the window on  http://127.0.0.1:PORT/enter?key=KEY
   |        the engine swaps the key for a session and sends the window on to the screen
   |  9. Watch the engine; if it stops, say so and end
   v
 window closed, crash, or Task Manager  ->  the job closes  ->  Windows ends the engine
                                                                and the browser part
```

- **Finding the app folder.** The window program looks in the folder it sits in, then in
  each folder above, for the first one holding `pyproject.toml` and `openspec/`. No path is
  stored inside the program, so moving the project folder only means making the Start menu
  entry again.
- **The port.** A new one is chosen by Windows at each start, so the app never collides with
  another program, and the address of one start is useless at the next.
- **The key.** Other programs on the PC can read the command line of a running program, but
  not its environment. The key and what the engine does with it are described in
  `docs/local-api.md`.
- **Stopping.** The job is a feature of Windows itself: when the window program ends, for
  any reason, Windows ends every program in the job. Nothing depends on the window program
  getting the chance to tidy up (requirement 5.13). The engine is ended abruptly, which is
  safe for its database (SQLite) because the engine only makes short writes.

On this PC the window is up, showing the screen, 1 to 3 seconds after the start. The app
uses about 415 MB of memory in total: about 27 MB for the window program, the rest for the
engine and the browser part.

## What the window allows

The page inside the window is the app's own screen. The window program still treats it as
something to be fenced in, so that a fault in the screen's code, or in one of the packages
the screen is built from, cannot reach your PC or send figures anywhere.

| The page asks to... | What happens | How | Requirement |
|---|---|---|---|
| Use a function of the PC (change the window, read a file, start a program) | Refused: "not allowed". | The window program offers pages no functions and holds no permission files. Tauri refuses a page that has no permission. | 5.16 |
| Go to another address | The window stays on the engine's page. | A navigation rule allows this start's engine address (`http://127.0.0.1:PORT/...`) and refuses everything else. | 5.15 |
| Fetch anything from another address: a page, a picture, data | The request is answered "403 Refused" by the window program and is never sent. | A filter in front of every request the browser part makes for a page. | 5.15 |
| Open a new window | No window opens. | A new-window rule refuses every request. | 5.15 |
| Open the browser's developer tools | They are not there. | The program is built in its release form, without the `devtools` feature. | 5.16 |

"Another address" includes other programs on this PC (another port, or the name
`localhost`), the addresses Tauri keeps for its own use, and everything outside the PC.

**Why there are two rules for addresses.** The navigation rule alone keeps the window from
*showing* another page, but the browser part may already have sent the request by the time
the rule refuses it. Microsoft's documentation says so, and the first test run showed it:
the window stayed put while the request, session cookie included, reached its target. A
script in the page could have used that to send figures out, one refused navigation at a
time. The request filter stops the request itself. If the filter cannot be put in place at
a start, the window program shows a message and ends, so the window never runs without it.

**How this is tested.** `tests/test_window_e2e.py` starts the real window program on a
stand-in engine (`tests/window_probe/standin.py`) that serves one page,
`tests/window_probe/probe.html`. The page tries ten functions of the PC, asks four other
addresses for a page, a picture and data, and asks for a new window twice. The stand-in
listens on two of those addresses and writes down anything that arrives. The tests pass when
every call is refused, the window is still on the engine's page, no window was added, and
nothing arrived. Every address the page tries is on this PC or cannot exist, so the tests
send nothing out.

Each test was also run against a copy of the program with one protection taken away
(2026-12-12):

| Taken away | Result |
|---|---|
| The navigation rule | The page left the engine's page; the test failed. |
| The request filter | The window stayed, but 2 requests arrived elsewhere; the test failed. |
| A permission file added | The page changed the window's title and read the app version; the test and the rule check both failed, the check naming the file. |
| The new-window rule | No window opened and the test passed: Tauri refuses new windows by default when a program gives no rule. The rule is kept so that the behaviour is the program's own choice and does not rest on a default. |

## One copy at a time

Starting the app while it is already open does not start a second one. The second copy
tells the first, and ends within a moment; the first brings its window back up from the
taskbar and to the front (requirement 5.14). This is per Windows user, and it is why the
real-window tests refuse to run while the app is open.

## The window's size and position

- At a first start the window's content area is 1280 by 800 pixels.
- It cannot be dragged smaller than 1100 by 700 pixels.
- When it is closed, its size and position are remembered, and the next start opens it
  there (requirement 5.17). The window is kept hidden until it has been placed, so it does
  not appear in one spot and jump to another.
- A remembered position that is no longer on any attached screen (a second screen that has
  been unplugged, say) is not used: the window keeps its remembered size and opens on a
  screen that is there. Checked on 2026-12-12 and kept as a test.
- To go back to the first-start size and position, close the app and delete
  `%APPDATA%\HouseholdApp\.window-state.json`.

## When a start fails

The window program never leaves you with an empty or frozen window. When it cannot do its
job it shows a standard Windows message, titled Household, and ends when the message is
closed (requirement 5.18). Nothing it started is left running.

| The message begins | What it means | What to do |
|---|---|---|
| "Household could not find its app folder." | The program is not inside the project folder. It was moved or copied out, or the project folder was renamed while a Start menu entry still points at the old place. | In the project folder, run `npm --prefix window run build`, then `npm --prefix window run shortcut`. |
| "Household could not find the engine's Python." | The engine's packages are not installed in the project folder. | In the project folder, run `uv sync`. |
| "Household could not find its screen." | The screen has not been built. | In the project folder, run `npm --prefix ui run build`. |
| "The Household engine did not start." | The engine was started and either stopped at once or had not answered after 15 seconds. The message quotes the engine's own last words (up to 20 lines), which name the cause. | Read the quoted lines. Starting the engine by hand shows the same error with more room: `uv run household`. |
| "The Household engine has stopped, so this window has nothing more to show." | The engine ended while the window was open. | Close the message and start Household again. If it keeps happening, start with `uv run household` and read what it prints. |
| "Household could not start." | Anything else: Windows refused something the program needs, such as a free port or the window itself. The detail Windows gave is quoted. | Start Household again. If the message returns, the quoted detail says what Windows refused. |

## Where the window keeps its files

| What | Where | Holds |
|---|---|---|
| The window's size and position | `%APPDATA%\HouseholdApp\.window-state.json` | Ten numbers and yes/no values. No figures. |
| The browser part's working files | `%LOCALAPPDATA%\HouseholdApp\EBWebView\` (8 MB after a first start, growing to about 35 MB) | Copies of the screen's own files, the session cookie of the current start, and the browser part's settings. Answers from the engine are marked "do not store" (requirement 2.8), so no figures. |

Both can be deleted while the app is closed; the window makes them again. Deleting the first
makes the window open at its first-start size.

When the setting `HOUSEHOLD_DATA_DIR` is present, the browser part's folder is placed inside
that folder instead (under `window\`). The tests use this, so they never touch your own
folder. The size-and-position file cannot be moved that way; the tests save your copy first
and put it back afterwards.

## How the real window is tested

`tests/test_window_e2e.py` starts the built program for real: a window opens on the screen
for a few seconds per test. Each test uses a throwaway data folder. `tests/window_tools.py`
holds the helpers, which ask Windows directly which programs the window program started,
what they are listening on, and where its window is.

- The tests are **skipped, with the reason shown** (`uv run pytest -rs`), when the program
  has not been built or when the app is open. They cannot run beside an open copy, because a
  second copy hands over to the first. On GitHub the setting `HOUSEHOLD_REQUIRE_WINDOW=1`
  turns the skip into a failure, so the checks there cannot pass without them.
- To see which page the window has loaded, the tests switch on the browser part's own
  debugging port for their starts, through the setting WebView2 reads for extra switches
  (`WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS`).

**A limit this shows.** Any program that starts the window program can hand the browser part
switches in the same way, a debugging port among them, and so could read what the window
shows. That takes a program already running under your Windows account, which can read your
profile files directly. The window does not defend against such a program, and neither does
any other part of the app.

## Building it

The window program is built on your PC from the files in `window/`. It needs Rust and
Microsoft's C++ Build Tools, both listed in `README.md`.

```powershell
npm --prefix window ci                   # once: install Tauri's build tool
npm --prefix window run build            # build the window program (about 2 minutes the first time)
```

The result is `window/src-tauri/target/release/Household.exe`, about 9 MB. Build it again
after any update to the files in `window/`. An update to the engine or the screen needs no
rebuild of the window program, because it loads both when it starts.

The build keeps its working files in `window/src-tauri/target/`, which grows to 2 GB or
more and is never sent to GitHub. To get the space back:

```powershell
cargo clean --manifest-path window/src-tauri/Cargo.toml
```

Always build with the command above, not with a plain `cargo build`. Tauri's build tool
makes the release form of the program, in which the browser part's developer tools are
switched off.

The house icon comes from the same drawing as the screen's own icon
(`ui/public/favicon.svg`). After changing that drawing, run `npm --prefix window run icon`
and build again.

## The rules it is held to

Each rule is checked by `tools/checks/window.py` on every test run, on the real program and
on a copy broken on purpose (`tests/test_window_rules.py`).

| Rule | What the check looks for | Requirement |
|---|---|---|
| The page is granted nothing | No permission files (`capabilities/`, `permissions/`), no function that pages can call, no setting that hands pages Tauri's script or a remote permission, no window listed in the settings, and the developer-tools feature left off. | 5.16 |
| Only listed packages are asked for | The packages named in `window/src-tauri/Cargo.toml` and `window/package.json` match a written list inside the check. | 2.9 |
| No networking library is built in | `window/packages.txt`, the list of every package built into the Windows program, holds no web client or server, no encryption layer (TLS), no site-name look-up, and no Tauri add-on beyond the two the program uses. | 2.9 |
| No outside address is named | The program's source and settings name no address but `127.0.0.1`. | 2.9 |
| Socket code lives in one file | Only `window/src-tauri/src/engine.rs` opens a connection, and only to this PC: once to ask Windows for a free port, and then to see whether the engine is answering. | 2.9 |

### Limits of these rules

- **They are text checks.** They catch the ordinary way of doing each thing, not a
  determined effort to hide it.
- **Tauri brings its own plain socket code.** Three of the packages built in (`tokio`, `mio`
  and `socket2`) can open network connections, because Tauri's own machinery is built on
  them. They cannot speak to a web service on their own, with no web client and no
  encryption layer beside them, and the source rule keeps the program's own code from
  using them.
- **The rules cover the window program's own code, not WebView2.** WebView2 is a full
  browser made by Microsoft and decides for itself what it connects to. That is a separate
  requirement (2.10).

## The list of built-in packages

Rust records every package a project could ever need in `window/src-tauri/Cargo.lock`. That
file also names packages that are only built on other systems; an HTTP library used on
Linux is one. So the lock file alone cannot say what is inside the Windows program. Rust's
build tool can, and its answer is kept in `window/packages.txt` (about 250 packages), which
the rules above read.

The list carries a fingerprint of the lock file. When the lock file changes, the check
fails until the list is made again:

```powershell
uv run python -m tools.checks.window --write
```

Wherever Rust is installed, a test also asks the build tool afresh and compares its answer
with the committed list, so the list cannot be edited by hand unnoticed.

## Adding a package

1. Ask whether it is needed at all. Every package is code from someone else running on
   your PC.
2. Add it to `window/src-tauri/Cargo.toml`, and to the written list `DIRECT_PACKAGES` in
   `tools/checks/window.py` in the same commit, with the reason in the commit message.
3. Build, then make the package list again with the command above.
4. Run `uv run pytest tests/test_window_rules.py`. If it names a package that can contact
   other computers, the package is not suitable for the window program.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The table of rules must match what `tools/checks/window.py` checks.
