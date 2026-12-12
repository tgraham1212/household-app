# Spec Delta

## ADDED Requirements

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
