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

### Requirement: 4.4 The screen writes amounts from whole minor units
The screen SHALL produce the text of every amount from its whole minor units and currency using whole-number arithmetic.

**Rationale:** The screen receives exact amounts from the engine; turning them into text with fractional arithmetic could bring rounding errors back.
**Traces to:** 4
**Verified by:** Test: `ui/src/format/money.test.ts::formats from whole minor units`

#### Scenario: A positive amount
- **WHEN** 123456 minor units of `USD` are shown
- **THEN** the text is `$1,234.56`

#### Scenario: A negative amount
- **WHEN** -500 minor units of `USD` are shown
- **THEN** the text is `−$5.00`, written with a true minus sign

#### Scenario: A large amount
- **WHEN** 9007199254740991 minor units of `USD` are shown
- **THEN** the text is `$90,071,992,547,409.91`

### Requirement: 4.5 Whole-unit figures keep the exact amount to hand
Where the screen shows an amount in whole currency units, it SHALL round to the nearest unit, halves away from zero, and offer the exact amount on the same figure.

**Rationale:** Dense tables read better without cents; the exact amount must stay 1 step away so no figure is hidden.
**Traces to:** 4, 7
**Verified by:** Test: `ui/src/format/money.test.ts::whole-unit form rounds half away from zero`, `ui/src/components/Money.test.tsx::whole-unit figures carry the exact amount`

#### Scenario: An amount below the half
- **WHEN** 123449 minor units of `USD` are shown in whole-unit form
- **THEN** the figure reads `1,234`

#### Scenario: An amount at the half
- **WHEN** 123450 minor units of `USD` are shown in whole-unit form
- **THEN** the figure reads `1,235`

#### Scenario: A negative amount at the half
- **WHEN** -123450 minor units of `USD` are shown in whole-unit form
- **THEN** the figure reads `−1,235`

#### Scenario: The exact amount is asked for
- **WHEN** the owner points at a whole-unit figure for 123456 minor units of `USD`
- **THEN** the exact amount `$1,234.56` is shown
