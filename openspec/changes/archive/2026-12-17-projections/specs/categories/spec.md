## ADDED Requirements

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

## MODIFIED Requirements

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
