# Spec Delta

## MODIFIED Requirements

### Requirement: 2.2 Data file types are ignored by version control
The repository SHALL ignore profile, database, statement and export file types (`*.household`, `*.db`, `*.sqlite*`, `*.csv`, `*.ofx`, `*.qfx`, `*.qif`, `*.xlsx`, `*.pdf`, `.env*`).

**Rationale:** A second safeguard in case a data file is copied into the project folder by hand.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_data_file_types_are_ignored`

#### Scenario: A statement file is dropped into the project folder
- **WHEN** a file named `statement.csv` is placed anywhere in the project folder
- **THEN** version control lists it as ignored

#### Scenario: A profile file is dropped into the project folder
- **WHEN** a file named `home.household` is placed anywhere in the project folder
- **THEN** version control lists it as ignored

## ADDED Requirements

### Requirement: 2.11 Backup copies live outside the project folder
The app SHALL refuse a backup folder that is inside the project folder.

**Rationale:** Backup copies are profile files; the rule that keeps profiles out of version control's reach applies to them too.
**Traces to:** 2, 9
**Verified by:** Test: `tests/test_privacy.py::test_backup_folder_is_outside_project`

#### Scenario: The backup folder is set to a place inside the project
- **WHEN** the backup folder is set to a folder inside the project folder
- **THEN** the setting is refused with a message naming the problem, and the earlier setting stays

#### Scenario: The backup folder is set to another drive
- **WHEN** the backup folder is set to a folder outside the project folder
- **THEN** the setting is kept

### Requirement: 2.12 The window keeps nothing that was typed
The window's browser part SHALL keep 0 of the values typed into the app's screens once the window has closed.

**Rationale:** A browser remembers what is typed into forms, in a file of its own; a recovery key kept there would undo the encryption.
**Traces to:** 2, 8
**Verified by:** Test: `tests/test_window_e2e.py::test_typed_values_are_not_kept`

#### Scenario: Values are typed and the window is closed
- **WHEN** a marker value is typed with the keyboard into each field of the sign-in and reset screens, each is sent, and the window is closed
- **THEN** the browser part's folder holds 0 copies of the marker

#### Scenario: A password is typed and the window is closed
- **WHEN** a password is typed on the sign-in screen, the profile is opened, and the window is closed
- **THEN** the browser part's folder holds 0 copies of the password, and the window offered at no point to save it
