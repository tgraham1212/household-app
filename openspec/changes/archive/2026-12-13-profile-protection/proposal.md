# Proposal

## Why

A profile is an ordinary database file today. Anyone who can start the app sees every figure
in it, anyone who copies the file can read it with free tools, and there is no backup. The
project's own rule is that no real data is imported until this is fixed, so this change is
the gate in front of every feature that reads a real account.

The owner's aims, as stated in the explore stage: "some sign-in feature so that not just
anybody can sign into the app", a way to "overwrite that in an admin sort of way if need
be", records that are not "easily cracked into", and a profile that can be moved to another
PC later. The approach was settled with the owner in explore and proven with a throwaway
trial on the owner's PC, so this change builds what was chosen.

## What Changes

- **Profile files are encrypted.** Each profile becomes one encrypted file. Without the
  password or the recovery key, a copy of the file is unreadable. A file that has been
  altered, even by one bit, is refused with a message instead of being opened.
- **Sign-in.** The app opens on a sign-in screen: choose a profile, type its password. Each
  profile has its own password of at least 12 characters, with no other rules. The engine
  checks the password, so the screen cannot be bypassed by asking the engine directly.
- **Wrong passwords meet a growing wait**, 2 seconds doubling up to 1 minute. There is no
  lockout: the right password always works once the wait is over.
- **Two ways back in if the password is forgotten:**
  - a **recovery key**, shown once when the profile is created (8 groups of 4 characters),
    which works on any PC and on any backup;
  - a reset through the owner's **Windows account**, on this PC only, after Windows itself
    has asked for the account's password, PIN or Windows Hello.
- **The app locks with the PC.** When Windows is locked or the PC goes to sleep, the engine
  closes the profile and the screen shows "locked" until the password is typed again. A
  **Lock** control in the header does the same on request. The app has no idle timer of its
  own; it follows Windows.
- **Backups.** Before any operation that rewrites a profile in bulk, the app keeps a safety
  copy on this PC (the last 10). At sign-in it also copies the profile to a backup folder,
  which the owner will set to the D: drive (the last 30). A profile is restored from any
  copy with one command, after the copy has been proven to open. Copies are the same
  encrypted file, so a backup is as safe to keep as the profile itself.
- **Moving to another PC** is copying the file there. It opens with its password.
- **Saving is all or nothing.** The file on disk is always either the complete earlier
  version or the complete new one, and two running copies of the app cannot both hold the
  same profile.
- **Five new screens**, in the centred layout the owner chose from the mock-ups: sign in,
  new profile, recovery key, locked, and reset password. They carry no explanatory panels;
  hints appear only where a rule must be met.
- **The demo profile gets a published password** (`household-demo`), since its data is
  invented. A developer switch opens it without typing.
- **BREAKING:** profile files change from `name.db` to `name.household`. The only profile
  that exists is the invented demo, which is rebuilt. `PUT /api/profiles/open` now needs a
  password, creating a profile needs one too, and the `household profile open` command is
  removed, because choosing a profile now happens at sign-in.

Three things could not be settled by the trial. Each is a named task that ends either in a
working, tested answer or in a choice put to the owner before the change is finished:

1. **How Windows confirms the person** for the Windows-account reset. Without that
   confirmation, anyone sitting at the unlocked PC could reset the password from the
   sign-in screen, which would make the sign-in meaningless for that case.
2. **Whether the window's browser part writes typed values to disk** (the recovery key
   typed into the reset screen is the one that matters), and switching that off.
3. **Whether the engine reliably hears that the PC was locked or put to sleep** when it is
   started by the window program.

Out of scope: reaching the app from other devices (a later change, as agreed), a restore
screen (restore is a command), an idle timer, password rules beyond length, protection
against theft or fire for the backups (D: is in the same case as C:; the privacy document
will say so), turning on Windows drive encryption (recommended in the documents, not
required), and any import of real data.

## Capabilities

### New Capabilities

- `profile-protection`: who may open a profile and how: encryption of the file, sign-in,
  the wait after wrong passwords, the recovery key, the Windows-account reset, and locking.
- `profile-backup`: keeping a profile recoverable: all-or-nothing saving, one running copy
  per profile, safety copies, backup copies, restoring, and opening on another PC.

### Modified Capabilities

- `needs`: adds two top-level needs, "profiles open for the owner only" and "profile data
  can be recovered", which the new requirements trace to.
- `profiles`: a profile's one file is now named `name.household`.
- `data-privacy`: the new file type joins the list ignored by version control; the backup
  folder must be outside the project folder; the window's browser part keeps nothing that
  was typed into the app.
- `app-shell`: the engine's status also says whether a profile is locked.
- `visual-style`: the screens shown while no profile is open share one layout, and the
  outlines of fields and buttons meet a contrast rule.

## Impact

- **New code:** `engine/household/protection/` (the file format, the three locks, saving,
  the wait, the open profile held in memory, and the Windows pieces: lock and sleep notices,
  the one-copy guard, the clipboard, the Windows confirmation), `engine/household/backup.py`,
  `tools/checks/protection.py` (a project-standard check that engine code never opens a
  database file directly), new tests, five screens and seven small components under
  `ui/src/`, `docs/profile-protection.md` and `docs/backups.md`.
- **Changed files:** `engine/household/profiles.py`, `storage/__init__.py`, `demo.py`,
  `launcher.py`, `api/__init__.py`, `ui/src/App.tsx`, `ui/src/api/client.ts`,
  `ui/src/components/AppHeader.tsx`, `ui/src/tokens/tokens.ts`, one Rust file in `window/`
  (the browser part's settings), `tools/checks/window.py`, `.gitignore`, `pyproject.toml`,
  `openspec/config.yaml`, and the documents for profiles, privacy, the local API, the style
  guide, the window, requirements, the inspection checklist and the README.
- **New packages (open-source, pinned by the lock file):** `cryptography` (AES-256-GCM and
  key derivation; the Python Cryptographic Authority's library) and `argon2-cffi` (the
  password-hashing function Argon2id). Both have ready-built Windows versions for the
  project's Python. No new Rust or npm packages are expected.
- **Local API:** `PUT /api/profiles/open` takes a password; new requests to lock, to reset a
  password, and to copy and dismiss a newly issued recovery key; `POST /api/profiles` takes
  a password and answers with the recovery key; `/api/status` gains the locked state and
  the backup state. Every request that changes something stays under `/api/profiles`, so
  the read-only rule (requirement 5.3) is unchanged.
- **Data:** profile files change form (see BREAKING). New folders appear under
  `%APPDATA%\HouseholdApp\` for safety copies, and under the backup folder the owner sets.
  One entry per profile appears in Windows Credential Manager, for the Windows-account
  reset. Nothing new is stored inside the project folder.
- **External systems:** none. Nothing in this change contacts another computer.
- **Costs measured in the trial:** signing in takes about a quarter of a second, almost all
  of it the deliberate cost of checking the password; a save takes 33 milliseconds for a
  profile of 300,000 transactions (a 20 MB file); the whole profile is held in memory while
  it is open, which is 20 MB at that size.
