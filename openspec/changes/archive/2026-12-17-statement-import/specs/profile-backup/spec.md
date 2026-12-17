## MODIFIED Requirements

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
