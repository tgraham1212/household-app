# profile-backup Specification

## Purpose

Keeps each profile recoverable: a save either happens completely or leaves the earlier file,
copies are kept on this PC and in a backup folder, and a profile can be restored from a copy
or opened on another PC.

## Requirements

### Requirement: 9.1 A save replaces the file whole
The app SHALL replace a profile's file in one step, so that the file on disk is at every moment either the complete earlier version or the complete new one.

**Rationale:** The whole profile is rewritten on each save; a save cut off half-way must not leave half a file.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_interrupted_save_leaves_the_earlier_file`

#### Scenario: A save is cut off before it finishes
- **WHEN** the app is stopped after the new version is written beside the file and before the file is replaced
- **THEN** the profile opens with its password and holds the earlier version

#### Scenario: The next sign-in after a cut-off save
- **WHEN** the profile is next opened
- **THEN** the unfinished file left beside it is removed

### Requirement: 9.2 A save that cannot be written is refused
The app SHALL try a save again for up to 3 seconds when Windows refuses to replace the file, and then refuse the change that caused it.

**Rationale:** Windows refuses while another program, such as a virus scanner, has the file open; a change is either on disk or did not happen.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_blocked_save_is_retried_then_refused`

#### Scenario: The file is released within 3 seconds
- **WHEN** another program holds the profile's file open for 1 second during a save
- **THEN** the save succeeds and the change is on disk

#### Scenario: The file stays held
- **WHEN** another program holds the profile's file open for longer than 3 seconds during a save
- **THEN** the change is refused with a message, the file on disk is the earlier version, and the open profile again matches it

### Requirement: 9.3 One running copy of the app holds a profile
The app SHALL let 1 running engine at a time open a profile.

**Rationale:** Two engines each rewriting the whole file would silently undo each other's changes.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_second_engine_is_refused`

#### Scenario: A second engine opens the same profile
- **WHEN** `home` is open in one engine and a second engine is given its password
- **THEN** the second is refused with a message that the profile is open in another copy of the app

#### Scenario: The first engine ends abruptly
- **WHEN** the first engine is ended by force and a second engine is then given the password
- **THEN** the profile opens in the second

### Requirement: 9.4 A safety copy precedes each bulk rewrite
The app SHALL copy a profile's file to the safety folder on this PC before each operation that rewrites the profile in bulk.

**Rationale:** The operations are a password reset, a new recovery key, a restore, an upgrade of the database layout, a refresh from connected institutions, and an import of a bank's file or its removal.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_safety_copy_before_a_bulk_rewrite`, `tests/test_statement_import.py::test_safety_copy_before_import`

#### Scenario: A password is reset
- **WHEN** the password of `home` is reset
- **THEN** the safety folder gains 1 copy that opens with the earlier password

#### Scenario: The safety copy cannot be made
- **WHEN** the safety folder cannot be written to
- **THEN** the operation is refused with a message and the profile's file is unchanged

#### Scenario: A refresh stores new data
- **WHEN** a refresh of `home` reads at least 1 new or changed record
- **THEN** the safety folder gains 1 copy holding the profile as it was before the refresh

#### Scenario: A refresh finds nothing new
- **WHEN** a refresh of `home` reads nothing that differs from what is stored
- **THEN** the safety folder gains 0 copies and the profile's file is unchanged except for the time of the refresh

#### Scenario: A file is imported
- **WHEN** an import adds at least 1 transaction to `home`, or an import is removed
- **THEN** the safety folder gains 1 copy holding the profile as it was before

#### Scenario: An import adds nothing
- **WHEN** an import is refused or adds 0 transactions
- **THEN** the safety folder gains 0 copies and the profile's file is unchanged

### Requirement: 9.5 The 10 newest safety copies are kept
The app SHALL keep the 10 newest safety copies of each profile.

**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_ten_safety_copies_are_kept`

#### Scenario: An eleventh safety copy is made
- **WHEN** a profile has 10 safety copies and another is made
- **THEN** the folder holds 10 copies and the oldest of the earlier 10 is gone

### Requirement: 9.6 A backup copy is made at sign-in
The app SHALL copy a profile's file to the backup folder at each sign-in at which the file differs from the newest copy there.

**Rationale:** A file that has just opened with its password is known to be good; copying then keeps damaged files out of the backups.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_backup_copy_at_sign_in`

#### Scenario: The profile changed since the last copy
- **WHEN** `home` is opened and its file differs from the newest copy in the backup folder
- **THEN** the backup folder gains 1 copy identical to the file

#### Scenario: The profile is unchanged
- **WHEN** `home` is opened and its file is identical to the newest copy
- **THEN** the backup folder gains 0 copies

### Requirement: 9.7 One backup copy a day is kept for 30 days
The app SHALL keep, for each profile, only the newest backup copy of each day, for the 30 newest days on which copies were made, so a later copy on the same day replaces the earlier one.

**Rationale:** A refresh now starts at every sign-in and unlock (10.30), so the file changes before nearly every sign-in. Keeping the 30 newest copies would then reach back only a few days; one a day keeps a month.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_one_backup_copy_a_day_is_kept`

#### Scenario: A second sign-in on the same day
- **WHEN** a profile has a backup copy made this morning and a copy is made this afternoon
- **THEN** the folder holds this afternoon's copy and not this morning's

#### Scenario: A thirty-first backup copy is made
- **WHEN** a profile has copies from 30 different days and a copy is made on a new day
- **THEN** the folder holds 30 copies, one for each of the 30 newest days, and the oldest day's copy is gone

### Requirement: 9.8 A missed backup is reported
The app SHALL report, on the screen of the open profile, each sign-in at which no backup copy could be made.

**Rationale:** A backup that silently stops is worse than none, because it is trusted.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_missed_backup_is_reported`, `ui/src/App.test.tsx::shows when the last backup was made or why it was missed`

#### Scenario: The backup folder cannot be reached
- **WHEN** `home` is opened while the backup folder's drive is absent
- **THEN** the profile opens, and the screen states that the backup was not made and names the folder

#### Scenario: No backup folder is set
- **WHEN** `home` is opened and no backup folder has been set
- **THEN** the profile opens, and the screen states that no backup folder is set

#### Scenario: The backup was made
- **WHEN** `home` is opened and the copy is made or already current
- **THEN** the screen states the date and time of the newest backup copy

### Requirement: 9.9 A profile is restored from a copy
The app SHALL restore a profile from a safety or backup copy once that copy has opened with its password or recovery key.

**Rationale:** Proving the copy opens before anything is replaced means a restore cannot make matters worse.
**Traces to:** 9
**Verified by:** Test: `tests/test_backup.py::test_restore_from_a_copy`

#### Scenario: A good copy
- **WHEN** `home` is restored from a copy and the copy's password is given
- **THEN** `home` holds the copy's accounts and transactions, and the file it replaced is in the safety folder

#### Scenario: A damaged copy
- **WHEN** a restore is asked for from a copy that does not open
- **THEN** the restore is refused and the profile's file is unchanged

#### Scenario: The profile is open
- **WHEN** a restore of `home` is asked for while `home` is open in a running copy of the app
- **THEN** the restore is refused with a message to lock or close the app first

### Requirement: 9.10 A profile opens on another PC
A profile file made on one PC SHALL open on another PC with its password or its recovery key.

**Rationale:** The owner wants to be able to move the app; nothing needed to open the file may live only on the first PC.
**Traces to:** 9, 3
**Verified by:** Test: `tests/test_protection.py::test_profile_made_on_another_pc_opens`

#### Scenario: A file made on the owner's PC is opened elsewhere
- **WHEN** a profile file of invented data, made on the owner's PC and kept with the tests, is opened on GitHub's machine with its password
- **THEN** it opens and holds the accounts it was made with

#### Scenario: The recovery key is used elsewhere
- **WHEN** the same file's recovery key is used on that machine to set a new password
- **THEN** the new password opens the profile

#### Scenario: A later version of the app reads the file
- **WHEN** a later version of the app opens that same file
- **THEN** it opens, so files of format 1 stay readable
