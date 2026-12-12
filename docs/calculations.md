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

The screen writes full amounts by the same Display formula, in `ui/src/format/money.ts`,
from the whole minor units the engine sends. It uses a true minus sign (`−`) where the
engine's text uses a hyphen. A test (`tests/test_money.py`) fails if the screen's list of
currency decimal places or symbols differs from the engine's.

## Calc 2: Whole-unit display

**Module:** `ui/src/format/money.ts`

**Formula:**

- `whole = |minor| ÷ 10^d` rounded down, and `remainder = |minor| − whole × 10^d`, where `d`
  is the currency's number of decimal places (Calc 1).
- If `remainder × 2 ≥ 10^d`, the figure shown is `whole + 1`; otherwise it is `whole`.
- A minus sign goes in front when `minor` is below zero and the figure shown is not 0.

**Data sources:** Whole minor units and a currency code, as sent by the engine.

**Description:** Dense tables show amounts in whole currency units, without cents, so more
figures fit and columns are easier to scan. $1,234.56 is shown as `1,235`. The amount is
rounded to the nearest whole unit, and an amount exactly halfway (such as $1,234.50) rounds
away from zero, to `1,235`; −$1,234.50 becomes `−1,235`. The exact amount is never lost:
pointing at a whole-unit figure shows it in full.

**Assumptions:**

- Rounding is for display only. Stored amounts, sums and every other calculation use the
  exact minor units; nothing is ever calculated from a rounded figure.
- A total row shows the exact total, rounded. Because each row is rounded on its own, a
  column of rounded figures can differ from its rounded total by 1 or 2 units. The exact
  amounts behind every figure always add up.
- Halves round away from zero (not to the nearest even number) because that is the rule most
  people expect from a bank statement.
- The whole number is split with a remainder first, then a division of an exactly divisible
  number, because dividing first can be off by 1 for amounts near the largest whole number
  the screen can hold (about 90 trillion US dollars).
- A currency with no minor units (Japanese yen, Korean won) has nothing to round.
