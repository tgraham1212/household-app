# Design

## Context

See proposal.md for motivation. Facts found in the project and in the trial that shape the
approach:

- Every profile is opened in one place, `storage.open_profile(path)` in
  `engine/household/storage/__init__.py`, which connects SQLite to a file and applies the
  numbered layout upgrades. Its own comment reserves that place for encryption.
- `ProfileStore` (`engine/household/profiles.py`) lists `*.db` files, creates them, and opens
  the file afresh for every request. Which profile is "open" is one line in
  `settings.json`; nothing is held in memory and nothing asks who is asking.
- The local API (`engine/household/api/__init__.py`) already answers only the window it was
  started for (the session key, requirements 5.8 and 5.9). That says *which program* may
  ask. This change adds *which person*.
- `tests/test_app_shell.py::test_changing_routes_are_local_only` reads the request table in
  `docs/local-api.md` and requires every request that changes something to sit under
  `/api/profiles`, `/api/categories` or `/api/settings` (requirement 5.3).
- Secrets go through `engine/household/secrets.py` to Windows Credential Manager
  (requirement 2.5).
- The window program ends the engine abruptly when the window closes (a Windows job
  object). The engine gets no chance to tidy up, so nothing may depend on a clean exit.
- The style guide has no form controls yet: no field, button, checkbox or message
  component, and no colour for a control's outline that has been checked for contrast.
- The owner's PC: Windows 11 Home; the C: drive is not encrypted; D: is a second disk in
  the same case; Windows is set never to lock or sleep by itself at present.

The trial (a throwaway script in a scratch folder, since deleted; the project was untouched)
measured, on the owner's PC:

| Checked | Result |
|---|---|
| Argon2id, 256 MiB of memory, 3 passes, 4 lanes | 235 ms per password (measured again inside the project in task 1.2: 276 to 362 ms over five runs, with one run of 625 ms) |
| Argon2id, 19 MiB, 2 passes, 1 lane | 29 ms |
| Sign-in (check, decrypt, load) on the demo profile | 39 to 47 ms plus the password cost |
| A wrong password; one changed bit in the data, in either lock, in the header | each noticed and refused |
| Reset with the recovery key, file rewritten | 42 ms |
| A plain file copy taken in the middle of a change | opens; holds the last complete version |
| Saving while another program holds the file open | Windows refuses ("Access is denied"); the old file still opens; a temporary file is left; trying again after release works |
| 300,000 transactions | 19.6 MB file and memory; save 33 ms; decrypt 9 ms; load 4 ms |

Not covered by the trial, and therefore named tasks here: the real Credential Manager lock
(a stand-in secret was used), a file made on one PC opening on another, hearing that the PC
was locked or put to sleep, any Windows prompt, and anything in the real window.

## Goals / Non-Goals

**Goals:**

- A copy of a profile file, or of a backup, tells its holder nothing without the password
  or the recovery key, and guessing the password is slow even with the file in hand.
- Nobody gets a figure out of the running app without the password, whichever way they ask.
- The owner can always get back in: a forgotten password has two remedies, and a damaged or
  lost file has copies.
- The pieces written for this change are small, separate, and each has tests that can fail.
- The owner sees the methods a professional team would use for this: a documented file
  format with a version number, a stated list of what is and is not defended against, a
  test file that pins the format, and a restore that is practised, not assumed.

**Non-Goals:**

- Defence against a program already running as the owner with bad intent, or against
  someone with administrator rights on the PC. Such a program can read the engine's memory
  while a profile is open. The same boundary was drawn in the desktop-window change.
- Wiping secrets from memory. Python cannot promise it. Locking drops the app's hold on the
  key and the data; it does not scrub the memory they were in.
- Protecting the backups from theft or fire. D: is in the same case as C:. A copy kept
  somewhere else is the owner's to arrange; the backup folder is one setting and can point
  anywhere.
- Encrypting the whole C: drive. It is recommended in the documents because it also covers
  Windows' own scratch files, and it is the owner's to switch on.
- Changing a profile's key. A reset replaces the password's lock; the key under it stays
  for the life of the profile. A copy made before a reset still opens with the password it
  had then.
- A screen for restoring, a screen for changing a known password (the reset screen does
  it), password rules beyond length, an idle timer, and reaching the app from other devices.

## Decisions

### 1. What is defended, and by what

| Someone who... | Is stopped by |
|---|---|
| copies a profile file or a backup (from D:, a USB stick, a cloud folder it was put in by mistake) | Encryption (Decision 2) and the cost of each guess (Decision 3) |
| sits down at the PC while Windows is unlocked and starts the app | Sign-in (Decision 6), the wait (Decision 7), and Windows' own prompt before a Windows-account reset (Decision 9) |
| finds the PC locked or asleep with the app left open | Windows' lock, and the app locking with it (Decision 10) |
| alters or damages a file | The file's integrity check (Decision 2); the copies (Decision 12) |
| writes a program or web page that asks the engine directly | The session key (already in place) and the engine's own sign-in check (Decision 6) |
| runs a program as the owner, or has administrator rights | **Not stopped** (Non-Goals) |

This table goes into `docs/profile-protection.md` in the same words, so the owner has an
honest statement of what the sign-in is worth.

### 2. One file per profile, in a documented format of our own

A profile is the file `<name>.household` in the profiles folder.

```
 bytes 0-7      the letters HOUSEHLD            (says what kind of file this is)
 bytes 8-9      format number, currently 1
 bytes 10-13    length of the header, N
 next N bytes   the header: readable text (JSON) holding the profile's random id,
                the three locks (Decision 3) and their settings
 next 32 bytes  a SHA-256 check of every byte before it (added while building; see below)
 next 12 bytes  a random value used once (a "nonce"), new at every save
 the rest       the SQLite database, encrypted with AES-256-GCM under the data key
```

Everything before the encrypted part is fed into the encryption as "associated data".
AES-GCM then refuses to decrypt if a single bit of the header, the nonce or the data has
changed. That one mechanism delivers requirement 8.2 for every part of the file.

*Added while building (task 2.1):* the 32-byte check after the header. The associated data
can only be checked once the data key is in hand, and the data key comes out of a lock. A
bit flipped on disk inside the password's own lock therefore looked like a wrong password,
not like damage, which requirement 8.2's second scenario does not allow. The check is not a
secret and adds no security (someone altering the file on purpose can work it out again,
and is then caught by the associated data or simply cannot open the lock); it lets ordinary
damage to the header be reported as damage before any password is tried.

Rules that go with the format:

- A file whose first 8 bytes are wrong, whose header is not valid JSON, lacks a named
  setting, or asks for more than the limits in Decision 3 is **damaged**. The trial showed a
  flipped bit in a setting's name surfacing as a programming error; every such error is
  caught and reported as "this file is damaged".
- A format number the app does not know is refused with a message naming it. Format 1 is
  pinned by a file kept with the tests (Decision 15), so a later change cannot break old
  files without a test failing.
- The extension is `.household`, not `.db`: the file is not a database that tools can open,
  and the name should not suggest it. `.gitignore` gains `*.household` (requirement 2.2).

*Why the whole database in one encrypted piece (the owner's choice, "Route B"):* it needs
only Python's own SQLite plus one widely used encryption library, a backup is a plain file
copy that is consistent at any moment, and the format is small enough to document in full.
The price is that the whole profile is in memory while open and is rewritten on every save.
At 300,000 transactions that is 20 MB and 33 ms.
*Alternatives:* SQLCipher (an encrypted build of SQLite; encrypts page by page, so no
whole-file rewrite, and the project's code ran on it unchanged in the trial, but it swaps
Python's own SQLite for a separately built one and still needs a second file for the
locks); a third SQLite build, `apsw-sqlite3mc`, which lacked functions the project uses.

### 3. One data key, three locks

```
                       data key  (32 random bytes, made once per profile)
                           |
                           |  encrypts the database
        +------------------+-------------------+
        |                  |                   |
   password lock      recovery lock       Windows lock
        |                  |                   |
   the password       the recovery key     a random secret kept in
   through Argon2id   through HKDF         Windows Credential Manager
```

The data key never leaves memory and is never written anywhere by itself. The header holds
three copies of it, each encrypted ("wrapped") with AES-256-GCM under a different key. Any
one lock opens the profile. Resetting a password means opening the data key with another
lock and writing a new password lock; the database is not re-keyed.

| Lock | Its key comes from | Settings kept in the header |
|---|---|---|
| Password | The password, through **Argon2id**: 256 MiB of memory, 3 passes, 4 lanes, with a 16-byte random salt | algorithm, memory, passes, lanes, salt |
| Recovery | The 160-bit recovery key, through HKDF-SHA256 with a 16-byte random salt | salt |
| Windows | 32 random bytes stored through `secrets.py` under the name `profile-lock:<profile id>` | the credential's name |

- **Argon2id** is the current recommended function for turning a password into a key; it
  costs memory as well as time, which blunts graphics cards and purpose-built hardware. The
  settings are read from the file at sign-in, so they can be raised in a later version
  without stranding old files. Limits when reading: memory at most 1 GiB, passes at most 10,
  lanes at most 16; a file asking for more is damaged (requirement 8.5), which stops a
  doctored file from exhausting the PC's memory.
- **The recovery key** is 20 random bytes written in base32 (letters A to Z and digits 2 to
  7) as 8 groups of 4, for example `K7QD-2MXR-...`. When it is typed back, case, spaces and
  hyphens are ignored, and the digits 0, 1 and 8, which base32 does not use, are read as O,
  I and B. Being 160 random bits it needs no slow function and no wait.
- **The Windows lock** is what makes a reset "through the Windows account" possible
  (Decision 9). The credential is named by the profile's random id, not its name, so a
  renamed or copied file finds the right one. On a PC where the credential is absent the
  lock cannot be opened; after a successful sign-in there the engine makes a new secret for
  that PC and rewrites the lock. The Windows lock therefore follows the PC the profile was
  last opened on.
- Passwords: at least 12 characters, at most 1,024, counted as typed; no trimming, no
  composition rules, no expiry. This follows current guidance (NIST SP 800-63B): length is
  what counts.

*Alternatives:* deriving the database key straight from the password (a password change
would re-encrypt everything, and there could be no second way in); Windows' own data
protection (DPAPI) in place of Credential Manager (works, but the project's standard is one
approved place for secrets); PBKDF2 or scrypt (older; Argon2id is the current choice);
`cryptography`'s built-in Argon2id in place of the `argon2-cffi` package (one package
fewer, but not what the trial measured; either is acceptable, and the lock's settings are
the same).

### 4. The open profile lives in memory

`storage.open_profile` keeps its job as the one place a profile's database is opened, with
a new shape: it is given the decrypted bytes (or nothing, for a new profile), loads them
into an in-memory SQLite database with Python's own `deserialize`, switches on the same
settings as today and applies the layout upgrades. No database file exists on disk at any
moment, decrypted or otherwise, and SQLite is told to keep its scratch space in memory.

While a profile is open the engine holds one object for it: the database connection, the
data key, and the header. Requests share that one connection behind a lock, because the
engine answers requests on several threads. Code that reads asks for the connection; code
that changes something does so inside a "change" block that commits and then saves
(Decision 5). There is no other way to reach the database, which a project-standard check
enforces (Decision 15).

Closing a profile (lock, sign-out, opening another) closes the connection and drops the
key, the header and the bytes.

*Alternative:* decrypting to a temporary file and opening that (plain data on disk, left
behind when the engine is ended abruptly, which is how the window always ends it).

### 5. Saving: all or nothing

After each change the engine serializes the database, encrypts it under a new nonce, and
writes the result to `<name>.household.tmp` in the same folder. It flushes that file to
disk, then swaps it into place with one Windows operation (`os.replace`). At every instant
the real file is either the old version or the new one (requirement 9.1).

- **When Windows refuses the swap** because another program has the file open, the engine
  tries again after 0.1, 0.2, 0.4, 0.8 and 1.5 seconds (3 seconds in all). If it is still
  refused, the temporary file is deleted, the engine reloads the open profile from the file
  on disk, and the request that made the change is answered with "could not be saved"
  (requirement 9.2). Memory and disk never disagree.
- **Leftover temporary files** from a save cut off by the engine being ended are removed
  when the profile is next opened.
- A save is 33 ms at 300,000 transactions. Imports, when they arrive, will make their
  changes in one "change" block and so save once.

### 6. Sign-in is the engine's, and sits behind the session key

The session key stays exactly as it is and is checked first. Behind it, the engine is in one
of three states, and `GET /api/status` reports which:

```
            sign in (password)                      Lock, PC locked, PC asleep
 signed out ------------------>  open: <profile>  ---------------------------> locked: <profile>
     ^                               |    ^                                        |
     |                               |    +------------- unlock (password) --------+
     +---- "Switch profile" ---------+----------------------------------------------+
```

"Locked" and "signed out" are the same inside the engine (nothing is held). The difference
is only that the engine remembers which profile to offer, so the screen can say "home is
locked".

Every request the engine accepts, after this change:

| Method | Path | Changes data | What it does |
|---|---|---|---|
| GET | `/enter` | no | Unchanged. |
| GET | `/api/status` | no | Version; the open profile or the locked one; when the last backup was made or why it was missed; whether a new recovery key is waiting to be acknowledged. |
| GET | `/api/profiles` | no | The profile names and which was used last. |
| POST | `/api/profiles` | yes | Creates a profile from a name and a password, opens it, and answers with its recovery key. |
| PUT | `/api/profiles/open` | yes | Signs in: opens the named profile with its password. |
| DELETE | `/api/profiles/open` | yes | Locks: closes the open profile. |
| POST | `/api/profiles/open/recovery-key/copy` | yes | Puts the recovery key that was just issued on the clipboard (Decision 8). |
| DELETE | `/api/profiles/open/recovery-key` | yes | The owner has continued past the key; the engine forgets it. |
| POST | `/api/profiles/{name}/password` | yes | Sets a new password, given the recovery key or the Windows account, and opens the profile. |

All changing requests stay under `/api/profiles`, so requirement 5.3 and its test stand
unchanged. Profile names are visible before sign-in (the screen needs them for its list);
nothing else about a profile is.

Refusals, added to the table in `docs/local-api.md`:

| Code | Meaning |
|---|---|
| 400 | A name with characters that are not allowed, or a password shorter than 12 characters. |
| 403 | A wrong password or recovery key, or Windows did not confirm the person. The answer states the wait. |
| 409 | The profile exists already, or is open in another copy of the app. |
| 422 | The profile's file is damaged or of an unknown format. |
| 423 | The request needs an open profile and none is open. |
| 429 | A wait is in force. The answer states the seconds left. |
| 503 | The change could not be saved. |

Two details that are easy to get wrong:

- FastAPI's standard answer to a badly formed request repeats what was sent. For these
  requests that would echo a password. The engine answers them with a fixed sentence.
- Passwords travel from the screen to the engine in the request body, over the loopback
  address on this PC. Reading that traffic needs administrator rights, which is outside
  what is defended (Decision 1). The engine logs warnings only and never a request body.

The sign-in steps, in order: is a wait in force; read and check the file; take the one-copy
guard (Decision 11); password through Argon2id; open the data key (a failure counts as a
wrong password); decrypt and load; apply layout upgrades, with a safety copy first if any
are due; refresh the Windows lock if this PC has none; make the backup copy if the file has
changed (Decision 12); remember the profile as last used. One sign-in runs at a time, so
256 MiB is set aside once, not once per request.

### 7. The wait after wrong passwords

The count of wrong passwords in a row and the time of the last one are kept per profile in
`%APPDATA%\HouseholdApp\attempts.json`. The wait after the n-th wrong password is 2 to the
power n seconds, capped at 60: 2, 4, 8, 16, 32, 60, 60, ... A password offered during a wait
is refused without being checked (code 429), which also means no memory is spent on it. A
right password clears the count. A clock that has moved backwards is treated as no time
having passed.

The file can be deleted by anyone who can reach the data folder, and that is acceptable:
such a person can copy the profile and guess without the app at all. The wait slows
guessing *through the app*; the cost of each guess (Decision 3) is what protects the file.
The recovery key needs no wait; it cannot be guessed.

*Alternative:* a lockout after so many tries (the owner ruled it out: the wait never
exceeds 1 minute and there is no lockout).

### 8. The recovery key: shown once, copied safely, replaceable

- The key is in the answer to the request that creates the profile, and the screen shows
  it. The engine keeps it in memory until the owner ticks "I have saved this key. It will
  not be shown again." and continues, then forgets it. If the window is closed before that,
  the key is gone with the engine; `uv run household profile new-recovery-key NAME` issues
  another (requirement 8.9).
- **Copy** is done by the engine, not by the page. Windows keeps a clipboard history, and
  can sync the clipboard to other devices through Microsoft's servers, if the owner has
  those features on. A page cannot opt out of them; a Windows program can, by marking what
  it copies. The engine puts the key on the clipboard with the three marks password
  managers use (`ExcludeClipboardContentFromMonitorProcessing`,
  `CanIncludeInClipboardHistory` = 0, `CanUploadToCloudClipboard` = 0). The request carries
  no text: it copies the key the engine is holding, so a page cannot use it to put anything
  else on the clipboard.
- **Print** is the browser part's ordinary print dialog, with a print stylesheet that
  prints the profile's name, the date and the key in black on white. Whether the dialog
  works in the window is checked in task 9.4; if it does not, the button is removed and the
  owner told.
- Replacing the key makes a safety copy, writes a new recovery lock, and prints the new key
  once in the terminal. Earlier copies of the file keep the earlier key.

### 9. The Windows-account reset, and how Windows confirms the person (open item 1)

A reset through the Windows account opens the data key with the Windows lock. By itself
that proves only that the request came from a program running in the owner's Windows
session. On a PC that is unlocked and unattended that is anyone. So before the engine
touches the Windows lock it asks Windows to confirm the person in a prompt of Windows' own
(requirement 8.11). The engine never sees what is typed into that prompt.

Which Windows prompt is the open item. In order of preference:

1. **Windows Hello's consent prompt** ("Making sure it's you"), which accepts the PIN,
   fingerprint or face the owner already uses to sign in to Windows. Reached from Python
   through Microsoft's WinRT interfaces, which needs a small extra package.
2. **Windows' credential prompt** checked with Windows' own sign-in function, through
   Python's built-in bridge to Windows, with no extra package. It takes the account's
   password, not the PIN.

Task 8.1 tries both on the owner's PC, with the owner answering the prompts, and records
what worked. The first that works dependably for the owner's account is built in. The
automated tests replace the confirmation with a stand-in (handed to the engine when it is
built, not reachable from a request or a setting) and cover both answers.

If neither proves dependable, the choice goes to the owner before the change is finished:

- **Recovery key only.** The Windows reset is taken off the screen and out of the engine.
  Safest; a lost recovery key and a forgotten password together then mean restoring is
  impossible.
- **Command line only.** The reset stays, as `household profile reset-password NAME
  --windows-account`, with no link on the screen. A casual visitor does not find it; a
  determined one who knows the project does.
- **On the screen without confirmation.** As the mock-up showed it. Anyone at the unlocked
  PC can get in; the sign-in then protects copies of the file and nothing else.

Requirements 8.10 and 8.11 are edited to match the outcome before the change is finished.

*Found while building (task 8.1, 2026-12-13), with the owner answering the prompts:*

| Prompt | Tried | In front? | What the engine learned |
|---|---|---|---|
| 1. Windows Hello's consent prompt | A right answer, twice | Yes | "Verified", after 5.6 and 4.5 seconds |
| | Cancel | Yes | "Canceled" |
| | A wrong answer | Yes | "Canceled" (Windows went on asking until the prompt was cancelled; a wrong answer never counted) |
| 2. The credential prompt, checked with Windows' sign-in function | A right answer | Yes | Nothing usable: what the prompt handed back could not be read as a name and password (Windows error 122), so it could not be checked |

Windows reported Hello as available for the owner's account before any prompt was shown.
Prompt 1 was reached through Python's own bridge to Windows after all, so it needs no
extra package: the id of the result it asks for is worked out by Windows' published rule
and pinned by a test. **Choice: prompt 1, Windows Hello.** It is built as
`engine/household/protection/windows_confirm.py`. Prompt 2 was not tried further: it is
the weaker of the two here (it would have the engine handle what was typed) and it did not
work with the way the owner signs in. Task 8.3 does not apply. The owner's other choices
(recovery key only, command line only, no confirmation) were not needed.

Two things were settled while building it: the engine checks that the Windows account can
open the profile before Windows is asked anything, so a prompt is never shown for a reset
that could not happen; and only the launcher hands the engine the real prompt, so an
engine built by a test declines every such reset and can never put a prompt on the screen.

### 10. Locking with the PC (open item 3)

The engine listens for two notices from Windows: "this session was locked" and "the PC is
about to sleep". On either it closes the open profile at once (requirement 8.12). The
listener lives in the engine, not the window program, for two reasons: the engine is what
holds the key, so nothing has to be trusted to pass the message on; and it then works for
the developer's browser route too.

How: a background thread creates a window that is never shown, registers it for session
notices (`WTSRegisterSessionNotification`), and runs a message loop. Session lock arrives
as `WM_WTSSESSION_CHANGE`; sleep and hibernation arrive as `WM_POWERBROADCAST`. All of it
is Python's built-in bridge to Windows, in one file, with no new package.

What is not known is whether an engine started by the window program (no console window,
inside a job object, two programs deep) is sent these notices. Task 7.1 finds out first,
with a 30-line listener and the owner pressing Windows+L. If the notices do not arrive, the
fallback is to ask Windows once a second whether the session is locked, and to register for
the sleep notice by a callback that needs no window. Either way the automated test
delivers the notices to the listener and checks the profile closes; the real thing is a
demonstration with the owner (task 7.5), because a test cannot lock the PC.

The screen asks the engine for its status every 2 seconds while a profile is open. When the
answer says "locked" it discards every figure it holds and shows the locked screen
(requirement 8.13), so the figures are gone from the window before Windows is unlocked
again. Disconnecting a remote-desktop session is deliberately not a trigger, as the owner
asked.

*Found while building (task 7.1, 2026-12-13):* a trial listener was started the way the
window program starts the engine (from a program with no console, inside a job that ends
its members, with no console window of its own) and left running while the owner pressed
Windows+L and signed back in. It listened four ways at once:

| Route | What it heard |
|---|---|
| Hidden window registered for session notices | "Lock" in the same second as the key press; "unlock" at sign-in |
| Asking Windows once a second whether the session is locked | "Locked" one second after the notice; "unlocked" one second after sign-in |
| Asking which desktop has the keyboard | Changed at the lock, but also flickers at other moments; not a usable signal |
| Sleep notices (through the window, and through a callback) | Both registered without error; no sleep was tried, since the owner uses the PC remotely and could not have woken it |

**Choice: the listener**, as designed. Asking once a second also works and is kept in
mind as the fallback, but is not built. Sleep is listened for by both routes, because
neither could be tried; the demonstration (task 7.5) is where sleep is seen for real.

### 11. One running copy per profile

When a profile is opened the engine takes a named Windows mutex built from the file's
path. A second engine asking for the same name is told it exists, and refuses the sign-in
(requirement 9.3). Windows releases a mutex when its program ends for any reason, so an
engine that was ended abruptly leaves nothing behind. The window program already allows
one window; this covers the window and the developer's command being used together, and
the restore command.

*Alternative:* a lock file beside the profile (it survives an abrupt end and then has to be
judged stale or not; and it would be a second file in the profiles folder).

### 12. Copies: safety, backup, restore, another PC

| | Safety copies | Backup copies |
|---|---|---|
| Where | `%APPDATA%\HouseholdApp\safety-copies\<profile>\` | `<backup folder>\<profile>\` |
| When | Before a password reset, a new recovery key, a restore, or a layout upgrade. Imports will join the list. | At each sign-in, if the file differs from the newest copy there |
| Kept | The 10 newest | The 30 newest |
| If it cannot be made | The operation is refused | Sign-in goes ahead; the screen says the backup was missed and why |

- A copy is the profile file as it is, named `<profile>-<date and time>.household` (the
  time in UTC, so names sort correctly through a clock change). It is written under a
  temporary name and renamed when complete, then read back and compared with the original.
- **At sign-in** because the file has just opened with its password, so it is known to be
  good; a damaged file never reaches the backups and pushes a good copy out.
- **The backup folder** is one line in `settings.json`, set with
  `uv run household backup folder "D:\Household backups"`. It is refused if it is inside
  the project folder (requirement 2.11). With none set, the screen says so at every
  sign-in.
- **Restore** is `uv run household restore NAME FILE`. It asks for the copy's password (or
  its recovery key), proves the copy opens, makes a safety copy of the current file, and
  swaps the copy in. It is refused while the profile is open in a running app. Restoring
  under a name that does not exist creates the profile, which is also how a profile
  arrives on a new PC, though copying the file into the profiles folder works just as well.
- A copy opens with the password it had when it was made, or with the recovery key it had
  then. `docs/backups.md` says so in its first paragraph, because it is the fact people
  discover at the worst moment.
- `uv run household backup list NAME` lists both kinds with local dates, and
  `uv run household backup now NAME` makes a backup copy without signing in.

### 13. The demo profile, the developer's route, and tests

- The demo profile's password is `household-demo`, published in the documents and stated
  on the sign-in screen when `demo` is chosen (requirement 8.15). It uses the light
  Argon2id setting, because a slow lock on a published password protects nothing and the
  demo is rebuilt often.
- `uv run household --demo` opens the demo profile at start. Without the switch the
  developer's route shows the sign-in screen, like the window. The window program never
  passes the switch.
- A leftover `demo.db` from before this change is deleted when the demo is rebuilt. Any
  other `*.db` file in the profiles folder is left alone, left out of the list, and named
  by `household profile list` as an unprotected file. None exists on the owner's PC, and
  none should: real data was never allowed in.
- Tests create profiles with the light setting, by an argument given when the profile store
  or the app is built. It cannot be set from a request, a file or the environment, so there
  is no switch to leave on. One test creates a profile the ordinary way and checks the
  full setting (requirement 8.5).

### 14. The screens

```
 engine says            screen shows
 ---------------------  ------------------------------------------------------
 signed out             Sign in         (profile list, password; "New profile")
 locked: home           Locked          ("home is locked", password; "Switch profile")
 open, key waiting      Recovery key    (the key, Copy, Print, the tick box, Continue)
 open                   the app         (header with Lock; today, the status panel)

 from Sign in or Locked:  "Forgot the password?"  ->  Reset password
 from Sign in:            "New profile"           ->  New profile
```

- A new `Plate` component is the centred layout of requirement 7.17: icon, name, double
  rule, then whatever the screen puts in it. The five screens live in `ui/src/screens/`.
- New components, each with the usual four files and an entry in the living style guide:
  `TextField` (label, field, optional hint, wrong state), `SelectField`, `Button` (main,
  plain, switched off), `Checkbox`, `Notice` (the message with its "!" mark), `KeyGrid`
  (the recovery key in 4 by 2). Each of the five screens also gets entries, in its ordinary
  and its wrong-password states, built from invented values.
- Wording follows the owner's review of the mock-ups: a heading, the fields, the action.
  Hints only where a rule must be met ("At least 12 characters.", the allowed characters
  for a name) and the demo password. The wrong-password message is one sentence and the
  wait: "That password does not open the home profile. You can try again in 8 seconds."
- `AppHeader` gains a Lock button beside the profile's name. The status panel gains one
  line for the backup (requirement 9.8).
- Colours: the mock-ups drew field outlines in the table-rule colour. Requirement 7.18
  asks 3 to 1 for them. The token test measures it; if that colour falls short, a lighter
  line of the same hue is added as a new token and listed in the pairings. Nothing else
  needs a new colour: the wrong state uses `loss`, the main button uses the same
  paper-on-surface pair as the current tab.
- Every field is marked so that the browser does not offer to remember it, and the screens
  send their values with the data client, never as a form post (Decision 16).
- `ui/src/api/client.ts` stays the one place the screen talks to the engine.

### 15. Checks and tests

| Layer | Where | What it covers |
|---|---|---|
| The format and the locks | `tests/test_protection.py` | 8.1, 8.2, 8.5, 8.16, 9.10: unreadable file, every kind of damage, settings, limits, nothing secret on disk, the file from another PC |
| Sign-in through the local API | `tests/test_sign_in.py` | 8.3, 8.4, 8.6 to 8.10, 8.14: the three states, the wait with a clock the test controls, both resets, the clipboard marks |
| Saving and copies | `tests/test_backup.py` | 9.1 to 9.9: a save cut off, a held file, a second engine (a real second program), retention, restore |
| Project standard | `tools/checks/protection.py`, run by `tests/test_protection.py`, also on a broken sample | Engine code connects SQLite to memory only, in `storage/__init__.py` only, and writes profile files only through the saving module |
| The screen | `ui/src/App.test.tsx`, each component's and screen's test file | 7.17, 8.13, 8.14, 9.8, and the states in Decision 14 |
| Colour | `ui/src/tokens/tokens.test.ts` | 7.18 |
| The real window | `tests/test_window_e2e.py` | 2.12, and the existing tests adjusted for a window that now opens on the sign-in screen |

**The file from another PC.** `tools/make_format_fixture.py` builds a small profile of
invented data on the owner's PC with a published password, and writes it as base64 text to
`tests/fixtures/profile-format-1.txt` (text, because `*.household` is and stays ignored by
git). The test for requirement 9.10 opens it with the password, and again with its recovery
key. On GitHub's machine that is a different PC, a different Windows account and no
Credential Manager entry, which is the "moved to another PC" case; and because the file is
never regenerated, it also proves every later version still reads format 1.

Tests that use the Windows clipboard put back what was on it. Tests that use Credential
Manager use names of their own and delete them.

### 16. The window's browser part must not remember what is typed (open item 2)

A browser keeps two kinds of memory of forms: saved passwords, and "autofill" (earlier
values offered again as you type). Both are files in the browser part's own folder,
outside the profile and not encrypted by this change. Microsoft's documentation says
password saving is off by default in WebView2 and autofill is on. The recovery key, typed
into the reset screen, is the value that matters: stored there it would open every copy of
the profile.

Three layers, cheapest first:

1. The screens (Decision 14): password fields are password fields; every field asks not to
   be remembered; nothing is sent as a form post, which is the moment browsers record
   values.
2. The window program switches both features off through WebView2's settings, in the
   function that already reaches WebView2 to filter requests. `tools/checks/window.py`
   gains a rule that the two settings are set to off in the source.
3. A test of the real window types a marker with real keystrokes into each field, sends
   it, closes the window and searches the browser part's folder for the marker
   (requirement 2.12).

Task 9.1 runs layer 3 first with layers 1 and 2 absent, to learn whether the test can
fail, and records the result. If the marker is found and cannot be stopped, the facts go
to the owner, as the outside connection did in the last change.

The developer's browser route is a full browser with its own memory of forms.
`docs/profile-protection.md` says to open real profiles in the window only.

*Found while building (task 9.1, 2026-12-13):* the test can fail, and layer 1 alone is not
enough. The test was run on the built window with the screens' "do not remember" marks in
place and layer 2 absent. (The task planned to take the marks away for the run; that turned
out to be unnecessary, because the values were kept even with them.) After a wrong
password, a refused reset, an accepted reset and an unlock, all typed on the keyboard, the
browser part's folder held, in the file `EBWebView\Default\Web Data`:

| What was typed | What was kept |
|---|---|
| The recovery key that was refused | The key in plain text |
| The profile's own recovery key | The key in plain text |
| Each password (sign-in, new password, new password again) | Not the text, but a number worked out from it (a 64-bit fingerprint), marked "masked" |
| The profile chosen in the drop-down | The name in plain text |

These were in tables named `autofill_edge_field_values` and
`autofill_edge_field_client_info`, Microsoft Edge's own record of forms; `Login Data`
(saved passwords) held nothing and no offer to save a password appeared. Two things follow:

- The fingerprint of a password matters as much as the text. It is not salted and not slow
  to work out, so someone with the file could test guesses against it far faster than
  against the profile, which would undo the point of Argon2id. A search for the typed text
  cannot see it. The test therefore also counts the rows of every such table and expects
  none.
- Edge does not honour the screens' marks for this record, so layer 2 is what does the
  work. Layer 1 is kept because it costs nothing.

Layer 2 was then built as planned (`window/src-tauri/src/forms.rs`, both settings off
before the window is shown). The result of the test on that build is recorded in
`docs/desktop-window.md`.

### 17. Documents

- New `docs/profile-protection.md`: what is defended and what is not (Decision 1), the
  file format, the three locks, sign-in and the wait, locking, the recovery key, the
  Windows reset, the commands. Registered with every file under
  `engine/household/protection/`.
- New `docs/backups.md`: where copies are, how to set the folder, how to restore step by
  step, how to move to another PC, which password opens an old copy.
- `docs/profiles.md` (file name, commands, the demo password), `docs/privacy.md` (the
  "not yet encrypted" limit goes; new rows in "Where your data is"; limits: D: is in the
  same case, drive encryption is recommended, the developer's browser), `docs/local-api.md`
  (the two tables in Decision 6), `docs/style-guide.md` (the new components),
  `docs/desktop-window.md` (the browser part's two settings), `docs/requirements.md` and
  `openspec/config.yaml` (a project standard: profile data reaches disk only through the
  protected file), `docs/inspection-checklist.md` (three demonstrations), `README.md`.

## Risks / Trade-offs

- [No Windows prompt proves dependable] → Decision 9 ends in the owner's choice among three
  stated options; requirement 8.11 stays a dated gap until then.
- [The engine does not hear the lock or sleep notices] → Task 7.1 finds out before
  anything is built on it; the fallback asks Windows once a second.
- [The browser part writes typed values to disk and it cannot be switched off] → Decision
  16 ends in the owner's choice, with the measured facts.
- [A forgotten password with the recovery key lost and the Windows reset unavailable] → The
  profile cannot be opened by anyone, by design. The recovery key screen makes the owner
  tick a box; `docs/backups.md` says where to keep the key.
- [The whole profile is rewritten on every save] → 33 ms at 300,000 transactions. Revisit
  if a profile passes about 200 MB.
- [Python's own serialize and deserialize are less travelled than ordinary file access] →
  They are part of the standard library and were exercised by the trial at 20 MB; the
  format test and the save tests run on every push.
- [Format 1 turns out to need changing] → The format number and the pinned test file make
  a format 2 an addition, with format 1 still readable.
- [The backup folder is unavailable for weeks and nobody notices] → The screen says so at
  every sign-in (requirement 9.8).
- [The secret scan flags the base64 test file as a secret] → If it does, that one file is
  listed as allowed in the scan's settings with a comment; nothing else is exempted.
- [Tests use the real clipboard and Credential Manager on the owner's PC] → They restore
  the clipboard and remove their entries; names are prefixed so they cannot collide with
  the app's own.
- [The requirement-format check fails until the named tests exist] → Expected while the
  change is in progress; the last task confirms the whole suite is green.
- [Sleep on a PC that uses "modern standby"] → Such a PC may not send the classic sleep
  notice. The owner's PC is a desktop that does. Recorded as a limit in the document.

## Migration Plan

The work happens on a branch named `profile-protection` and merges through one pull request
once CI is green.

Stored data changes form once. The only profile on the owner's PC is the invented demo; it
is rebuilt in the new form the first time the app starts, and the old `demo.db` is deleted.

After merging, the owner runs `uv sync`, `npm --prefix ui run build` and
`npm --prefix window run build`, then starts the app, creates a profile with a password,
stores the recovery key, and sets the backup folder
(`uv run household backup folder "D:\Household backups"`). Task 10.5 walks through this
with the owner and practises a restore.

Rolling back is reverting the merge. The earlier version cannot read `.household` files.
While the demo is the only profile, that loses nothing. Once a real profile exists, rolling
back past this change is no longer an option without first exporting the data, which is
the first open question.

## Open Questions

- Whether to offer a command that writes a profile out as a plain SQLite database, for the
  day the owner wants the data without the app. It is useful and it is a deliberate hole in
  the protection; the format is documented fully enough that it can be added, or done by
  hand, at any time.
- Whether a copy of the backups should also go somewhere outside the PC's case. The backup
  folder setting already allows it; a second folder would be a small later change.
- Whether to raise the Argon2id setting as PCs get faster. The setting is stored per
  profile, so a later version can raise it at the next password reset.
