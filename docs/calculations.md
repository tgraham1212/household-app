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
- An amount that arrives as a number instead of text is read by Calc 3.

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

## Calc 3: Records from connected institutions

**Module:** `engine/household/connections/convert.py`, with the amount rule in
`engine/household/money.py` (`Money.from_decimal_number`)

**Formula:**

- Amount to minor units: write the received number in its shortest form (19.99, not
  19.989999999999998), then `minor = that number × 10^d`, where `d` is the currency's
  number of decimal places (Calc 1). If digits remain after the decimal point, round to the
  nearest whole number; exactly half goes to the even neighbour (234.5 becomes 234, 235.5
  becomes 236).
- Transaction and investment activity amounts: `stored = −minor`.
- Balances, position values, cost basis, statement balances and payments:
  `stored = minor`.
- Quantity, unit price and interest rate: the number's shortest written form, kept as text
  with no rounding (12.3456 stays `12.3456`).

**Data sources:** The answers Plaid gives for accounts, transactions, positions, investment
activity and card and loan details (`docs/connected-accounts.md`).

**Description:** Institutions send amounts as fractional numbers. A computer cannot hold
most of those exactly: 19.99 is held as 19.989999999999998. The shortest way of writing the
held number that still reads back as the same number is `19.99`, which is what the
institution meant, so that written form is what becomes 1999 cents. From there on the amount
is a whole number and Calc 1 applies.

Plaid writes money leaving an account as a positive number. This app writes it as negative
(Calc 1), so transaction and investment activity amounts have their sign turned. A purchase
of 19.99 is stored as −1999; a paycheck Plaid gives as −2850 is stored as 285000; buying
shares for 250.25 is stored as −25025.

A balance keeps the institution's meaning. For a checking or investment account it is what
the account holds. For a credit card or a loan it is what is owed, stored as a positive
figure; the account's kind says that it is a debt.

Shares and unit prices are not money and often have more than two decimal places, so they
are kept as exact text and never rounded. A position's value and cost basis are money and
become minor units.

An account's kind comes from the institution's type and subtype:

| Reported type | Reported subtype | Kind in the app |
|---|---|---|
| depository | checking | checking |
| depository | savings, money market, cd | savings |
| depository | anything else | other |
| credit | any | credit card |
| loan | any | loan |
| investment, brokerage | any | investment |
| anything else | any | other |

**Assumptions:**

- A value the institution did not give is stored as "not given" (empty), never as 0. A fee
  given as 0 is stored as 0.
- An amount whose currency has no 3-letter ISO code (Plaid's "unofficial" currencies, such
  as a cryptocurrency) is stored as not given, and the record is kept.
- Half-to-even rounding applies only where an institution sends more decimal places than the
  currency has, which is rare. It is chosen because it does not push totals up or down over
  many amounts.
- Card and loan details carry no currency of their own; they take the currency of the
  account they belong to.
- For a credit card with several interest rates, the purchase rate is the one kept.
- A transaction's date is the date it posted. The date of the purchase is kept beside it
  when the institution gives one.
- The reported type and subtype are always stored. The kind follows them unless the owner
  has set the kind by hand (`docs/connected-accounts.md`).
- A record that cannot be read (an amount sent as text, a missing date or id) is skipped and
  counted; it is never guessed at.

## Calc 4: Vendor names

**Module:** `engine/household/calculations/vendors.py`

**Formula:**

- If the institution gives a merchant name: `vendor = merchant`, with runs of spaces made
  one.
- Otherwise, from the description: remove a card processor's tag at the start (`SQ *`,
  `TST*`, `PAYPAL *`, `SP *`), then `#` with the digits after it, then every run of 3 or
  more digits; make runs of spaces one; remove spaces and punctuation at the end. If what
  is left is all in capitals, write each word with one capital letter.
- `key = vendor` folded to lower case.

**Data sources:** Each transaction's merchant name and description, as stored from the
institution (Calc 3).

**Description:** Many shops put a store number or a till number in the description, so
the same shop reads differently on each visit: `CORNER MARKET #0412` and
`Corner Market #0388`. Removing the numbers leaves "Corner Market" both times, so the two
visits share one vendor. Payments taken through a card processor carry its tag in front,
`SQ *HARBOR GRILL 8841`, which is removed in the same way. When the institution gives the
merchant's name it is used as it is, since it is already the same on each visit.

The owner's "every time" rules and recurring marks are kept by the key, so a rule set on
"Corner Market" also applies to "CORNER MARKET".

**Assumptions:**

- One or two digits are kept, since they are often part of a name ("7 Eleven",
  "Studio 54"). Three or more are taken to be a store, till or reference number.
- Writing each word with one capital letter can be wrong for a few names ("At&T" for
  AT&T). It changes only how the name is shown, never which vendor it is.
- If cleaning leaves nothing (a description of digits only), the description itself is
  the vendor.
- Two different shops that differ only by a store number become one vendor. This is
  rare, and the owner can change any one transaction's category.
