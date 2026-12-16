## MODIFIED Requirements

### Requirement: 11.26 Net worth is what is held less what is owed
The app SHALL take net worth today as the sum of each account's latest balance, counting credit cards and loans as owed and every other kind as held, plus each property's value, and name any account or property left out because its balance or value is not known.

**Rationale:** Net worth is the one figure that sums up every account; the home is most of it.
**Traces to:** 11, 10, 4, 13
**Verified by:** Test: `tests/test_overview.py::test_net_worth`

#### Scenario: Five accounts
- **WHEN** checking holds 2,000.00, savings 11,000.00 and investments 150,000.00 USD, and the card owes 1,200.00 and the loan 270,000.00 USD
- **THEN** net worth is −108,200.00 USD

#### Scenario: A balance not given
- **WHEN** an account's latest balance was not given
- **THEN** net worth leaves that account out and the Overview names it

#### Scenario: A home and its mortgage
- **WHEN** checking holds 2,000.00 USD, the home is valued at 431,500.00 USD and the mortgage owes 186,411.00 USD
- **THEN** net worth is 247,089.00 USD

#### Scenario: A property with no value yet
- **WHEN** a property takes its value from RentCast and holds no estimate
- **THEN** net worth leaves it out and the Overview names it
