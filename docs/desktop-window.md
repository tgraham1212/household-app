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
  `window/src-tauri/src/app_folder.rs` (finding the app on disk),
  `window/src-tauri/src/message.rs` (the messages shown when a start fails),
  `window/src-tauri/Cargo.toml` and `window/src-tauri/tauri.conf.json` (settings),
  `window/package.json` (the build commands), `rust-toolchain.toml` (the Rust version),
  `tools/checks/window.py` (the rules below)
- **Runs:** on your PC, each time the app is started from the Start menu
- **Tests:** `tests/test_window_rules.py` (the rules), and the unit tests inside each Rust
  file (`cargo test`)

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
