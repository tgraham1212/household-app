# Spec Delta

## ADDED Requirements

### Requirement: 4.6 Decimal amounts from outside become exact minor units
The app SHALL turn an amount received as a decimal number into whole minor units from the number's shortest written form, rounding half to even at 1 minor unit.

**Rationale:** Institutions send amounts such as 19.99 as fractional numbers, which a computer holds as 19.989999...; reading the written form gives back the cents that were meant.
**Traces to:** 4
**Verified by:** Test: `tests/test_money.py::test_decimal_numbers_become_exact_minor_units`

#### Scenario: An ordinary amount
- **WHEN** the amount 19.99 US dollars is received as a decimal number
- **THEN** it is held as 1999 minor units

#### Scenario: Many received amounts are totalled
- **WHEN** 1,000 amounts of 0.10 US dollars are received and totalled
- **THEN** the total is exactly 10000 minor units

#### Scenario: More digits than the currency has
- **WHEN** the amounts 2.345 and 2.355 US dollars are received
- **THEN** they are held as 234 and 236 minor units

#### Scenario: Something that is not a number
- **WHEN** a value that is not a finite number is received as an amount
- **THEN** it is refused with a message
