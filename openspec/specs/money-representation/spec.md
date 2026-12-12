# money-representation Specification

## Purpose

Defines how monetary amounts are stored and carried through the app so that every total,
balance and report is exact. All later features that handle money build on this.

## Requirements

### Requirement: 4.1 Amounts are whole minor units with a currency
The app SHALL hold every monetary amount as a whole number of minor units together with a 3-letter currency code.

**Rationale:** Whole numbers add up exactly; fractional (floating point) numbers drift by small errors.
**Traces to:** 4
**Verified by:** Test: `tests/test_money.py::test_amount_is_integer_minor_units_with_currency`

#### Scenario: An amount of 1,234.56 US dollars
- **WHEN** the amount 1,234.56 US dollars is recorded
- **THEN** it is held as 123456 minor units with currency `USD`

#### Scenario: A fractional number is supplied
- **WHEN** an amount is created from a fractional number such as 12.34
- **THEN** the request is refused with a message

### Requirement: 4.2 Arithmetic is exact
The app SHALL add and subtract amounts of the same currency with 0 minor units of error.

**Traces to:** 4
**Verified by:** Test: `tests/test_money.py::test_sum_is_exact`

#### Scenario: Many small amounts
- **WHEN** 10 amounts of 0.10 US dollars are added
- **THEN** the total is exactly 100 minor units

#### Scenario: Two currencies
- **WHEN** an amount in `USD` is added to an amount in `EUR`
- **THEN** the request is refused with a message naming both currencies

### Requirement: 4.3 Amounts are shown from their stored value
The app SHALL format an amount for display directly from its minor units and currency.

**Traces to:** 4
**Verified by:** Test: `tests/test_money.py::test_format_from_minor_units`

#### Scenario: A positive amount
- **WHEN** 123456 minor units of `USD` are formatted
- **THEN** the text is `$1,234.56`

#### Scenario: A negative amount
- **WHEN** -500 minor units of `USD` are formatted
- **THEN** the text is `-$5.00`
