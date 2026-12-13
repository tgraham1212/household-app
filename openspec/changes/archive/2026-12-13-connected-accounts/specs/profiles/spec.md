# Spec Delta

## MODIFIED Requirements

### Requirement: 3.5 The demo profile is synthetic and repeatable
The app SHALL build the `demo` profile from generated data that is identical on every run with the same seed number.

**Rationale:** Tests and screenshots need data that is realistic, safe to publish and stable.
**Traces to:** 3, 2
**Verified by:** Test: `tests/test_demo_profile.py::test_seed_is_repeatable`

#### Scenario: The demo profile is built twice
- **WHEN** the demo profile is built 2 times with seed 1
- **THEN** both builds hold the same accounts, transactions, positions and balance records

#### Scenario: The demo profile is inspected
- **WHEN** the demo profile is built
- **THEN** it holds at least 5 accounts, among them 1 investment account with at least 4 positions and 1 loan, at least 12 months of transactions and at least 12 months of balance records, all generated
