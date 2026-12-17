# categories Specification

## Purpose

Gives every transaction one of the owner's categories, each belonging to a group, from the
owner's own changes, the owner's vendor rules or the bank's label, and keeps those choices
in the profile across refreshes.

## Requirements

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

### Requirement: 11.2 Each group counts as spending, income or not counted
The app SHALL hold for each group of categories whether it counts as spending, income or not counted, every category in a group counting as its group does, and leave transactions in a not-counted group out of every spending and income total.

**Rationale:** Paying the card and moving money to savings are transfers; counting them would show the same money spent twice.
**Traces to:** 11, 4
**Verified by:** Test: `tests/test_categories.py::test_counts_as`

#### Scenario: A card payment
- **WHEN** a month holds 2,000.00 USD of card purchases in spending groups and a 2,000.00 USD payment in Transfers › Card payments, a not-counted group
- **THEN** that month's spending is 2,000.00 USD

#### Scenario: A group changes what it counts as
- **WHEN** the owner changes the group Subscriptions from spending to not counted
- **THEN** the transactions of its 5 categories leave every spending total, and every other group's totals are unchanged

### Requirement: 11.3 A profile starts with groups and categories
The app SHALL give a new profile 16 starting groups holding 77 categories, in the order listed in the scenario below: 14 groups counting as spending, then Income counting as income and Transfers counting as not counted.

**Rationale:** The owner starts from a working two-tier list, adapted from a common household budget list, and changes it rather than building one first.
**Traces to:** 11
**Verified by:** Test: `tests/test_categories.py::test_starting_categories`

#### Scenario: The starting list
- **WHEN** a profile created in this version is opened for the first time
- **THEN** Housing holds Mortgage/rent, Property taxes, HOA/common charges, Home insurance, Maintenance & repairs, Cleaning services, Furniture & household
- **AND** Utilities holds Electricity, Gas/oil, Water & sewer, Trash, Phone, Internet, Cable
- **AND** Food holds Groceries, Dining out, Fast food & coffee
- **AND** Transportation holds Car payment/lease, Fuel, Auto insurance, Repairs, Parking & tolls, Public transit, Taxi & rideshare, Registration & fees, Tickets
- **AND** Health holds Health insurance, Doctor & dentist, Pharmacy, Gym, Life insurance
- **AND** Personal care holds Clothing, Dry cleaning, Personal supplies, Salon & barber, Spa & nails
- **AND** Entertainment holds Games, Movies, Concerts & shows, Books, Hobbies, Sports, Outdoor recreation, Travel & vacation
- **AND** Subscriptions holds News & magazines, Streaming TV, Music, Memberships & dues, Software & storage
- **AND** Kids & education holds Childcare & babysitting, Tuition & school fees, School supplies
- **AND** Pets holds Pet supplies, Vet
- **AND** Giving holds Gifts, Charity, Religious donations, Holidays
- **AND** Taxes & advisors holds Federal tax, State & local tax, Lawyer, Accountant & tax prep, Financial advisor
- **AND** Debt payments holds Student loan, Personal loan
- **AND** Fees & other holds Bank fees, Postage, Other
- **AND** Income holds Paycheck, Interest, Dividends, Refunds, Other income
- **AND** Transfers holds To savings, To investments, Card payments, Between my accounts

#### Scenario: A profile made before this version
- **WHEN** a profile created before this version is opened
- **THEN** it gains the 16 starting groups and 77 categories, and its transactions keep every value they held

### Requirement: 11.4 The bank's labels start matched to the starting categories
The app SHALL match each bank label on the written list of starting matches to its starting category, and leave every other bank label unmatched until the owner matches it.

**Rationale:** Most labels have an obvious home; a label with none is better sorted by the owner than guessed at.
**Traces to:** 11, 11.1
**Verified by:** Test: `tests/test_categories.py::test_starting_label_matches`

#### Scenario: A grocery purchase
- **WHEN** a transaction arrives with the bank label `FOOD_AND_DRINK_GROCERIES`
- **THEN** its category is Groceries, in the group Food

#### Scenario: A label with no starting match
- **WHEN** a transaction arrives with the bank label `GENERAL_MERCHANDISE_SUPERSTORES` and nothing else applies
- **THEN** its category is "To sort", and the label is listed in Settings › Categories as unmatched

### Requirement: 11.5 A transaction's vendor is the same name for each visit
The app SHALL name each transaction's vendor by the merchant name the bank gives, or by its description with store numbers and other runs of 3 or more digits removed, so that 2 visits to one shop share 1 vendor.

**Rationale:** Rules and recurring items are kept per vendor, and a store number would split one shop into many.
**Traces to:** 11, 11.6
**Verified by:** Test: `tests/test_categories.py::test_vendor_names`

#### Scenario: Two store numbers
- **WHEN** 2 transactions with no merchant name read `CORNER MARKET #0412` and `Corner Market #0388`
- **THEN** both have the vendor "Corner Market"

#### Scenario: A merchant name is given
- **WHEN** a transaction has the merchant name `Harbor Grill` and the description `SQ *HARBOR GRILL 8841`
- **THEN** its vendor is "Harbor Grill"

### Requirement: 11.6 A vendor rule applies to every transaction of that vendor
The app SHALL apply a rule the owner sets for a vendor to every transaction of that vendor, earlier and later, apart from transactions the owner changed one by one, and say before saving how many transactions it changes.

**Rationale:** The owner sorts a vendor once, and sees the reach of the rule before making it.
**Traces to:** 11, 11.1
**Verified by:** Test: `tests/test_categories.py::test_vendor_rule_applies_every_time`

#### Scenario: Every time for Corner Market
- **WHEN** Corner Market has 24 transactions in Personal supplies, 1 of them changed by the owner to Dining out, and the owner chooses Groceries every time for Corner Market
- **THEN** the app first says that 22 other transactions change too, and after saving 23 are in Groceries and 1 stays in Dining out

#### Scenario: A later transaction
- **WHEN** a refresh brings a new Corner Market transaction after that rule was set
- **THEN** its category is Groceries

#### Scenario: The rule is removed
- **WHEN** the owner removes the Corner Market rule
- **THEN** its transactions take their category from the next step of requirement 11.1

### Requirement: 11.7 The owner's choices are kept across refreshes
The app SHALL keep the owner's changes to transactions, vendor rules, label matches and recurring decisions when a refresh reads or rewrites transactions, including when a pending transaction is replaced by its posted form.

**Rationale:** A choice that a refresh undoes is a choice the owner has to make again.
**Traces to:** 11, 11.1, 10.7
**Verified by:** Test: `tests/test_refresh.py::test_owner_category_is_kept`

#### Scenario: A changed transaction is read again
- **WHEN** the owner changed a transaction to Dining out and a refresh reads that transaction again with a new description
- **THEN** its category is still Dining out

#### Scenario: A pending transaction posts
- **WHEN** the owner changed a pending transaction to Dining out and a refresh replaces it with its posted form
- **THEN** the posted transaction's category is Dining out

### Requirement: 11.8 The owner's choices stay in the profile
The app SHALL store the owner's groups, categories, changes, rules, label matches and recurring decisions in the open profile alone, making 0 requests outside the PC when they are made.

**Rationale:** Sorting is the owner's own bookkeeping; nothing about it is sent to a bank, which keeps the app read-only.
**Traces to:** 11, 1, 5.3, 2
**Verified by:** Test: `tests/test_categories.py::test_choices_stay_in_the_profile`

#### Scenario: The owner sets a vendor rule
- **WHEN** the owner sets a vendor rule while the Plaid stand-in counts requests
- **THEN** the stand-in receives 0 requests, and the rule is read back after the profile is locked and opened again

### Requirement: 11.9 Settings lists groups, categories, vendor rules and bank labels
The Settings › Categories view SHALL list the groups in the owner's order with what each counts as and its categories, each category of a spending group with its Essential or Discretionary and Everyday settings and a way to change each, the vendor rules with how many transactions each covers and a way to remove each, and every bank label seen in the last 12 months with its matched category.

**Traces to:** 11, 7
**Verified by:** Test: `ui/src/screens/CategoriesScreen.test.tsx::lists groups, categories, vendor rules and bank labels`, `ui/src/screens/CategoriesScreen.test.tsx::changes a category's essential and everyday settings`

#### Scenario: The view is opened
- **WHEN** the profile holds the 16 starting groups, 4 vendor rules and 19 bank labels seen in the last 12 months
- **THEN** the view lists 16 groups with their 77 categories, 4 rules each with Remove, and 19 labels each with its category or "To sort"

#### Scenario: A category is added
- **WHEN** the owner adds the category Grooming to the group Pets
- **THEN** Grooming is listed last in Pets and can be chosen for any transaction, rule or label

#### Scenario: A group is moved
- **WHEN** the owner moves Health above Transportation
- **THEN** Health is listed before Transportation everywhere groups are listed

#### Scenario: A name already used
- **WHEN** the owner adds or renames a group to `food` while Food exists, or a category to `groceries` while Groceries exists
- **THEN** the app refuses and says the name is already used

#### Scenario: A category's settings are changed
- **WHEN** the owner switches Dining out to Essential and turns Everyday off for it
- **THEN** the view shows Dining out as Essential and not Everyday, and the change is kept

#### Scenario: Groups that are not spending
- **WHEN** the view lists the groups Income and Transfers
- **THEN** their categories show no Essential or Everyday settings

### Requirement: 11.28 Each spending category is Essential or Discretionary, and Everyday or not
The app SHALL hold for each category whether it is Essential or Discretionary and whether it is Everyday, starting each starting category from the written list.

**Rationale:** Projections split spending into what must be paid and what could be cut, and into spending that comes all month or not.
**Traces to:** 11, 14, 11.8
**Verified by:** Test: `tests/test_categories.py::test_essential_and_everyday`

#### Scenario: The starting categories
- **WHEN** a new profile is created
- **THEN** of its 68 spending categories, 38 are Essential, among them Groceries, Mortgage/rent and Fuel, and 30 Discretionary, among them Dining out and Furniture & household; and 10 are Everyday, among them Groceries, Dining out and Fuel

#### Scenario: A profile from before this change
- **WHEN** a profile created before this change is opened
- **THEN** each of its starting categories takes the values on the written list, matched by name, and every other category is Discretionary and not Everyday

#### Scenario: The owner changes a category
- **WHEN** the owner marks Gym Essential and Pharmacy Everyday
- **THEN** both are kept after the profile is closed and opened again, and the projections count them so

#### Scenario: A category the owner adds
- **WHEN** the owner adds the category Grooming to the group Pets
- **THEN** Grooming is Discretionary and not Everyday until the owner changes it
