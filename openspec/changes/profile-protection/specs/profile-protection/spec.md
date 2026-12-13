# Spec Delta

## Purpose

Decides who may open a profile and how: each profile's file is encrypted, it opens with its
password, there are two ways back in if the password is forgotten, and the app locks when the
PC does.

## ADDED Requirements

### Requirement: 8.1 Profile files are encrypted
The app SHALL keep each profile's file encrypted with AES-256-GCM under a 256-bit key made at random for that profile.

**Rationale:** A copied file, or a backup, is unreadable without the password or the recovery key.
**Traces to:** 8, 2
**Verified by:** Test: `tests/test_protection.py::test_profile_file_holds_no_readable_data`, `tests/test_protection.py::test_engine_code_opens_no_database_file`

#### Scenario: The demo profile's file is searched
- **WHEN** the demo profile is built and its file is searched for the name of one of its accounts
- **THEN** 0 matches are found

#### Scenario: An ordinary database tool is tried
- **WHEN** a profile's file is opened with SQLite
- **THEN** it is refused as not being a database

#### Scenario: Engine code that opens a database file is added
- **WHEN** engine code that opens or writes a database file directly is added
- **THEN** the automated check fails and names the file and the line

### Requirement: 8.2 A changed profile file is refused
The app SHALL refuse to open a profile file in which 1 or more bits differ from the file as it was saved.

**Rationale:** A damaged or altered file is reported, never half-read.
**Traces to:** 8
**Verified by:** Test: `tests/test_protection.py::test_changed_file_is_refused`

#### Scenario: One bit of the data is changed
- **WHEN** 1 bit in the encrypted data of a profile file is changed and the right password is given
- **THEN** the profile is refused with a message that the file is damaged, and 0 of its data is served

#### Scenario: One bit of a lock is changed
- **WHEN** 1 bit in the part of the file that holds the locks is changed and the right password is given
- **THEN** the profile is refused with a message that the file is damaged

#### Scenario: The file is cut short
- **WHEN** the last 100 bytes of a profile file are removed
- **THEN** the profile is refused with a message that the file is damaged

#### Scenario: The file was written by a newer version
- **WHEN** a profile file carries a format number the app does not know
- **THEN** the profile is refused with a message naming that number

### Requirement: 8.3 A profile opens with its password
The engine SHALL serve data from a profile only after that profile has been opened with its password.

**Rationale:** The check is the engine's, so no screen and no other program can skip it.
**Traces to:** 8
**Verified by:** Test: `tests/test_sign_in.py::test_data_needs_a_sign_in`

#### Scenario: The right password
- **WHEN** the profile `home` is opened with its password
- **THEN** later requests are answered from `home`

#### Scenario: A wrong password
- **WHEN** the profile `home` is opened with a wrong password
- **THEN** the request is refused with a message and no profile is open

#### Scenario: Data is asked for with no profile open
- **WHEN** a request for a profile's data reaches the engine while no profile is open
- **THEN** the request is refused and the answer holds 0 figures

#### Scenario: A second profile is opened
- **WHEN** `demo` is open and `home` is opened with its password
- **THEN** `demo` is closed and later requests are answered from `home` alone

### Requirement: 8.4 A new password is at least 12 characters
The app SHALL require every new password to be 12 characters or longer.

**Rationale:** Length is what makes a password hard to guess, so it is the only rule.
**Traces to:** 8
**Verified by:** Test: `tests/test_sign_in.py::test_short_password_is_refused`

#### Scenario: A password of 11 characters
- **WHEN** a profile is created with a password of 11 characters
- **THEN** the request is refused with a message stating the minimum, and 0 files are created

#### Scenario: A password of 12 lower-case letters
- **WHEN** a profile is created with a password of 12 lower-case letters
- **THEN** the profile is created

#### Scenario: A reset with a short password
- **WHEN** a password reset is asked for with a new password of 11 characters
- **THEN** the request is refused and the earlier password still opens the profile

### Requirement: 8.5 Each guess at a password is costly
The app SHALL turn a password into a key with Argon2id set to at least 256 MiB of memory and 3 passes, for every profile other than `demo`.

**Rationale:** Someone holding a copy of the file can try passwords without the app; each try then costs about 0.25 seconds and 256 MiB.
**Traces to:** 8
**Verified by:** Test: `tests/test_protection.py::test_password_key_settings`

#### Scenario: A profile is created
- **WHEN** a profile is created by the app
- **THEN** its file records Argon2id with 262,144 KiB of memory, 3 passes and 4 lanes

#### Scenario: The demo profile is built
- **WHEN** the demo profile is built
- **THEN** its file records Argon2id with 19,456 KiB of memory and 2 passes, because its password is published

#### Scenario: A file asks for more than the app allows
- **WHEN** a profile file records a setting above 1,048,576 KiB of memory
- **THEN** the profile is refused as damaged before any memory is set aside

### Requirement: 8.6 Wrong passwords meet a growing wait
The engine SHALL refuse further passwords for a profile during a wait after each wrong one in a row: 2 seconds after the first, doubling each time, up to a limit of 60 seconds.

**Rationale:** Slows guessing through the app without ever locking the owner out.
**Traces to:** 8
**Verified by:** Test: `tests/test_sign_in.py::test_wrong_passwords_meet_a_growing_wait`

#### Scenario: The third wrong password in a row
- **WHEN** a wrong password is given for the third time in a row
- **THEN** the refusal states a wait of 8 seconds

#### Scenario: The sixth wrong password and every one after
- **WHEN** a wrong password is given for the sixth time in a row, or any later time
- **THEN** the refusal states a wait of 60 seconds

#### Scenario: A password is offered during the wait
- **WHEN** any password is offered before the wait is over
- **THEN** it is refused without being checked, and the answer states the seconds left

#### Scenario: The right password after the wait
- **WHEN** the right password is given once the wait is over, after 100 wrong ones
- **THEN** the profile opens and the count of wrong passwords returns to 0

#### Scenario: The engine is restarted during a wait
- **WHEN** the engine is stopped and started again before a wait is over
- **THEN** the rest of the wait still applies

### Requirement: 8.7 A recovery key is issued once
The app SHALL issue 1 recovery key of 160 random bits, written as 8 groups of 4 characters, when a profile is created.

**Rationale:** It is the way back in if the password is forgotten, on any PC and for any backup.
**Traces to:** 8
**Verified by:** Test: `tests/test_sign_in.py::test_recovery_key_is_issued_once`, `tests/test_sign_in.py::test_copied_key_stays_out_of_clipboard_history`

#### Scenario: A profile is created
- **WHEN** a profile is created
- **THEN** the answer holds its recovery key as 8 groups of 4 characters

#### Scenario: The owner has continued past the key
- **WHEN** the owner confirms the key is saved and continues
- **THEN** no later request returns the key

#### Scenario: The key is copied
- **WHEN** the owner chooses Copy on the recovery key screen
- **THEN** the key is on the Windows clipboard, marked to be left out of clipboard history and cloud sync

### Requirement: 8.8 The recovery key sets a new password
The app SHALL set a new password for a profile when given that profile's recovery key.

**Traces to:** 8
**Verified by:** Test: `tests/test_sign_in.py::test_recovery_key_sets_a_new_password`

#### Scenario: The right key
- **WHEN** the recovery key and a new password are given
- **THEN** the new password opens the profile, the earlier password is refused, the profile holds the same accounts and transactions, and the recovery key is unchanged

#### Scenario: The key is typed loosely
- **WHEN** the key is typed in lower case, without hyphens and with spaces
- **THEN** it is accepted

#### Scenario: A wrong key
- **WHEN** a key that is not the profile's is given
- **THEN** the request is refused and the profile's file is unchanged

### Requirement: 8.9 The recovery key can be replaced
The app SHALL replace a profile's recovery key on the owner's command, given the profile's password.

**Rationale:** A key that is lost, or seen by someone else, needs a successor.
**Traces to:** 8
**Verified by:** Test: `tests/test_sign_in.py::test_recovery_key_can_be_replaced`

#### Scenario: The key is replaced
- **WHEN** the owner replaces the recovery key of `home`
- **THEN** the new key sets a new password for `home`, and the earlier key is refused for that file

### Requirement: 8.10 The Windows account sets a new password on this PC
The app SHALL set a new password for a profile through the owner's Windows account, on a PC where that account has opened the profile.

**Rationale:** The way back in when the recovery key is not to hand; it rests on a secret that Windows keeps for that account alone.
**Traces to:** 8, 2
**Verified by:** Test: `tests/test_sign_in.py::test_windows_account_sets_a_new_password`

#### Scenario: A reset on the PC where the profile is used
- **WHEN** a reset through the Windows account is asked for, with a new password, and Windows confirms the person
- **THEN** the new password opens the profile and the profile holds the same accounts and transactions

#### Scenario: The file was copied to another PC
- **WHEN** the same reset is asked for on a PC where the account has never opened the profile
- **THEN** the request is refused with a message to use the recovery key

#### Scenario: The profile is opened on a new PC
- **WHEN** the profile is opened with its password on a PC for the first time
- **THEN** a reset through the Windows account becomes available on that PC

### Requirement: 8.11 Windows confirms the person before a Windows-account reset
The app SHALL carry out a Windows-account reset only after Windows has confirmed the account's own password, PIN or Windows Hello in a prompt of its own.

**Rationale:** Without it, anyone at the unlocked PC could reset the password from the sign-in screen.
**Traces to:** 8
**Verified by:** Gap: a demonstration with the owner once the Windows prompt is chosen (task 8.6).
**TBR:** Which Windows prompt, or the owner's choice if none is dependable (design Decision 9); target 2026-12-31.

#### Scenario: Windows confirms the person
- **WHEN** a reset through the Windows account is asked for and the person satisfies Windows' prompt
- **THEN** the reset is carried out

#### Scenario: The prompt is cancelled or failed
- **WHEN** the person cancels Windows' prompt or fails it
- **THEN** the reset is refused and the profile's password is unchanged

### Requirement: 8.12 The profile closes when the PC locks or sleeps
The engine SHALL close the open profile within 5 seconds of Windows being locked or the PC being put to sleep.

**Rationale:** The owner chose to follow Windows' own lock, with no idle timer in the app.
**Traces to:** 8
**Verified by:** Demonstration: with a profile open, Windows is locked and unlocked, then the PC is put to sleep and woken; the app shows the locked screen each time (task 7.5).

#### Scenario: Windows is locked
- **WHEN** Windows is locked while `home` is open
- **THEN** within 5 seconds the engine holds no open profile

#### Scenario: The PC is put to sleep
- **WHEN** the PC is put to sleep while `home` is open
- **THEN** the engine holds no open profile when the PC wakes

#### Scenario: The PC is left idle without locking
- **WHEN** the PC is left unused for 60 minutes and Windows stays unlocked
- **THEN** the profile is still open

### Requirement: 8.13 The screen locks with the engine
The screen SHALL replace a profile's figures with the locked screen within 5 seconds of the engine closing that profile.

**Rationale:** Figures already drawn would otherwise stay readable after the engine has let go of them.
**Traces to:** 8
**Verified by:** Test: `ui/src/App.test.tsx::shows the locked screen once the engine has closed the profile`

#### Scenario: The engine closes the profile
- **WHEN** the engine closes `home` while the screen is showing it
- **THEN** within 5 seconds the screen shows that `home` is locked and 0 of its figures

#### Scenario: The password is typed on the locked screen
- **WHEN** the right password is typed on the locked screen
- **THEN** the screen shows the profile again

### Requirement: 8.14 The owner can lock the app
The app SHALL close the open profile when the owner chooses Lock in the header.

**Traces to:** 8
**Verified by:** Test: `tests/test_sign_in.py::test_lock_closes_the_profile`, `ui/src/components/AppHeader.test.tsx::offers Lock while a profile is open`

#### Scenario: Lock is chosen
- **WHEN** the owner chooses Lock while `home` is open
- **THEN** the engine closes `home` and the screen shows that `home` is locked

#### Scenario: A profile is open
- **WHEN** any screen of an open profile is shown
- **THEN** its header offers Lock

### Requirement: 8.15 The demo profile opens with a published password
The app SHALL protect the `demo` profile with the password `household-demo`, which the project's documents publish.

**Rationale:** Its data is invented, so developers, tests and the owner can open it without a secret.
**Traces to:** 8, 3
**Verified by:** Test: `tests/test_demo_profile.py::test_demo_opens_with_the_published_password`

#### Scenario: The demo profile is built
- **WHEN** the demo profile is built
- **THEN** it opens with the password `household-demo`

#### Scenario: A developer starts the app with the demo switch
- **WHEN** the app is started with `uv run household --demo`
- **THEN** the demo profile is open without a password being typed

#### Scenario: The demo profile is chosen on the sign-in screen
- **WHEN** `demo` is the profile chosen on the sign-in screen
- **THEN** the screen states the demo password under the password field

### Requirement: 8.16 Passwords and keys reach no file
The app SHALL write each password and each recovery key to 0 files.

**Rationale:** A profile's file holds only locked copies of its own key; the words that open them exist in memory while they are being used.
**Traces to:** 8, 2
**Verified by:** Test: `tests/test_protection.py::test_passwords_and_keys_reach_no_file`

#### Scenario: A profile is created, opened and reset
- **WHEN** a profile is created, opened, reset with its recovery key and opened again, and the data folder and the engine's output are searched for both passwords and the key
- **THEN** 0 matches are found
