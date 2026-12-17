# statement-import Specification

## Purpose

Filling in an account's history from a file the owner downloads from the bank: reading the
bank and card accounts in an OFX file, which of the owner's accounts and which days it adds
to, repeated imports, the balance check, the list of imports and removing one, and the
Settings › History view.

## Requirements

### Requirement: 10.18 The app reads the bank and card accounts in an OFX file
The app SHALL read every checking, savings and credit card account in an OFX file the owner chooses, in either of the two forms banks give (OFX 1, and OFX 2, which is XML), and import each one's transactions.

**Rationale:** Banks offer an account's history as one OFX (or QFX) file, with an id for each transaction.
**Traces to:** 10, 11
**Verified by:** Test: `tests/test_statement_import.py::test_reads_both_forms`

#### Scenario: An OFX 1 file
- **WHEN** the owner imports an OFX 1 file holding a checking account ending 4410 with 3 transactions, all older than the account's history from Plaid
- **THEN** Everyday Checking (ending 4410) gains the 3 transactions, each with its date, description and amount

#### Scenario: An OFX 2 file
- **WHEN** the owner imports the same 3 transactions written as OFX 2 (XML)
- **THEN** Everyday Checking gains the same 3 transactions

#### Scenario: A checking account and a card in one file
- **WHEN** a file holds a checking account ending 4410 and a credit card ending 7702
- **THEN** both accounts gain their transactions, and the message names each account with its number of transactions

#### Scenario: A file that is not OFX
- **WHEN** the owner chooses a file whose text is not OFX
- **THEN** the import is refused with "This is not an OFX file. Download it as OFX or QFX (Quicken) from the bank's website." and nothing changes

#### Scenario: Investment accounts only
- **WHEN** a file holds only an investment account
- **THEN** the import is refused with "This file holds only investment accounts. Only bank and card accounts are read." and nothing changes

### Requirement: 10.19 Each account in a file is matched by its last 4 digits
The app SHALL add an account's transactions in a file to the one bank or card account of the open profile whose last 4 digits match the file's account number, and name and skip each account in the file that matches none or more than one.

**Rationale:** The owner chooses only the file; the last 4 digits are what both the file and Plaid give.
**Traces to:** 10, 2.19
**Verified by:** Test: `tests/test_statement_import.py::test_accounts_matched_by_last_digits`

#### Scenario: One account matches
- **WHEN** a file's account number ends 4410 and the profile holds Everyday Checking ending 4410
- **THEN** the transactions are added to Everyday Checking

#### Scenario: One account in the file matches none
- **WHEN** a file holds accounts ending 4410 and 7731, and no account of the profile ends 7731
- **THEN** Everyday Checking gains its transactions and the message says "The account ending 7731 matches none of yours and was skipped."

#### Scenario: No account in the file matches
- **WHEN** a file holds only an account ending 7731
- **THEN** the import is refused with "No account in this file matches yours. It holds an account ending 7731." and nothing changes

#### Scenario: Two accounts share the last 4 digits
- **WHEN** a file's account ends 4410 and the profile holds two bank accounts ending 4410
- **THEN** that account is skipped and the message says "The account ending 4410 matches 2 of yours and was skipped."

### Requirement: 10.20 An import adds only days before Plaid's history
The app SHALL add a transaction from a file only when it is dated before the first transaction Plaid gave for its account, or, for an account with no transaction from Plaid, every transaction in the file.

**Rationale:** Plaid's id and the file's id for the same payment differ, so matching them could pair the wrong two; keeping each to its own days counts nothing twice.
**Traces to:** 10, 10.7
**Verified by:** Test: `tests/test_statement_import.py::test_only_days_before_plaid`

#### Scenario: The file overlaps Plaid's days
- **WHEN** Plaid's first transaction for Everyday Checking is dated 2026-10-16 and the file covers 2024-12-18 to 2026-12-15
- **THEN** the transactions dated 2024-12-18 to 2026-10-15 are added and those from 2026-10-16 on are left out

#### Scenario: Nothing older than Plaid's history
- **WHEN** every transaction in a file is dated on or after the first transaction Plaid gave for its account
- **THEN** the import is refused with "Nothing to add: every transaction in this file is on or after the day Plaid's history begins for its account." and nothing changes

#### Scenario: An account with nothing from Plaid
- **WHEN** a file's account ends 3381 and Store Card, ending 3381, holds no transaction from Plaid
- **THEN** every transaction in the file for that account is added

### Requirement: 10.21 Each transaction in a file is imported once
The app SHALL keep each transaction from a file once, identified by its account and the id the file gives it, however many times the file or a later file holding it is imported.

**Rationale:** The owner may import the same file twice, or a longer one later; figures must not double.
**Traces to:** 10, 10.7
**Verified by:** Test: `tests/test_statement_import.py::test_imported_once`

#### Scenario: The same file again
- **WHEN** a file whose 1,284 transactions were imported is imported again
- **THEN** 0 transactions are added and the message says "1,284 were imported before and were skipped."

#### Scenario: A longer file later
- **WHEN** a later file holds the same 1,284 transactions and 6 older ones
- **THEN** the 6 older ones are added

### Requirement: 10.22 Imported amounts are stored as money in and out
The app SHALL store each imported amount in whole cents with the file's currency, money leaving the account as a negative amount and money coming in as a positive amount, for bank and card accounts alike.

**Rationale:** The rest of the app reads every transaction this way (Calc 1, Calc 3), whether it came from Plaid or from a file.
**Traces to:** 10, 3
**Verified by:** Test: `tests/test_statement_import.py::test_amounts`

#### Scenario: A purchase and a paycheck
- **WHEN** a checking account's file gives a purchase of -45.10 and a paycheck of 2850.00 in USD
- **THEN** they are stored as -4510 and 285000 USD

#### Scenario: A card payment and a charge
- **WHEN** a card's file gives a charge of -19.99 and a payment of 500.00
- **THEN** they are stored as -1999 and 50000

#### Scenario: An amount that cannot be read
- **WHEN** one transaction's amount in a file is missing
- **THEN** that transaction is skipped and counted in the message, and the others are imported

### Requirement: 10.23 An import checks the file's balance
The app SHALL compare each account's closing balance in a file with the balance the app works out for that account on the file's balance date, and report whether they agree or by how much they differ, without refusing the import.

**Rationale:** A missing or doubled transaction shows as a difference; the owner learns it at once, and the import still fills the history.
**Traces to:** 10, 13.25
**Verified by:** Test: `tests/test_statement_import.py::test_balance_check`

#### Scenario: The balance agrees
- **WHEN** the file's balance for Everyday Checking on 2026-12-15 is 4,812.33 and the app works out 4,812.33 for that day
- **THEN** the message says the balance agrees with Plaid's

#### Scenario: The balance differs
- **WHEN** the file's balance is 4,812.33 and the app works out 4,799.93 for that day
- **THEN** the transactions are imported and the message says "Its balance is off by $12.40 on 15 Dec 2026, so a transaction may be missing or doubled."

#### Scenario: No balance to compare
- **WHEN** a file gives no closing balance for an account, or its date has no balance the app can work out
- **THEN** the message says the balance could not be checked

### Requirement: 10.24 Each import is listed and can be removed
The app SHALL list each import with its account, the first and last day it covers, its number of transactions and the day it was made, and remove an import's transactions, with the owner's category changes to them, when the owner removes it.

**Rationale:** An import into the wrong account, or a file the owner no longer trusts, can be taken back whole.
**Traces to:** 10, 10.21
**Verified by:** Test: `tests/test_statement_import.py::test_list_and_remove`

#### Scenario: An import is listed
- **WHEN** 1,284 transactions dated 2024-12-18 to 2026-10-15 were imported into Everyday Checking on 2026-12-17
- **THEN** the list shows Everyday Checking, 18 Dec 2024 to 15 Oct 2026, 1,284 and 17 Dec 2026

#### Scenario: An import is removed
- **WHEN** the owner removes that import, after changing the category of 3 of its transactions
- **THEN** Everyday Checking holds none of its transactions and no change made to them, and its other transactions are as they were

#### Scenario: One file, two accounts
- **WHEN** one file added to Everyday Checking and to Rewards Card
- **THEN** the list shows two imports, one for each account, and each can be removed alone

### Requirement: 10.25 Settings › History shows each account's history
The Settings › History view SHALL offer the import of an OFX file, show the message of the last import, and show each checking, savings and credit card account with a bar of the months it holds from Plaid and from imports on one time scale, the day its history begins, and a way to remove each of its imports.

**Traces to:** 10, 7
**Verified by:** Test: `ui/src/screens/HistoryScreen.test.tsx::shows each account's history and its imports`

#### Scenario: The view is opened
- **WHEN** the profile holds Everyday Checking, from Plaid since 17 Dec 2024, and Rewards Card, from Plaid since 16 Oct 2026 and imported back to 18 Dec 2024
- **THEN** each account has a row with its bar and the day its history begins, Rewards Card's bar shows the imported months in the imported colour, and Rewards Card has "Remove the import"

#### Scenario: A file is imported
- **WHEN** the owner chooses a file and presses Import
- **THEN** the message of the import shows above the accounts, and the bars show the new months

#### Scenario: The scale
- **WHEN** the earliest month any account holds is June 2024
- **THEN** the bars begin at June 2024; when every account begins later than 24 months ago, the bars begin 24 months ago

### Requirement: 10.26 An import is worked out on the PC
The app SHALL read an imported file on the PC alone, making 0 requests outside the PC, and change only the open profile.

**Rationale:** A file of the owner's transactions goes nowhere but into their encrypted profile.
**Traces to:** 10, 2, 1
**Verified by:** Test: `tests/test_statement_import.py::test_import_stays_local`

#### Scenario: An import is made
- **WHEN** the owner imports a file and removes the import again
- **THEN** 0 requests leave the PC and no file is written except the open profile and its safety copy
