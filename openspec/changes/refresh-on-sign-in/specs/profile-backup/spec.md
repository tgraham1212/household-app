## RENAMED Requirements

- FROM: `### Requirement: 9.7 The 30 newest backup copies are kept`
- TO: `### Requirement: 9.7 One backup copy a day is kept for 30 days`

## MODIFIED Requirements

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
