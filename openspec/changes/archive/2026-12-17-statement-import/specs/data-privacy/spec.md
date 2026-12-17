## ADDED Requirements

### Requirement: 2.19 An imported file leaves only its transactions behind
The app SHALL keep, from an imported OFX file, only its transactions and each import's account, days, count and balance check inside the encrypted profile, storing 0 copies of the file and 0 full account numbers.

**Rationale:** A bank's file holds the full account number and the bank's routing details; the app needs neither, and the owner keeps the file wherever they choose.
**Traces to:** 2, 10.18
**Verified by:** Test: `tests/test_statement_import.py::test_file_not_kept`

#### Scenario: After an import
- **WHEN** a file holding account number 000123454410 is imported into Everyday Checking
- **THEN** the profile holds the file's transactions and its import, the text 000123454410 appears nowhere in the profile, and no file is written but the profile and its safety copy

#### Scenario: The file's text in the request
- **WHEN** the page sends the file's text to the engine
- **THEN** the engine reads it in memory and keeps no copy once the import is answered
