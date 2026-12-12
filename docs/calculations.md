# Calculations

Every formula and calculation in the app is described here in plain language, so that any
figure on screen can be traced to how it was produced without reading code.

Each section gives the module that holds the code, the formula, where its data comes from,
a plain-English description, and the assumptions and decisions behind it. A change that
alters a calculation updates its section in the same change. The check
`tests/test_calculations_doc.py` fails when a calculation module has no section here.

Other documents refer to these sections as "Calc 1", "Calc 2" and so on. Numbers are never
reused.

## Calc 1: Money

**Module:** `engine/household/money.py`

**Formula:**

- Stored value: `minor = amount × 10^d`, where `d` is the number of decimal places the
  currency uses (2 for most currencies, 0 for Japanese yen and Korean won, 3 for Bahraini
  and Kuwaiti dinar).
- Sum: `total = minor₁ + minor₂ + … + minorₙ`, as whole numbers.
- Display: the whole part is `|minor| ÷ 10^d` rounded down, the fraction is the remainder,
  written with exactly `d` digits; a minus sign goes in front when `minor` is below zero.

**Data sources:** Amounts arrive as text from imported data (for example `1,234.56`) or as
whole minor units already stored in a profile database.

**Description:** An amount of money is held as a whole number of the currency's smallest
unit, together with the currency's 3-letter code. $1,234.56 is held as 123456 cents with the
code USD. Adding and subtracting whole numbers is exact, so totals never drift by a fraction
of a cent. Amounts are turned back into text only when shown.

**Assumptions:**

- Fractional (floating point) numbers are refused outright, because they cannot represent
  most cent values exactly.
- Text with more decimal places than the currency allows (for example `1.234` US dollars) is
  refused instead of rounded. No rounding happens anywhere in this module.
- Amounts in different currencies cannot be added or subtracted. Currency conversion, when it
  is needed, will be its own calculation with its own section.
- Negative amounts are money going out; positive amounts are money coming in.
