# Profile Protection

Each profile is one encrypted file. Without the profile's password or its recovery key, a
copy of that file tells its holder nothing, and the running app shows no figure from a
profile until the password has been typed.

- **Code:** `engine/household/protection/format.py` (the file's layout),
  `engine/household/protection/locks.py` (the three locks),
  `engine/household/protection/opened.py` (the open profile, held in memory),
  `engine/household/protection/saving.py` (writing the file),
  `engine/household/protection/guard.py` (one running copy per profile),
  `engine/household/protection/signin.py` (the sign-in state),
  `engine/household/protection/attempts.py` (the wait after a wrong password),
  `engine/household/protection/clipboard.py` (copying the recovery key),
  `engine/household/protection/__init__.py` (the refusals),
  `tools/checks/protection.py` (the check that nothing else writes profile data),
  `tools/make_format_fixture.py` (made the test file "from another PC")
- **Runs:** whenever a profile is created, opened, saved, locked or reset
- **Tests:** `tests/test_protection.py`, `tests/test_open_profile.py`, `tests/test_sign_in.py`,
  `tests/test_backup.py`

## What is defended, and by what

| Someone who... | Is stopped by |
|---|---|
| copies a profile file or a backup (from D:, a USB stick, a cloud folder it was put in by mistake) | Encryption of the file, and the cost of each guess at the password |
| sits down at the PC while Windows is unlocked and starts the app | Sign-in, the wait after a wrong password, and Windows' own prompt before a reset through the Windows account |
| finds the PC locked or asleep with the app left open | Windows' lock, and the app locking with it |
| alters or damages a file | The file's integrity check; the safety and backup copies (`docs/backups.md`) |
| writes a program or web page that asks the engine directly | The session key (see `docs/local-api.md`) and the engine's own sign-in check |
| runs a program as you, or has administrator rights on the PC | **Not stopped** |

The last row is the honest limit. A program already running under your Windows account can
read the engine's memory while a profile is open, and nothing in this app can prevent that.
What the sign-in is worth: a stolen or copied file is useless, and a person at your
keyboard cannot open the app's data without the password.

Other limits:

- The app cannot wipe a password or a key out of memory once it has finished with it.
  Locking drops the app's hold on them; it does not scrub the memory they were in.
- Windows keeps scratch files of its own (the page file, the hibernation file). Encrypting
  the whole C: drive covers those. It is recommended and is yours to switch on; the app
  does not require it.

## The file

A profile is the file `<name>.household` in `%APPDATA%\HouseholdApp\profiles\`. It is not
a database that other tools can open, which is why it does not end in `.db`.

```
 bytes 0-7      the letters HOUSEHLD            (says what kind of file this is)
 bytes 8-9      the format number, currently 1
 bytes 10-13    the length of the header, N
 next N bytes   the header: readable text (JSON) holding the profile's random id
                and the three locks with their settings
 next 32 bytes  a SHA-256 check of every byte before it
 next 12 bytes  a random value used once (a "nonce"), new at every save
 the rest       the database, encrypted with AES-256-GCM under the data key
```

- **Encryption.** AES-256-GCM is the standard method for encrypting data so that it can be
  neither read nor altered without the key. The key (the "data key") is 32 random bytes
  made when the profile is created.
- **A changed file is refused** (requirement 8.2). Every byte before the encrypted part is
  tied into the encryption, so if a single bit anywhere in the file has changed, the file
  does not decrypt. The app then says the file is damaged and opens nothing of it.
- **The SHA-256 check** is not a secret and adds no security. It lets damage to the header
  be reported as damage before a password is tried; without it, a flipped bit inside the
  password's lock would look like a wrong password.
- **The format number** lets a later version of the app change the layout and still read
  old files. A file with a number this version does not know is refused with a message
  naming the number. A profile of invented data in format 1 is kept with the tests
  (`tests/fixtures/profile-format-1.txt`, made once by `tools/make_format_fixture.py`), and
  every version of the app has to open that same file (requirement 9.10).
- A header longer than 65,536 bytes is treated as damage. A real one is under 1,000.

The header is readable on purpose. It holds nothing that helps open the file: only the
locked copies of the data key and the settings needed to try a password.

## The three locks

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

The data key is never written anywhere by itself. The header holds three copies of it,
each encrypted under a different key. Any one lock opens the profile. Setting a new
password opens the data key with another lock and writes a new password lock; the database
is not encrypted again under a new key.

| Lock | Its key comes from | Settings kept in the header |
|---|---|---|
| Password | The password, through **Argon2id**: 262,144 KiB (256 MiB) of memory, 3 passes, 4 lanes, with a 16-byte random salt | the method, memory, passes, lanes, salt |
| Recovery | The 160-bit recovery key, through HKDF-SHA256 with a 16-byte random salt | the method, salt |
| Windows | 32 random bytes kept in Windows Credential Manager under the name `profile-lock:<profile id>` | the entry's name |

**The password.** A password is 12 to 1,024 characters, counted as typed. Nothing is
trimmed, and there are no other rules: length is what makes a password hard to guess
(requirement 8.4). Argon2id is the current recommended way to turn a password into a key.
It is slow and memory-hungry on purpose: someone holding a copy of the file can try
passwords without the app, and each try costs them about a quarter of a second and 256 MiB
(requirement 8.5). The settings are stored in the file, so a later version can raise them
without stranding old files. A file that asks for more than 1,048,576 KiB of memory, 10
passes or 16 lanes is treated as damaged before any memory is set aside, so a doctored
file cannot exhaust the PC.

**The recovery key** is 160 random bits written as 8 groups of 4 characters, using the
letters A to Z and the digits 2 to 7 (requirement 8.7). When it is typed back, capitals,
spaces and hyphens do not matter, and the digits 0, 1 and 8, which the key never uses, are
read as the letters O, I and B. It cannot be guessed, so it needs no slow function.

**The Windows lock** is what lets the password be reset through your Windows account on
this PC (requirement 8.10). Its secret is kept by Windows for your account alone, through
the app's one place for secrets, `engine/household/secrets.py`. The entry is named by the
profile's random id, not its name, so a renamed or copied file still finds it. On a PC that
does not hold the secret, this lock cannot be opened and the recovery key is the way in.
The demo profile is made without a Windows lock: its password is published, so it needs no
other way in.

## Signing in

The engine holds no profile until the right password has been given, and it is the engine
that checks: the screens only ask (`engine/household/protection/signin.py`, requirement
8.3). A program that talks to the engine directly meets the same refusals. The three states
(signed out, open, locked) and the requests are listed in `docs/local-api.md`.

At sign-in the engine reads the profile's file, turns the password into a key with the
settings stored in the file, and tries the password lock. If the lock opens, the database
is decrypted into memory and the profile is open. If it does not, nothing of the profile
has been read: a wrong password and a right one cost the same quarter of a second, and
there is no stored copy of the password to compare against.

One sign-in runs at a time. Each one sets aside 256 MiB for Argon2id, so a burst of
requests cannot multiply that.

**The wait after a wrong password** (`engine/household/protection/attempts.py`, requirement
8.6). After each wrong password in a row for a profile, further passwords for that profile
are refused for a while:

| Wrong passwords in a row | 1 | 2 | 3 | 4 | 5 | 6 or more |
|---|---|---|---|---|---|---|
| Wait, in seconds | 2 | 4 | 8 | 16 | 32 | 60 |

- The wait never passes 60 seconds and there is no lockout: however many wrong passwords
  were typed, the right one works once the wait is over, and it clears the count.
- A password offered during a wait is refused without being looked at, so waiting cannot be
  skipped by asking faster.
- The count is kept in `attempts.json` in the data folder, so closing and starting the app
  does not shorten a wait. If the PC's clock is moved backwards, the wait starts again from
  the new time.
- The commands meet the same wait as the screen.
- A wrong recovery key sets no wait. A recovery key cannot be guessed.

The wait slows guessing through the app. Someone who has a copy of the file can guess
without the app, and what protects the file then is the cost of each guess (the password
lock above) and the length of the password.

## The recovery key

The recovery key is the way back in if the password is forgotten. It is made when the
profile is created and shown once (requirement 8.7):

- On the screen it is shown after the profile is created, with Copy and Print. The engine
  keeps it in memory only until you tick "I have saved this key" and continue; after that
  no request returns it. Locking, or closing the app, also drops it.
- `uv run household profile create NAME` prints it once in the terminal.

The key is kept in no file (requirement 8.16). The profile holds only a lock that the key
opens. If the key is lost while the password is still known, make a new one (below). If
both are lost, the Windows account is the remaining way in, on this PC only.

**Copy** puts the key on the Windows clipboard through the engine
(`engine/household/protection/clipboard.py`). The request carries no text, so a page cannot
use it to put anything else there. The key is marked so that Windows keeps it out of
clipboard history (Windows+V) and does not sync it to other devices. It stays on the
clipboard until something else is copied, so copy something else once it is pasted where it
is being kept.

**Setting a new password with the key** (requirement 8.8). The key opens the data key, and
the data key is locked again under the new password. The accounts and transactions are
untouched, the recovery key stays the same, and the earlier password stops working. A key
that cannot be a key at all (too short, or holding a character keys never use) is refused
with a message saying what is wrong with it.

**Replacing the key** (requirement 8.9). `uv run household profile new-recovery-key NAME`
asks for the password and prints a new key. The earlier key no longer opens the profile.
Copies of the profile made before that moment still open with the key they had then.

## Commands

Run these from the project folder. Each asks for passwords without showing them.

```powershell
uv run household profile create home            # asks for a password twice, prints the recovery key
uv run household profile new-recovery-key home  # asks for the password, prints a new key
```

Passwords are typed at a prompt and are never given on the command line, where they would
be kept in the terminal's history.

## In memory while open

No database file exists on disk at any moment, decrypted or otherwise. When a profile is
opened, its file is decrypted and the database is loaded straight into memory
(`engine/household/storage/__init__.py`), and SQLite is told to keep its scratch space in
memory as well. At 300,000 transactions that is about 20 MB.

While a profile is open the engine holds one object for it
(`engine/household/protection/opened.py`): the database, the data key and the header. The
engine answers several requests at once, so they take turns with the one database. Code
that only looks at data asks to read. Code that changes something does so inside a "change"
block; leaving the block records the change and saves the file. If anything in the block
fails, none of it happens.

Closing a profile (locking, or opening another one) closes the database and drops the key
and the header. After that the engine holds nothing of the profile.

**The rule that keeps this true.** `tools/checks/protection.py` reads the engine's code on
every test run and fails if any file other than `storage/__init__.py` connects to SQLite,
if that file connects to anything but memory, or if any file other than
`protection/saving.py` writes a file. New code that would leave profile data on disk
unprotected is stopped before it is merged.

## How a save works

Every save writes the whole profile (`engine/household/protection/saving.py`):

1. The database is encrypted again, under a new random value used once.
2. The result is written in full beside the profile, as `<name>.household.tmp`, and Windows
   is told to put it on disk.
3. One Windows operation swaps it into the profile's place.

At every instant the real file is therefore either the complete earlier version or the
complete new one (requirement 9.1). If the app is ended between steps 2 and 3, the profile
still opens with the earlier version, and the unfinished `.tmp` file is removed the next
time the profile is opened.

**When Windows refuses the swap.** Windows will not replace a file that another program,
such as a virus scanner, has open at that moment. The engine tries again after 0.1, 0.2,
0.4, 0.8 and 1.5 seconds: 3 seconds in all. If it is still refused, the `.tmp` file is
deleted, the open profile is loaded again from the file on disk, and the change is
reported as not saved (requirement 9.2). Memory and disk never disagree: a change is
either on disk or it did not happen.

A save takes about 33 milliseconds for a profile of 300,000 transactions.

**One running copy.** Because each save rewrites the whole file, two engines holding the
same profile would silently undo each other's changes. While a profile is open the engine
holds a named Windows marker (a "mutex") made from the file's path
(`engine/household/protection/guard.py`). A second engine that asks for the same profile
is refused with a message that it is open in another copy of the app (requirement 9.3).
Windows removes the marker when the program holding it ends for any reason, so an engine
that was ended abruptly leaves nothing to clear up.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The layout shown under "The file" must match `engine/household/protection/format.py`
byte for byte: a file written by any version of the app has to stay readable.
