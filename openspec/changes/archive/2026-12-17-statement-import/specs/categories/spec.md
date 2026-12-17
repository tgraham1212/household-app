## MODIFIED Requirements

### Requirement: 11.1 Each transaction takes the first category that applies
The app SHALL give each transaction one category, taken from the first of these that applies: the owner's change to that transaction, the owner's rule for its vendor, the owner's category matched to the bank's label, for a transaction from an imported file the category its vendor has most often among the owner's transactions not from a file, or else "To sort".

**Rationale:** The bank's labels are not always right, so the owner's choices come first, and a transaction nothing applies to waits for the owner. A file gives no bank label, so an imported payment to a vendor the owner already knows takes the category that vendor usually has rather than waiting to be sorted (decided with the owner, 2026-12-17).
**Traces to:** 11, 4, 10.18
**Verified by:** Test: `tests/test_categories.py::test_first_category_that_applies`, `tests/test_categories.py::test_imported_vendor_usual_category`

#### Scenario: The owner changed this transaction
- **WHEN** a transaction's bank label is matched to Personal supplies, its vendor has a rule for Groceries, and the owner changed this transaction to Dining out
- **THEN** its category is Dining out

#### Scenario: A vendor rule and a bank label
- **WHEN** a transaction's bank label is matched to Personal supplies and its vendor has a rule for Groceries
- **THEN** its category is Groceries

#### Scenario: Only the bank's label
- **WHEN** a transaction's bank label is matched to Electricity and nothing else applies
- **THEN** its category is Electricity, in the group Utilities

#### Scenario: Nothing applies
- **WHEN** a transaction has no bank label, or a label matched to no category, and nothing else applies
- **THEN** its category is "To sort"

#### Scenario: An imported payment to a known vendor
- **WHEN** an imported payment to Maple Street Market has no vendor rule, and of the owner's 20 transactions with Maple Street Market not from a file, 17 are in Groceries and 3 in Household supplies
- **THEN** its category is Groceries

#### Scenario: An imported payment to a vendor seen only in files
- **WHEN** an imported payment's vendor appears in no transaction that is not from a file
- **THEN** its category is "To sort"

#### Scenario: A tie
- **WHEN** a vendor's transactions not from a file are 4 in Groceries and 4 in Dining out, and the latest of them is in Dining out
- **THEN** an imported payment to that vendor is in Dining out
