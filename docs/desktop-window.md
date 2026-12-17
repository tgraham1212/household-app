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
  `window/src-tauri/src/browser.rs` (the switches the browser part is started with),
  `window/src-tauri/src/forms.rs` (the browser part keeps nothing that is typed),
  `window/src-tauri/src/app_folder.rs` (finding the app on disk),
  `window/src-tauri/src/message.rs` (the messages shown when a start fails),
  `window/src-tauri/Cargo.toml` and `window/src-tauri/tauri.conf.json` (settings),
  `window/package.json` (the build commands), `rust-toolchain.toml` (the Rust version),
  `tools/checks/window.py` (the rules below), `tools/window_shortcut.ps1` (the Start menu
  entry), `tools/window_watch.py` (the watch for outside connections),
  `.github/workflows/ci.yml` (the "Window" job)
- **Runs:** on your PC, each time the app is started from the Start menu
- **Tests:** `tests/test_window_rules.py` (the rules and the Start menu entry),
  `tests/test_window_e2e.py` (the real window, with its helpers in `tests/window_tools.py`),
  and the unit tests inside each Rust file (`cargo test`)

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
   |        the browser part is started with its own connections switched off
   |        the engine swaps the key for a session and sends the window on to the screen
   |        before the window is shown: requests are limited to the engine, and the
   |        browser part's memory of what is typed is switched off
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

## The Start menu entry

```powershell
npm --prefix window run shortcut                 # add Household to the Start menu
npm --prefix window run shortcut -- -Desktop     # and put an icon on the desktop
npm --prefix window run shortcut -- -Remove      # take both away again
```

The command runs `tools/window_shortcut.ps1`. The entry is an ordinary Windows shortcut
file named `Household`, in your own Start menu folder
(`%APPDATA%\Microsoft\Windows\Start Menu\Programs\`). It points at the built window
program inside the project folder and carries the house icon (requirement 5.12).

- Nothing is written to the Windows registry and no administrator rights are needed.
- The window program must be built first; without it the command says so and creates
  nothing.
- Run the command again after moving or renaming the project folder, because the
  shortcut holds the full path of the program.
- Removing the entry deletes the shortcut files only. Your profiles and settings stay.
- To pin the app to the taskbar, start it, right-click its taskbar button and choose
  "Pin to taskbar".

`tests/test_window_rules.py` makes the entry in a throwaway folder, reads back where it
points, and removes it again; your real Start menu is not touched by the tests.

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
| The browser part's working files | `%LOCALAPPDATA%\HouseholdApp\EBWebView\` (8 MB after a first start, growing to about 35 MB) | Copies of the screen's own files, the session cookie of the current start, and the browser part's settings. Answers from the engine are marked "do not store" (requirement 2.8), so no figures. Nothing typed into the screens is kept here (requirement 2.12); see "What is typed is not kept" below. |

Both can be deleted while the app is closed; the window makes them again. Deleting the first
makes the window open at its first-start size.

When the setting `HOUSEHOLD_DATA_DIR` is present, the browser part's folder is placed inside
that folder instead (under `window\`). The tests use this, so they never touch your own
folder. The size-and-position file cannot be moved that way; the tests save your copy first
and put it back afterwards.

## What is typed is not kept

A browser remembers what is typed into forms so that it can offer it again. It has two such
memories: **saved passwords**, and **autofill** (earlier values, offered as you type). Both
are files in the browser part's own folder, outside the profile and not encrypted with it.
A recovery key kept there would open every copy of the profile, so the window must keep
neither (requirement 2.12).

**What the browser part did when left alone.** On 2026-12-13 the real window was driven
with the keyboard: a wrong password, a refused reset, an accepted reset and an unlock.
The screens already asked for nothing to be remembered. Afterwards the browser part's
autofill file (`EBWebView\Default\Web Data`) held:

| What was typed | What was kept |
|---|---|
| A recovery key that was refused, and the profile's own recovery key | Both keys, in plain text |
| Each password | Not the text, but a fingerprint of it: a number worked out from the password |
| The profile chosen | Its name |

It kept no saved password and made no offer to save one. The fingerprint matters as much as
the text would: it is quick to work out, so someone holding the file could test guesses
against it far faster than against the profile itself.

**What stops it.** Before the window is shown, the window program switches off both
memories through WebView2's own settings (`window/src-tauri/src/forms.rs`): password
saving (`IsPasswordAutosaveEnabled`) and autofill (`IsGeneralAutofillEnabled`). If the
browser part does not take the settings, the window does not open and a message says why.
With both off, the same keyboard run leaves the autofill file empty.

**How it is checked.**

- `tests/test_window_e2e.py::test_typed_values_are_not_kept` repeats that run on the built
  window with real keystrokes, closes the window, and then (a) searches every file in the
  browser part's folder for each typed value, (b) counts the browser part's own records of
  form values, which also catches fingerprints, and (c) counts its saved passwords. All
  three must be 0. It also watches for a window offering to save the password.
- `tests/test_window_rules.py` checks that the source switches both settings off, in
  `forms.rs` only, and that the window is not shown without them; each is proved on a
  copy broken on purpose.

**Copy and Print on the recovery key screen** were checked in the built window on
2026-12-13 with a throwaway profile. After Copy, the clipboard held the key with the three
marks that keep it out of Windows' clipboard history and off other devices
(`docs/profile-protection.md`). Print opened the browser part's print dialog with the key
in black on white and without the buttons or the tick box.

**Limits.**

- The settings are Microsoft's, and WebView2 updates itself. The test is what would notice
  a change; it runs with the other tests and on GitHub.
- The search looks for each value as plain text. A copy the browser part had scrambled in
  some new way would not be seen by the search; counting its records is the check for that.
- **This covers the window, not a browser tab.** The developer's way in
  (`uv run household`) opens the screen in your everyday browser, which has its own
  memory of forms and is not under the app's control. Open your own profiles in the
  window. The demo profile is fine anywhere.
- Files written by the browser part before this was switched off are not cleaned up by the
  app. No real profile existed then; to be sure, delete `%LOCALAPPDATA%\HouseholdApp\EBWebView\`
  once while the app is closed.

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
- WebView2 ignores that setting when the program starting it has administrator rights.
  On your PC the tests run without them. On GitHub's machines everything has them, so
  there the CI job sets the port the way Microsoft documents for that case, a
  machine-wide Windows setting, and tells the tests the port
  (`HOUSEHOLD_FIXED_DEBUGGING_PORT`). The first two runs on GitHub failed in five tests
  until this was found.
- One test types on the keyboard for real. Windows gives keystrokes to whichever window is
  in front, so the helpers type only while the app's window is in front and fail the test
  otherwise. **Leave the keyboard and mouse alone while the window tests run**, about
  40 seconds for that test. Every value it types is invented. It finds fields and presses
  buttons through the same debugging port, and checks that each field took what was typed.
- The window and its first page must appear within 10 seconds (requirement 5.11), and a run
  on your PC checks exactly that. GitHub's Windows machines are about 2.5 times slower, and in
  December 2026 they began taking just over 10 seconds, so there (`CI=true`) the tests allow
  25 seconds (`OPEN_SECONDS` in `tests/window_tools.py`). The owner agreed this on
  2026-12-17. In some runs no window came even in 25 seconds, so a test that waits in vain
  now says what the program was doing: whether it had ended and with what exit code, the
  windows it had shown or hidden, any message box's words, and the programs it had started,
  with how many of each. On CI it then goes on watching for up to 120 seconds
  (`LATE_SECONDS`) and says whether the window came late, and when, or never came. The test
  fails either way; the extra watch is only to tell a slow start from one that never
  finishes.
- The watch found the cause: on a fresh runner, the first start of the browser part
  (WebView2) loads it from disk, and its window came after 30 seconds; every later start
  came in time. The owner's PC has WebView2 loaded already, as Edge uses it. So on CI the
  tests start the program once, untimed, before the timed tests (`_warm_up` in
  `tests/test_window_e2e.py`), and the timed tests measure a start like the owner's.
- With the start that quick, one test read the page's title before the page had set it, and
  the browser part reports the address as the title until then. A page counts as shown only
  once it has set its own title. A page that never loads now also reports how fast the
  engine answers the same address when asked directly, to tell a slow engine from a stuck
  browser part.

### On GitHub

The "Window" job of `.github/workflows/ci.yml` runs on one of GitHub's Windows machines for
every push and pull request, beside the "Checks" and "Secret scan" jobs. A pull request is
merged only when all three are green. The job:

1. installs the Rust version named in `rust-toolchain.toml`, and keeps Rust's build files
   from one run to the next;
2. checks the window code's layout (`cargo fmt --check`), lints it with warnings as errors
   (`cargo clippy`), and runs its unit tests (`cargo test`);
3. builds the screen and then the window program;
4. sets the machine's screen to 1920 by 1080, because GitHub's machines start at 1024 by
   768, which is smaller than the window's smallest size;
5. runs `tests/test_window_rules.py` and `tests/test_window_e2e.py` with
   `HOUSEHOLD_REQUIRE_WINDOW=1`: the real window opens on GitHub's machine too, WebView2
   included, and the two watched starts must show no connection to another computer.

Measured on pull request 5 (2026-12-12):

| | Time |
|---|---|
| "Window", first run (nothing kept from an earlier run) | 16 min 12 s |
| "Window", later runs (Rust's build files kept) | 7 min 10 s to 8 min 53 s (five runs) |
| "Checks", which runs beside it | 2 min 5 s to 2 min 34 s (seven runs) |
| What a pull request waits for in total | As long as its slowest job: 7 to 9 minutes, or about 16 on a first run |

Before this change a pull request waited about 2 minutes, for "Checks" alone.

Where the time goes on a later run: about 3 and a half minutes for the 33 window tests (the
two watched starts alone take 2 and a half minutes), under 2 minutes to build the window
program, and the rest to fetch tools and packages. A first run builds
every Rust package from nothing, which took 6 and a half minutes for the build and nearly 3
for the lint. Rust's build files are kept under a name made from the Rust version and
`Cargo.lock`, so the run after either of them changes is a first run again. GitHub also
drops kept files that no run has used for 7 days.

GitHub's machine can show a window, so the real-window tests run there in full and none is
skipped. Getting them green took three corrections, none of them to the window program:

- The screen size, as in step 4.
- The debugging port the tests read the page through, described under "How the real window
  is tested" above.
- A mistake in the tests' own tools. Windows hands the number of a finished program to a
  new one, and still shows the old number as the parent of whatever the finished program
  had started. On one run a helper of the window was given a number that a start-up
  program of the machine had once held, and the tools took most of the machine for
  programs the window had started. They now count a program only if it began after the
  one it is listed under (`started_by` in `tests/window_tools.py`). The tools only ever end
  the program they started themselves, and the mistake could fail a test wrongly but not
  pass one.

### A limit the tests show

Any program that starts the window program can hand the browser part
switches in the same way, a debugging port among them, and so could read what the window
shows. That takes a program already running under your Windows account, which can read your
profile files directly. The window does not defend against such a program, and neither does
any other part of the app.

## Connections to other computers

The app has no need to contact any other computer, and requirement 2.10 says the running
window opens no connection to one. The window program's own code cannot (the rules below).
The browser part is another matter: WebView2 is a full browser made by Microsoft, and left
to itself it contacts Microsoft whenever it starts. This section records what it was found
to do, how each connection was stopped, and what is still not known.

### What the browser part did on its own

Found on 2026-12-12 with WebView2 version 158.0.4370.61, by watching the window program
before any switch was added. Over 5 starts that shared one folder, each watched for 75
seconds, it made 12 connections to other computers, of three kinds:

| When | Made by | To | What it is | What it carries |
|---|---|---|---|---|
| About 1 second after a first-ever start, and after some later starts (3 of 5) | The browser part's network program | `config.edge.skype.com` | Microsoft Edge's configuration service. The browser part fetches settings that Microsoft can change from afar. | The browser part's version, the Windows version, the kind of PC (desktop, 64-bit), an identifier made for this copy of the browser part's files, and its install date. The field for a user was empty. Nothing of the app's. |
| 3 to 4 seconds after every everyday start (4 of 4) | The browser part's main program | Microsoft's servers for Outlook and Office (addresses beginning 52.96, 52.97, 40.97, 40.99 and 40.104) | Microsoft's sign-in library, `oneauth.dll`, which the main program loads at that moment. | Not known. The connection is encrypted and is not made through the browser's ordinary network code, so the browser's own log does not show it. |
| 61 seconds after every start (5 of 5) | The browser part's network program | `edge.microsoft.com/componentupdater` | Microsoft Edge's component updater, asking whether the browser's built-in lists have newer versions. | A list of those built-in parts and their versions. |

A first-ever start is one where the browser part's folder does not exist yet. An everyday
start is any later one, provided the start before it ran for more than about 10 seconds; by
then the browser part has saved the state that makes the next start load the sign-in
library. That is why the exploratory trial saw the second kind of connection at 7 starts of
7, and why short test starts did not show it.

The browser part also searched the local network for a proxy (a look-up of the name `wpad`)
and opened sockets for name look-ups.

**How each was named.** The first and third are named in full by the browser part's own
network log (`--net-log` in the watch tool). The second is not in that log. It was tied to
the sign-in library three ways: the servers at those addresses present a certificate for
`outlook.com`, `*.office.com` and `substrate.office.com`; those names resolve to the same
group of addresses; and `oneauth.dll` is loaded in the main program at exactly the starts
that make the connection, and absent at those that do not. The browser part's folder held no
account name afterwards: the sign-in fields in its settings were empty.

**What is not known.** Which of those Microsoft site names the sign-in library asked for,
and what it sent. Finding out would need Windows' network tracing, which needs administrator
rights. It was not pursued, because the connection is stopped and the test below keeps
watch for it.

### What stops them

The window program starts the browser part with five switches
(`window/src-tauri/src/browser.rs`):

| Switch | What it stops |
|---|---|
| `--disable-features=...,msOneAuthWAM,msForceOneAuthWAM` | The sign-in library is not loaded, so its connection is not made. Both features must be off; either one alone leaves it on. The first three features in the list are the ones Tauri switches off by default (the small menu Edge shows over selected text, in pages and in PDFs, and Microsoft's SmartScreen check of pages), repeated because giving any switch replaces Tauri's defaults. |
| `--disable-background-networking` | The request to the configuration service. |
| `--disable-component-update` | The component updater. |
| `--no-proxy-server` | The search of the local network for a proxy. |
| `--host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"` | Everything else that goes through the browser's network code: no site name can be turned into an address, so nothing can be reached by name. The engine is reached by its number. |

With them, the watch shows **0 connections to other computers** over 5 starts of 75
seconds on one folder, and the browser part's own network log names no address but the
engine's.

One line of that log needs a word. At each start the browser part asks Windows whether
an address of Microsoft's on the newer kind of internet address (IPv6) could be reached.
It does this by preparing a socket of the kind used for single messages, which sends
nothing; on this PC Windows answered "unreachable". The watch shows nothing for it.

### What was tried

Each attempt was judged by the watch. An attempt that still showed a connection within its
first 3 starts was stopped there; the one that worked was then watched over 5 full starts.

| Attempt | Watched | Outside connections | What it showed |
|---|---|---|---|
| Nothing changed, a new folder for every start | 5 starts of 60 s | 5 | The configuration service at every start. The sign-in library does not show, because no start is an everyday start. |
| Nothing changed, one folder | 5 starts of 75 s | 12 | All three kinds, as in the table above. |
| The browser part's private mode | 3 starts of 16 s | 3 | No effect: the configuration service at start 1, the sign-in library at starts 2 and 3. Not kept. |
| Feature `msImplicitSignin` off | 3 starts of 12 s | 3 | No effect. |
| `--allow-browser-signin=false` | 3 starts of 12 s | 3 | No effect. |
| Eight sign-in features off, `msOneAuthWAM` among them | 3 starts of 12 s | 3 | No effect. |
| Feature `msLazyLoadOneAuthInWebView` on, with and without `msLoadOneAuthInBackground` off | 3 starts of 16 s, twice | 3 and 3 | No effect: the library still loads. |
| `msOneAuthWAM` off alone; `msOneAuthWAMOnWCOS` off alone; `msForceOneAuthWAM` off alone | 3 starts of 16 s each | 3, 4, 3 | No effect. |
| `msOneAuthWAM` and `msOneAuthWAMOnWCOS` off; `msOneAuthWAMOnWCOS` and `msForceOneAuthWAM` off | 3 starts of 16 s each | 3 and 3 | No effect. |
| `msOneAuthWAM` and `msForceOneAuthWAM` off: once as a pair, twice with `msOneAuthWAMOnWCOS` off as well | 3 starts of 16 s, three times | 1, 1 and 1 | **The sign-in library is not loaded and its connection is gone.** The one left each time is the configuration service at start 1. |
| `--disable-background-networking` | 3 starts of 12 s | 2 | The configuration service is gone. The sign-in library is not affected. |
| `--host-resolver-rules` as above | 2 starts of 30 s, new folders | 0 | The configuration service is gone. |
| `--no-proxy-server` | 2 starts of 30 s, new folders | 2 | The configuration service still connects; this switch is for the proxy search. |
| A request from outside the program to switch the sign-in features back on (through the setting the tests use for extra switches) | 3 starts of 20 s, twice | 0 and 0 | The built-in switches held. |
| All five switches, built into the window program | 5 starts of 75 s, one folder | **0** | None, and no sockets for single messages either. |

### What the switches cost

- **Microsoft can no longer adjust this copy of the browser part from afar.** The
  configuration service is also how Microsoft switches off a faulty feature quickly. The
  window shows only the engine's own pages, so the risk that matters is small. Updates to
  WebView2 itself are not affected: Windows installs those through its own update service,
  which the app neither starts nor stops.
- **The browser's built-in lists are not refreshed** by this copy. They serve browsing the
  web, which the window cannot do.
- **Nothing in the window can sign in to a Microsoft account**, and no site name works in
  it. The app uses neither.

### Limits

- **The switches are not promised by Microsoft.** Its documentation says browser switches
  may be removed or changed at any time, and the feature names are internal ones. WebView2
  updates itself, so a later version could rename a switch or add a connection. That is
  what the test is for: it would fail. After an update of WebView2, a run of the tests or
  of the watch shows where things stand.
- **The watch sees what the window program starts**, for as long as it watches. It does
  not see Windows services that those programs might ask to do something, and it does not
  see what happens after it stops watching. One everyday start was watched for 10 minutes
  (2026-12-12): 0 connections.
- **A connection shorter than a twentieth of a second can be missed.** The watch asks
  Windows for the list of open connections about 20 times a second. Encrypted connections
  last far longer than that.
- **Single messages (UDP) are listed, not judged.** Windows records which program opened a
  socket for them but not where the messages went. With the switches in place the watch
  lists none.

### The watch tool

```powershell
uv run python -m tools.window_watch                   # 5 starts of 60 seconds on one folder
uv run python -m tools.window_watch --seconds 75      # watch each start for longer
uv run python -m tools.window_watch --fresh-folder    # a new folder for every start
```

It starts the built window program on the demo profile in a throwaway folder, lists every
connection to another computer with the program that made it and the moment, and ends with
a non-zero code when there was one. Close the app first. Two options help when it finds
something: `--net-log FILE` has the browser part write its own network log, which names
sites in full, and `--browser-arguments="..."` adds switches for one run.

The same watch is the automated test of requirement 2.10,
`tests/test_window_e2e.py::test_running_window_makes_no_outside_connection`: a first-ever
start and then an everyday start, each watched for 75 seconds. It is the slowest test in
the project, two and a half minutes. It was also run once against a copy of the program
with the switches taken out (2026-12-12): it failed, naming the configuration service 1.0
second after the start and the updater at 61.1 seconds.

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
| The browser part's memory of forms is off | `window/src-tauri/src/forms.rs` sets password saving and autofill to off, nothing else in the source sets either, and `main.rs` calls it before the window is shown. | 2.12 |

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
  requirement (2.10), covered under "Connections to other computers" above.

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
above. The table of rules must match what `tools/checks/window.py` checks, and the table
of switches must match `window/src-tauri/src/browser.rs`.
