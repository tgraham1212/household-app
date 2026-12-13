# Profile Protection

Each profile is one encrypted file. Without the profile's password or its recovery key, a
copy of that file tells its holder nothing, and the running app shows no figure from a
profile until the password has been typed.

- **Code:** `engine/household/protection/format.py` (the file's layout),
  `engine/household/protection/locks.py` (the three locks),
  `engine/household/protection/__init__.py` (the refusals)
- **Runs:** whenever a profile is created, opened, saved or reset
- **Tests:** `tests/test_protection.py`

## What is defended, and by what

| Someone who... | Is stopped by |
|---|---|
| copies a profile file or a backup (from D:, a USB stick, a cloud folder it was put in by mistake) | Encryption of the file, and the cost of each guess at the password |
| sits down at the PC while Windows is unlocked and starts the app | Sign-in, the wait after a wrong password, and Windows' own prompt before a reset through the Windows account |
| finds the PC locked or asleep with the app left open | Windows' lock, and the app locking with it |
| alters or damages a file | The file's integrity check; the safety and backup copies |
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
  naming the number.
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

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The layout shown under "The file" must match `engine/household/protection/format.py`
byte for byte: a file written by any version of the app has to stay readable.
