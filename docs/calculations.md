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

**A vendor's history:** Beside the Register, the chosen transaction's vendor is looked up by
its key, in the same direction: money out for a payment, money in for a refund or a
deposit, so a refund at a shop is not one of the shop's visits. From those transactions:

- the count, and the date of the first;
- the usual visit, the median of the amounts as a positive figure (the mean of the two
  middle ones, to the cent, when the count is even);
- the rhythm, when the recurring finder (Calc 6) found one for that vendor and direction;
- the 12 calendar months to this one, oldest first, each with the sum of its amounts as a
  positive figure (this month so far), and their total;
- the 8 latest other transactions, newest first.

The Register can also list a vendor's transactions by its key and direction, across the
account and filter chosen: with every account and All, exactly the ones counted above.

**Assumptions:**

- One or two digits are kept, since they are often part of a name ("7 Eleven",
  "Studio 54"). Three or more are taken to be a store, till or reference number.
- Writing each word with one capital letter can be wrong for a few names ("At&T" for
  AT&T). It changes only how the name is shown, never which vendor it is.
- If cleaning leaves nothing (a description of digits only), the description itself is
  the vendor.
- Two different shops that differ only by a store number become one vendor. This is
  rare, and the owner can change any one transaction's category.

## Calc 5: The category of a transaction

**Module:** `engine/household/calculations/categories.py`

**Formula:**

- `category` = the first of these that applies:
  1. the owner's change to this transaction;
  2. the owner's rule for its vendor key (Calc 4);
  3. the match for its detailed bank label, if that label has a match row; else the match
     for its primary bank label; a match row with no category means "To sort";
  4. for a transaction from a bank's file only (Calc 20), the category its vendor key has
     most often among the owner's transactions not from a file;
  5. "To sort".
- `counts as` = the setting of the category's group: spending, income or not counted. A
  transaction still to sort counts as spending when `amount < 0` and as income otherwise.
- `spending = −Σ amount` over transactions that count as spending;
  `income = Σ amount` over transactions that count as income. Not-counted transactions are
  in neither.
- Reach of a vendor rule = the number of the vendor's other transactions, not changed by
  the owner one by one, whose category today is not the rule's category.

**Data sources:** Each transaction's merchant name, description, bank labels (the primary
and detailed labels Plaid gives, stored as `category` and `subcategory`) and the owner's
change to it; the owner's groups, categories, vendor rules and label matches, all from the
profile (`docs/cash-flow.md`).

**Description:** The bank's labels are a good start but not always right, so the owner's
own choices come first. A change to one transaction beats everything; a rule for a vendor
beats the bank's label for every visit to that vendor, earlier and later. The bank's
detailed label is more exact than its primary one, so it is tried first: `TRAVEL_FLIGHTS`
has no match of its own and takes the match of `TRAVEL`, while `TRANSFER_OUT_WITHDRAWAL`
has a match row with no category, so cash withdrawals wait in "To sort" even though
`TRANSFER_OUT` is matched.

Paying a card is a transfer: the purchases were already counted when they were made. With
2,000.00 of purchases and a 2,000.00 card payment in Transfers › Card payments, the month's
spending is 2,000.00, not 4,000.00.

A bank's file gives no label, so the new fourth step stands in for it. For each vendor
key, the posted transactions that did not come from a file are sorted by the first three
steps; the category found most often is the vendor's usual one, and in a tie the category of
the latest of them wins. A vendor seen only in files has no usual category and its rows wait
in "To sort", where a rule or a change can sort them. The step is for rows from a file only:
Plaid's transactions never take it, so no figure for them changes. A file's description
that differs from Plaid's merchant name gives a different vendor key and goes to "To sort".

**Assumptions:**

- A transaction still to sort is counted by the way the money went, so that totals are
  never short while the owner sorts. Once sorted, it counts as its group does.
- A refund in a spending category lowers that category's spending; it is not income.
- A category is found again each time it is needed, never stored, so a changed rule or
  match applies at once to every transaction.

## Calc 6: Recurring items

**Module:** `engine/household/calculations/recurring.py`, with the days ahead in
`engine/household/cashflow/recurring_ahead.py`

**Formula:** For each vendor key (Calc 4) and direction (money in, money out), take the
days on which it has posted transactions, oldest first; two on the same day are one visit.
`gaps` are the days between one visit and the next. Amounts are every transaction's.

- A rhythm fits when at least 80% of the gaps are in its window, tried in this order:

  | Rhythm | Window | Next date | Visits a year |
  |---|---|---|---|
  | every week | 6 to 8 days | last + 7 days | 52 |
  | every two weeks | 13 to 15 days | last + 14 days | 26 |
  | twice a month | see below | the next of its two days | 24 |
  | every month | 27 to 33 days | same day next month | 12 |
  | every three months | 85 to 97 days | same day 3 months on | 4 |
  | every year | 355 to 375 days | same day next year | 1 |

  For every week and every two weeks, a gap outside the window still fits when it and the
  gap just before or after it come to 2 rhythm lengths within 1 day: 13 to 15 days for every
  week, 27 to 29 for every two weeks.

- Twice a month fits when there are two days of the month at least 10 apart, every date is
  within 3 days of one of them, both are used, and at least 80% of the gaps are 10 to 20
  days. Its two days are the medians of the dates near each.
- A rhythm needs at least 3 visits, or 2 for every year.
- `usual = median(|amount|)`. Steady: `|amount − usual| ≤ 0.10 × usual` for at least 80% of
  the amounts. About: `|amount − usual| ≤ 0.35 × usual` for at least 80% of the amounts, for
  every month or slower. With 3 or 4 amounts, 80% is every one.
- Rhythm and steady: recurring. Rhythm, monthly or slower, and about: recurring, shown as
  "about". Rhythm and neither: to sort. No rhythm: neither.
- The owner's mark for the vendor key overrides this: Recurring makes it recurring, shown
  as "about"; One-time makes it neither.
- "Same day" in a shorter month is that month's last day: 31 January plus a month is 28
  February.
- Ended: today is after `last + 2 rhythm lengths` (for twice a month, after `last + 1
  month`). An ended item is not listed, as recurring or to sort.
- `a year = usual × visits a year`.
- An item twice a month keeps its two days of the month, so its due days are those two days,
  not days guessed from its last visits.
- Due days: the days after today, up to the last day of the 12th calendar month from this
  one (today 13 December 2026: 14 December 2026 to 30 November 2027), on which the item falls
  due. They step on from its next date by its rhythm, by the same reckoning Projections uses
  (Calc 18's `due_dates`), so the two screens agree. Transfers have due days too, but are
  never part of the sums below. An item with no next date has none.
- Bills: the items that count as spending (Calc 5). Money in and transfers are left out.
  Each is taken as a positive figure, except money in counted as spending (a refund), which
  lowers it, the same rule as the money out a month.
- Due soon: the sum of `usual` over every due day of a bill from tomorrow through today + 30
  days, and how many such due days there are: a weekly bill due 4 times counts 4.
- Bills by month: for each of the 12 calendar months from this one, the sum of `usual` over
  every due day of a bill in that month. This month's is the days after today only.

**Data sources:** Posted transactions with an amount, their vendor (Calc 4), and the
owner's Recurring and One-time marks (`docs/cash-flow.md`).

**Description:** A bill, a subscription or a paycheck is the same vendor, on a regular
rhythm, for about the same amount. Streamline TV taking 17.99 on the 3rd of each month is
recurring every month at 17.99. A power bill that changes with the season, 110.00 to
190.00 with a usual 160.00, is recurring every month at about 160.00. A grocer visited every
week for 60.00 to 140.00 is on a rhythm, but the amounts say nothing certain, so it waits
for the owner.

On 13 December 2026, with a 65.00 bill due on the 18th each month, a 1,612.47 mortgage on the
2nd and a 186.00 bill every three months next due on 15 January, the next 30 days run to 12
January and hold 65.00 on 18 December and 1,612.47 on 2 January: 2 bills coming to 1,677.47.
The 186.00 is outside. A paycheck on the 1st and 15th is due on 15 December, then on both
days of each month, 23 days to 15 November 2027. For the bills by month, January, April, July
and October 2027 read 251.00 (65.00 and 186.00) and every other month reads 65.00; December
2026 reads 65.00, since the 18th is its only due day after the 13th.

Gaps are measured, rather than days of the week or month, so that a bill that comes a day
or two late still fits. Every two weeks is tried before twice a month: payments on 1 and 15
February and 1 and 15 March are 14 days apart, and are every two weeks.

A payday moved by a holiday comes early or late, and the next one is back on time. A new
job paid every two weeks whose first gaps are 14, 12 and 15 days has a 12 outside the
window, but 12 and 15 come to 27, within a day of 28, so it fits. The 1st and 15th of 30-
and 31-day months give gaps of 16 or 17 next to 14, which come to 30 or 31, so they stay
twice a month.

**Assumptions:**

- One gap in five may miss the window: a skipped or doubled visit does not end a rhythm.
- One amount in five may miss its band: a partial first week or one unusual bill does not
  hide the rest.
- A bonus paid on payday is a second amount on a visit's day. It doesn't break the rhythm,
  and as the usual amount is the median, it stays out of the item's amount and its year.
- A weekly or two-weekly amount must be steady to be recurring. Varying amounts that often
  are usually shopping, not a bill.
- A vendor the owner marks Recurring that fits no rhythm takes the rhythm whose usual gap
  (7, 14, 30, 91 or 365 days) is nearest its median gap; with one visit, every month.
- An odd number of amounts has one middle amount; an even number uses the halfway point of
  the two middle ones, rounded half to even when shown in cents.
- Pending transactions are left out; they are counted once they post.

## Calc 7: Periods and the usual

**Module:** `engine/household/calculations/periods.py`

**Formula:**

- Every period ends today. It starts on the 1st of a month: MTD this month; 3M 2 months
  back; 6M 5 months back; YTD 1 January; 1Y 11 months back.
- Whole months for the usual: the 12 months before this one, keeping only those that
  began on or after the day history begins (the profile's first transaction).
- A category's usual month = the median of its spending in those months, a month with none
  counting as 0. With an even number of months, the halfway point of the middle two,
  rounded to the nearest cent, half to even. With no whole month, there is none.
- A group's usual month = the sum of its categories'; the total = the sum of the groups'.
- Usual for a period = usual month × (whole months in the period + today's day ÷ days in
  this month), rounded to the nearest cent, half to even.

**Data sources:** Today's date (for the demo profile, its last day: `docs/profiles.md`),
and the spending of each category by month (Calc 8).

**Description:** On 13 December 2026, 6M runs from 1 July to today: 5 whole months and 13
of December's 31 days. Dining out with a usual month of 421.00 has a usual for that period
of 421.00 × (5 + 13/31) = 2,281.548..., shown as 2,281.55. Comparing 13 days of spending
with a whole usual month would always look thrifty; scaling the usual by the days gone keeps
the comparison fair.

A median is used rather than an average so that one large month, a holiday or a repair,
does not lift the usual month for the year after it.

**Assumptions:**

- Periods start on the 1st so that their whole months match the months a usual month is
  made of. 1Y therefore covers 11 whole months and this month so far, not 365 days.
- A month is whole only if history had begun by its 1st. Plaid's history starts part-way
  through a month, so that first month is left out of the usual.
- The usual is figured per category and summed, so the rows of a table add up to its total.
  The sum of medians is not the median of the totals; it is chosen so that the figures on a
  screen agree with each other.

## Calc 8: Cash flow sums

**Module:** `engine/household/calculations/cash_flow.py`

**Formula:**

- Spending of a transaction = `−amount` when it counts as spending (Calc 5), else 0.
  Income = `amount` when it counts as income, else 0.
- Spending by category and month, by group and month (the sum of its categories), by day,
  and income by source (vendor, Calc 4) and month: sums of those figures over the
  transactions in each cell. A month or day with none is 0.
- Spending by day and group: for one month, the spending of each group on each day, with
  spending not yet in a category kept apart as To sort. A refund in a spending category
  lowers its group's day. Income by day is the money that came in on each day.
- Bills next due on a day = the count of recurring items (Calc 6) that count as spending and
  whose next date is that day: the same items that spending to come adds up. It is set only
  for days after today in this month. A paycheck to come is not a bill.
- The even usual line: for day d of a month with n days, the usual month × d ÷ n, rounded
  to the nearest cent with a half going away from zero. The last day is the usual month
  exactly.
- Income's usual month = the median of each whole month's income in the 12 months before
  this one (Calc 7's months), a month with none counting as 0. It is one figure for all
  income, not one for each source. With no whole month, there is none.
- So far = the sum from the 1st of this month through today.
- Coming up = recurring items (Calc 6) whose next date is after today and in this month.
  Spending to come = the sum of their usual amounts where they count as spending; income to
  come likewise for income. A not-counted item is listed but in neither.
- Left at month end = income so far + income to come − spending so far − spending to come.

**Data sources:** The profile's transactions with an amount, pending ones included, sorted
into categories by Calc 5; recurring items from Calc 6.

**Description:** Every total is an exact sum of whole minor units, so a row of a table and
its total always agree to the cent, and no figure is rounded until it is shown (Calc 2).
Transfers, such as paying the card or moving money to savings, are left out of every sum:
the money was counted when it was spent or earned.

On 13 December, with 685.12 spent and 2,850.00 earned so far, three subscriptions of
109.02 in all and a paycheck of 2,850.00 still to come, the month should end with
2,850.00 + 2,850.00 − 685.12 − 109.02 = 4,905.86 left.

On 13 December, with a usual month of 3,100.00, the even usual line reads 3,100.00 × 13 ÷
31 = 1,300.00. On 31 December it reads 3,100.00. A figure that falls exactly halfway
between two cents goes to the one further from zero, not to the even one.

If income in the last 12 whole months was 2,850.00 in 11 of them and 5,700.00 in one, the
median is 2,850.00, so a single double month does not lift income's usual month.

**Assumptions:**

- Pending transactions are counted, since the money has gone; when one posts, the posted
  form takes its place and nothing is counted twice (`docs/connected-accounts.md`).
- A recurring item is counted once in what is to come, on its next date, even if a weekly
  item would come again before the month ends.
- A refund in a spending category lowers that category's spending, and can make a month's
  figure negative.

## Calc 9: Net worth

**Module:** `engine/household/calculations/net_worth.py`

**Formula:** `net worth on a day = Σ held − Σ owed`, where each account adds its latest
balance on or before that day: held for checking, savings, investment and other accounts,
owed for credit cards and loans. Today's figure also adds each property's value today
(Calc 16). At each month end it is taken on the month's last day, or on today for this month;
the month ends with properties and worked-back balances are Calc 17.

**Data sources:** Each account's kind and currency, and its balances by day
(`docs/connected-accounts.md`). A balance is recorded each day the accounts are refreshed.
Each property's value today (`docs/assets.md`).

**Description:** With checking at 2,000.00, savings 11,000.00 and investments 150,000.00,
and 1,200.00 owed on the card and 270,000.00 on the loan, net worth is
163,000.00 − 271,200.00 = −108,200.00. With checking at 2,000.00, a home valued at
431,500.00 and 186,411.00 owed on its mortgage, net worth is 433,500.00 − 186,411.00 =
247,089.00.

**Assumptions:**

- An account whose latest balance was not given is left out of net worth, and the
  Overview names it, rather than counting it as 0.
- An account with no balance yet on a day (it was connected later) is not counted on that
  day.
- A property with no value known (RentCast has given no estimate yet) is left out and named
  in the same way.
- All figures are in US dollars. An account in another currency is left out and named.
- A credit card's or loan's balance is what is owed, as a positive figure (Calc 3).

## Calc 10: Market prices

**Module:** `engine/household/calculations/prices.py`, with the reading of Tiingo's answers
in `engine/household/sources/tiingo.py`

**Formula:**

- Each number Tiingo gives (the close, the adjusted close, the split factor) is kept as its
  shortest written form, exact text, as in Calc 3: `189.98` stays `189.98`.
- `price(security, day)` = the newest price dated on or before `day`, from either source:
  the market close, or the broker's price from a refresh's positions or from a buy, a sale
  or a share transfer. When both are dated the same day, the market close. The price on a
  dividend or interest entry is the payment per share, and is never a price.
- A buy, sale or share transfer with no price (or a price of 0) is priced at
  `|amount| ÷ |shares|`, to six decimal places, rounded half to even. With no amount or
  no shares, it gives no price.
- `unit(security)` = the broker's value ÷ (quantity × price) on the latest refresh that
  gives all three, rounded to the nearest power of 10; with no such refresh, 0.01 for a
  bond and 1 for anything else. Every broker price is multiplied by it, so each price is
  the price of one unit held.
- A holding with no price on or before `day` is valued at its first known price, from
  either source, the market's on a tie. Unless the holding is a bond, whose price changes
  little, that day's value is an estimate: Net worth draws
  it dashed (Calc 17) and returns leave it out (Calc 12). For other uses, such as a
  transfer's worth, only a bond (a security of the kind `fixed income`) takes the
  broker's first price; any other holding has none.
- `adjusted(symbol, day)` = the latest adjusted close on or before `day` (used for the
  S&P 500, Calc 12).

**Data sources:** Tiingo's end-of-day prices for each symbol held and for `SPY`
(`docs/investments.md`), and the broker's prices in the positions and investment activity
Plaid gives (`docs/connected-accounts.md`). The demo profile holds invented prices.

**Description:** Markets close on weekends and holidays, so a Saturday's price is Friday's
close. With a close of 189.98 on Friday 11 December 2026, 10 shares are worth 1,899.80 on
Saturday 12 December. A fund that Tiingo does not price, such as a trust fund in a
retirement plan, is priced by the broker: at 41.2537 on the last refresh before a day,
100 shares are worth 4,125.37 that day. When the last close held is 189.98 on 10 December
and a refresh priced the shares at 191.20 for 11 December, 10 shares are worth 1,912.00 on
11 December. When both price 11 December, at 190.05 and 190.10, the close is used:
1,900.50. Tiingo does not price bonds, and a bond's price changes little, so a bond fund
held since before June 2025 whose broker's first price is 98.40 on 16 March 2026 is valued
at 98.40 before then: 20 of it are worth 1,968.00 on 2 June 2025, counted as known. A fund
with no market price, held since before January 2025 and first priced at 30.00 by a
contribution on 15 December 2025, is valued at 30.00 before then too: 50 shares are worth
1,500.00 on 2 June 2025, as an estimate.

Some brokers send a buy with its shares and amount but no price. A buy of 12.5 shares for
375.00 is priced at 375.00 ÷ 12.5 = 30.00 that day. A fee in the amount makes that price a
little high, by the fee's share of it.

Brokers quote a bond per 100 of its face value. A bond of 10,000 face value priced at 98.40
is valued by the broker at 9,840.00, so its unit is 9,840.00 ÷ (10,000 × 98.40) = 0.01 and
its price per unit held is 0.9840: worth 9,840.00. Bought at 98.00, it was worth 9,800.00
that day. A share priced at 190.10, 10 of which the broker values at 1,901.00, has a unit
of 1.

The close is the price paid on the day, not adjusted for later splits or dividends. That is
the right price for a past day's holding, because the quantity held is the quantity on that
day. The adjusted close counts later splits and dividends as reinvested, which is what a
fund's own return does, so it is used only for the S&P 500.

The price chart of an opened holding (Investments › Holdings) is the one place a close is
shown in today's shares, so that a split leaves no step. A price on day `d` is divided by
the product of the factors of the splits dated after `d`; a split's own day is not divided,
as its close is already after the split. A buy before a split is marked at the price paid
divided the same way. The factor is Tiingo's `splitFactor`; for a security Tiingo does not
price, it is the quantity after over the quantity before in Plaid's `transfer` / `split`
entry (the quantity at the end of the day before, plus the entry's quantity), and when any
of them cannot be worked out the prices stay as they are. For example, a close of 400.00
on 31 August before a 4-for-1 split on 1 September shows as 100.00, and a buy of 10 shares
at 400.00 on 1 June is marked at 100.00. A price that does not divide to six decimal
places is rounded half to even at the sixth. Values, gains, lots and Performance use the
raw prices and quantities; only the chart's prices and buy marks change.

Each row of the Holdings view carries a small line of its closes: the same prices in
today's shares, over the last 730 days, cut to one point a week. The point of a week is the
last day with a close in that week (weeks run Monday to Sunday), so a week that ends on a
holiday takes Thursday's close. The points run oldest first, about 105 of them, and the last
is the latest close. A security with no closes has no line. A close is kept as exact text, as
in the price chart. For example, a security closing at 100.00 on Thursday 24 September 2026
and 101.00 on Friday 25 September gives 101.00 for that week.

**Assumptions:**

- One record is kept per symbol per trading day. Reading a day again replaces its figures
  with the later ones.
- A price Tiingo gives without a date or a close is skipped and counted, never guessed.
  Without an adjusted close, the close stands in for it; without a split factor, 1 does.
- A day's value rounds to the cent after the price is multiplied by the quantity
  (Calc 11), so a price with more than two decimal places is used in full.
- A symbol is asked for in Tiingo's spelling: a class of share takes a dash (`XMPL.B` is
  asked as `XMPL-B`).
- A broker's price is dated as the broker dates it, or by the day of the refresh when it
  gives no date. The close is the official end-of-day figure, so it wins a tie. Where the
  two sources meet, a chart can step by a few cents.

## Calc 11: Past holdings and value

**Module:** `engine/household/calculations/holdings_history.py`

**Formula:**

- `effect(item)` = the shares and cash one investment activity item moves, and whether it
  is money put in or a dividend, by Plaid's type and subtype (the table in
  `docs/investments.md`). The type decides the direction of shares, not the sign of the
  quantity.
- For a past day `d` and the nearest later day `R` with recorded positions:
  - `quantity(security, d)` = `quantity(security, R)` − the shares that came in after `d`,
    through `R` + the shares that left in that time;
  - a split that Tiingo reports for a day after `d`, through `R`, on which Plaid has no
    split item, divides the quantity before it by its factor;
  - `cash(d)` = the cash-like holdings on `R` − the cash effect of each item after `d`,
    through `R`.
  - a quantity below 0 is held as 0. When it is below 0 by more than 0.0001 of a share,
    the account and the holding are named with the latest such day.
- A security the market prices is not held before its listing day: its first market
  close, when that comes more than 7 days after the benchmark's (`SPY`) first close.
- `value(d)` = `cash(d)` + Σ over the securities held of
  `round_half_even(quantity × price(security, d), 0.01)` (Calc 10). When a holding's
  price is its first known one, carried back, the day's value is an estimate, unless that
  holding is a bond.
- A day after the last refresh keeps that refresh's holdings, through any later split.
- The check: on each day with a recorded balance and a later refresh, the value worked
  back from that later refresh is compared with the balance. A difference of more than 1%
  of the balance names the account, the day and both figures.
- The holding check: on each day with recorded positions, each holding's quantity ×
  `price(security, day)` is compared with the broker's value for it. A difference of more
  than 10% of the broker's value names the account, the holding, the day and both figures.

**Data sources:** the positions of each refresh, the investment activity and the balances
Plaid gives (`docs/connected-accounts.md`), and the prices of Calc 10.

**Description:** An account holds 150 AAPL on 13 December 2026, bought 20 on 9 September
and sold 10 on 1 June. On 1 August it held 150 − 20 = 130; on 1 May, 130 + 10 = 140. An
account that sold its last 40 NFBND on 2 October 2025 held 40 on 1 October and none from
2 October. With 1,000.00 in cash on 13 December, a 50.00 dividend on 1 December and
300.00 paid for shares on 20 November, the cash on 15 November was
1,000.00 − 50.00 + 300.00 = 1,250.00.

The working back starts again from every refresh, whose positions are taken as they are. An
item missing from Plaid's activity therefore makes only the days between two refreshes
wrong, and the check says so: rebuilt 48,000.00 against a balance of 50,000.00 is 4% apart,
and the account is named. The holding check catches a wrong price instead: a bond valued at
984,000.00 by the app and 9,840.00 by the broker is named at once. Its limit is 10% because
the broker's price can be from earlier in the day than the close.

A sale the broker never sent leaves fewer shares today than the buys add up to. Holding
none of a stock today, with 30 bought on 2 March and 20 on 1 June and no sale, working
back would give −20 before 1 June and −50 before 2 March. Each is held as 0, and the
holding is named with 31 May. The sale's money is already in today's cash, so the value
stays close to what it was.

A spin-off or a new listing can arrive with no item bringing it in. With the market's
prices of a stock starting on 2 June 2025, and the benchmark's on 16 December 2024, an
account that sold its 40 shares on 15 January 2026 held none before 2 June 2025 and 40
from then. In a spin-off the parent's price drops that day, so the account's total is
right.

**Assumptions:**

- Buying or selling a cash fund moves money within the account's cash, so it changes no
  cash held. Its dividends do.
- A buy with the subtype `contribution` is bought with money from outside the account, as
  a 401(k) payroll contribution: shares come in, no cash leaves, and the amount is money
  put in.
- Shares transferred in or out are put in or taken out at the day's price (Calc 10), else
  at the price Plaid gives with the item.
- A deposit or contribution (Plaid's type `cash`) that carries shares of a holding
  brings those shares in, as an employer's match paid in fund shares does. No cash moves,
  and the amount is money put in.
- In an account whose refreshes have only ever listed one holding besides cash, an item
  that carries shares but names no holding is that holding's. Plaid sends some 401(k)
  contributions this way. An item with no shares stays cash.
- An item on the day of a refresh is counted as already in that refresh's positions.
- A holding with no price on or before a day is valued at its first known price, and the
  day's value is an estimate, unless the holding is a bond (Calc 10). A holding with no price at all leaves the day
  without a value. Returns pass over both kinds of day (Calc 12).
- A cancel, or a type not in the table, is applied to the quantity and cash as Plaid gives
  them and named alongside the check.

## Calc 12: Returns

**Module:** `engine/household/calculations/returns.py`

**Formula:**

- Periods run from the close of the start day through today. `3M`, `6M`, `1Y` and `2Y`
  start on the same day 3, 6, 12 or 24 months back, or that month's last day when it is
  shorter; `YTD` starts on 31 December of the year before.
- `put_in(period)` = Σ money put in less taken out, after the start day through the end
  (Calc 11); `dividends(period)` likewise.
- `return(period)` = Π over each day `t` of the period
  `(value(t) − put_in(t)) / value(t − 1)` − 1, from the first day with a value above zero.
  A group of accounts uses its summed values and money put in.
- `market(period)` = `adjusted(SPY, end) / adjusted(SPY, start)` − 1 (Calc 10).
- The chart takes `return` and `market` from the start to each day of the period, the
  same product and ratio taken through that day.
- `against` = `(return − market) × 100`, in points, rounded half to even to 0.1, over the
  same days.
- The breakdown: `price changes` = `value(end) − value(start) − put_in − dividends`, so
  that start + put in + dividends + price changes = end exactly; `gain` =
  `value(end) − value(start) − put_in`.

**Data sources:** each account's days from Calc 11; `SPY`'s adjusted closes from Calc 10.

**Description:** An account worth 10,000.00 at the start, 11,000.00 after day 1 and
16,500.00 after day 2, with 5,000.00 put in on day 2, returned
(11,000 / 10,000) × ((16,500 − 5,000) / 11,000) − 1 = 15.0%. Adding the 5,000.00 did not
raise the return. On 13 December 2026, 2Y starts on 13 December 2024; with `SPY`'s adjusted
close 400.00 then and 493.60 on Friday 11 December 2026, the S&P 500 returned 23.4%, and
an account that returned 19.8% is shown at −3.6 points. Accounts worth 200,000.00 at the
start and 262,000.00 at the end, with 24,000.00 put in and 6,000.00 of dividends, gained
38,000.00, of which 32,000.00 is price changes.

**Assumptions:**

- An account younger than the period is measured from its first value, and the view says
  "since" that day. Its S&P 500 comparison uses the same days.
- A day without a value is passed over; its money put in is counted on the next day that
  has a value.
- Returns are exact ratios with 28 significant digits; they are rounded to 0.1 only to be
  shown.

## Calc 13: Lots and trades

**Module:** `engine/household/calculations/lots.py`

**Formula:**

- A lot opens for each buy (cost = the amount paid, fees included), each reinvested
  dividend (cost = the dividend), and each transfer of shares in (cost not given).
- A sale is matched to the earliest open lots of the same security in the same account.
  Each lot matched gives one trade of `shares` with
  - `cost` = `round_half_even(lot cost × shares / lot shares)`, the lot keeping the rest;
    the whole lot's cost when the sale takes all of it;
  - `proceeds` = `round_half_even(sale proceeds × shares / shares sold)`, the last part
    taking the remainder.
- The "before" lot of an account and security holds the quantity worked back to the day
  before the account's earliest activity (Calc 11), dated that earliest day. At the latest
  refresh its cost = the broker's cost basis − Σ cost of the later lots still open. Each
  share sold from it earlier takes that cost per share, rounded half to even.
- `term` = long when the sale day is after the buy day's anniversary (28 February for a buy
  on 29 February), else short. For a "before" lot: long when sold more than 365 days after
  its date, else not known, counted as short.
- `gain` = proceeds − cost; `return` = gain / cost; `time held` = sale day − buy day.

**Data sources:** each account's investment activity, its latest positions with the
broker's cost basis, and the quantities of Calc 11.

**Description:** An account bought 10 shares for 1,000.00 on 10 January 2025 and 10 for
1,500.00 on 1 June, and sold 15 for 2,100.00 on 1 February 2026. The sale takes the first
lot whole (cost 1,000.00, proceeds 1,400.00) and 5 shares of the second (cost 750.00,
proceeds 700.00); the second lot keeps 5 shares costing 750.00. The second trade gained
−50.00, a return of −6.7%, held 245 days. An account holding 150 AAPL with a cost basis of
24,300.00, whose 20 shares bought since 16 December 2024 cost 4,308.00, holds a lot of 130
shares "before 16 Dec 2024" costing 19,992.00.

Every split cost adds up exactly to the lot's cost, and every split of a sale's proceeds
adds up exactly to the proceeds: a third of 1,000.00 sold leaves 333.33 on the trade and
666.67 in the lot.

What the money is in (Investments › Holdings, requirements 12.49 and 12.60 to 12.62) sorts
each holding by kind:

- A fund the owner has set (`docs/investments.md`) counts as the kind set: US stocks,
  International stocks, Bonds, Cash or Other.
- A fund the owner has split counts under each of its kinds by its share. In each account,
  the holding's value is divided by the shares, each part rounded down to the cent, and the
  cents left over go one at a time to the parts with the largest remainders, in the order
  US stocks, International stocks, Bonds, Cash on a tie. The parts add up to the holding's
  value exactly.
- Every other security counts by the kind the bank connection gives it: a mutual fund or
  an ETF is Funds, an equity is Single stocks, a fixed income security is Bonds, cash or a
  cash-like security is Cash, and anything else is Other.

The cash held in the accounts is counted under Cash once: a cash-like fund is already cash,
never a holding as well. Each holding's value is its value in each account, rounded to the
cent (Calc 11), as in its row.

The sums are made for each account, then added up for each column:

- with All chosen and accounts of both types, three columns: All, Retirement and Brokerage;
- with All chosen and every account of one type, All alone;
- with Retirement or Brokerage chosen, that one.

All is therefore the sum of Retirement and Brokerage, kind by kind, to the cent. A column's
value is the sum of its kinds, the same as the value shown above it. Each share is a kind's
value over its column's value, to 0.1 percent. The kinds are listed largest first by the
first column, with ties in the order Cash, US stocks, International stocks, Single stocks,
Bonds, Funds, Other, and every column lists them in that order. A kind with nothing in a
column is left out of that column; a kind with nothing in the first column is left out of
all of them.

For example, a fund set to US stocks worth 31,229.00, an ETF not set worth 4,185.00 and
54,961.00 of cash make Cash 54,961.00 (60.8%), US stocks 31,229.00 (34.6%) and Funds
4,185.00 (4.6%). A target-date fund worth 14,240.00 split 54% US stocks, 36% International
stocks and 10% Bonds adds 7,689.60, 5,126.40 and 1,424.00. A fund worth 10.01 split 50%
US stocks and 50% Bonds adds 5.01 and 5.00: the cent left over goes to US stocks on the tie.

**Assumptions:**

- Brokers match sales first in, first out when the owner has named no lots; the app does
  the same. A broker that matched otherwise reports different gains.
- A split spreads its shares over the open lots in proportion, costs unchanged; a split
  that Tiingo reports and Plaid does not multiplies the shares of each open lot.
- Shares moved out of an account leave the earliest lots and make no trade.
- A "before" lot's cost is not given when the broker gave no cost basis, when a later open
  lot has no cost, or when the lot was used up before the latest refresh. Its trades then
  show their cost and gain as not given, and every total leaves them out and says how many
  (requirement 12.22).
- A sale of more shares than were held makes a trade of the rest with no cost.
- A "before" lot's time held is the least it can be: from its date.

## Calc 14: Estimated tax on trades

**Module:** `engine/household/calculations/taxes.py`

**Formula:** for Brokerage trades with a cost, for each year from the first sale through
this year, oldest first:

1. `short` = Σ short-term gains + short-term loss carried in; `long` likewise. A sale whose
   term is not known counts as short term.
2. When one is a gain and the other a loss, the loss is taken off the gain.
3. With a gain left: `tax` = `short × (income + state) + long × (long term + state)`,
   rounded half to even to the cent.
4. With a loss left: up to 3,000.00 is taken off income, short-term loss first;
   `tax saved` = that amount × (income + state); the rest is carried to the next year,
   keeping its term.

Long term soon: each open Brokerage lot with a cost and a gain at the latest close, which
becomes long term within the next 90 days, with `tax now` = gain × (income + state) and
`tax then` = gain × (long term + state).

**Data sources:** the trades and lots of Calc 13, the latest closes of Calc 10, and the tax
rates in Settings › Assumptions (income 22%, long term 15%, state 5% to start).

**Description:** At 22%, 15% and 5%, a year with 1,000.00 of short-term and 2,000.00 of
long-term gains is estimated at 1,000.00 × 27% + 2,000.00 × 20% = 670.00. A short-term loss
of 500.00 against a long-term gain of 2,000.00 leaves 1,500.00 taxed as long term: 300.00.
A year that lost 3,500.00 short term saves 3,000.00 × 27% = 810.00 and carries 500.00 into
the next year, where a 1,000.00 short-term gain is taxed on 500.00: 135.00. Ten MSFT bought
on 3 February 2026 for 4,100.00 and worth 4,521.00 on 13 December become long term on
4 February 2027, in 53 days: the 421.00 gain would cost 113.67 in tax sold now and 84.20
then.

**Assumptions:**

- An estimate to plan with, not a tax return: wash sales, dividends, the tax brackets and
  the net investment income tax are left out.
- The rates in Settings now are used for every year.
- Trades in Retirement accounts are not taxed when sold and are left out.
- A "before" lot is not listed as long term soon: its shares may already be long term.

## Calc 15: Loans

**Module:** `engine/household/calculations/loans.py`

**Formula:** with `r` = the yearly rate ÷ 100 ÷ 12 and `n` = the monthly payment days
from the next payment to the maturity date, both included:

- **Principal and interest:** `P = B × r ÷ (1 − (1 + r)^−n)`, to the cent; `B ÷ n` at a
  rate of 0.
- **With no maturity date given,** from the original amount `A` and the term of `m`
  months: `P = A × r ÷ (1 − (1 + r)^−m)`, to the cent (`A ÷ m` at a rate of 0), the
  payment the lender charges. The schedule below is run with it from today's balance until
  the balance is cleared, and the last payment's month is when the loan is paid off; that
  day stands in for the maturity date everywhere else. When a month's interest on the
  balance is `P` or more, the payment never clears it, and the figures are not known.
- **Escrow:** the next payment less `P`, when that is above 0.
- **Schedule:** each month the interest is the balance × `r`, to the cent, the principal is
  `P` less the interest, and the last payment clears the balance; the months are summed by
  calendar year.
- **Past balance at the end of day D:** from the first balance recorded after D, one
  payment is undone for each payment day after D and on or before that recorded day,
  newest first: `before = (after + P) ÷ (1 + r)`, to the cent.

Payment days fall on the day of the month of the next payment, clipped to the month's
length (the 31st falls on the 30th in April). Every cent is rounded half to even (Calc 1).

**Data sources:** each loan's details from its institution (`loan_details`: the rate,
the next payment and its day, the maturity date, the original amount and the term) and its
recorded balances (`docs/connected-accounts.md`).

**Description:** A mortgage owing 186,411.00 at 3.25%, with 191 payments left from January
2027 to November 2042, has a principal and interest of 1,251.36 a month. With a next
payment of 1,650.00, 398.64 of it is escrow for tax and insurance. In 2027 it pays 9,092.62
of principal and 5,923.70 of interest, and in 2042, its last year, 13,544.86 and 221.11.
Recorded at 186,411.00 on 13 December 2026, with payments on the 2nd, it owed 187,155.48
at the end of 30 November: the December payment undone.

The same mortgage from a lender that gives no maturity date, which began as 300,000.00
over 30 years, pays the lender's 1,305.62 a month, so 344.38 of the 1,650.00 is escrow. At
that payment it is paid off in January 2042, after 181 payments.

**Assumptions:**

- A loan is taken as fixed-rate and fully amortizing. An adjustable rate, an interest-only
  period or extra principal payments make the figures wrong between recorded balances;
  each recorded balance puts them right again.
- Without a rate or a balance, or without both a maturity date and the original amount
  and term, the split, the schedule and the payoff are not known, and the loan is held at
  its first recorded balance before it.
- With no maturity date, the rate is taken as the one the loan began with. A loan whose
  rate or terms changed since gets a payment from terms it no longer has; the payoff month
  shown can be checked against a statement.
- The loan account's own transactions are not used: institutions give few or none, and the
  payment seen in checking does not say how much was principal.

## Calc 16: Home values

**Module:** `engine/household/calculations/home_values.py`

**Formula:**

- **Today's value:** the latest RentCast estimate when the property's value source is
  RentCast, otherwise the owner's own figure.
- **The property's index:** its ZIP code's monthly series; for each month the ZIP series
  lacks, its metro area's value × `zip(F) ÷ metro(F)`, where F is the ZIP series' first
  month; with no ZIP series, the metro series alone.
- **Value at a past month end m:** `today × index(m) ÷ index(newest)`, to the cent. A
  month after the newest index month uses the newest; a month before the earliest uses the
  earliest. Months before the month bought do not count.
- **Growth:** for every month s with s + 120 held, `g = (index(s + 120) ÷ index(s))^(1/10)
  − 1`. Slowest, typical and fastest are the lowest, the median and the highest g, to 0.1%;
  for an even count the median is the mean of the two middle ones. It needs 121 months or
  more.

**Data sources:** the properties and RentCast's estimates (`properties`,
`home_estimates`), and Zillow's home value index for their ZIP codes and metro areas
(`home_index`, `zip_metros`); see `docs/assets.md`.

**Description:** A home estimated at 431,500.00 today, in a ZIP code whose index is 400,000
for November 2026 and 388,000 for November 2025, was worth 431,500.00 × 388,000 ÷ 400,000
= 418,555.00 at the end of November 2025. An index with three 10-year stretches that grew
25%, 50% and 100% gives a slowest growth of 2.3%, a typical one of 4.1% and a fastest of
7.2% a year.

**Assumptions:**

- The index is an area's typical home, not this house: the past follows the area, anchored
  on today's value. A new estimate each month moves the whole past with it.
- Values are in dollars of their day; no inflation is taken out.
- A property with no index held is held at today's value in the past, and named.
- A property with neither an estimate nor an own value has no value, and is named.

## Calc 17: Net worth over time

**Module:** `engine/household/calculations/net_worth_history.py` (each account's months are
put together in `engine/household/connections/views.py`)

**Formula:**

- **A bank, other or credit card account at the end of a past day D:** take its first
  balance recorded on or after D, then `balance(D) = recorded − Σ amount` for an account
  that holds money, or `owed(D) = recorded + Σ amount` for a card, over the posted
  transactions after D and on or before the recorded day (money out is negative).
- **Before its earliest transaction:** the account is held at its worked-back balance at the
  end of that transaction's day.
- **An investment account:** its value in the rebuilt history (Calc 11), held when that
  value is an estimate at a first known price (Calc 10); on a day with none, its recorded
  balance on or before the day, or its earliest recorded balance before that. An investment
  account with no recorded holdings, no activity and only zero balances is 0 on every day,
  never held.
- **A loan:** worked back from its first balance recorded on or after D, one payment at a
  time (Calc 15); with its principal and interest not known, held at that balance.
- **A property:** its value at the month end (Calc 16).
- **Net worth:** bank and other accounts + investments + properties − cards − loans.
- **An account's months (Accounts view):** the account's balance at the end of each of the
  last 12 months, from the figures above, oldest first, ending with this month at the latest
  balance. They begin at the later of 12 months ago and the account's first day of history,
  its first transaction or first recorded balance; a month that is only held flat, before
  that, is not shown. A card's or a loan's balance is what is owed. The change is `latest ÷
  first − 1`, in percent to 0.1, and empty when the first is 0 or fewer than 2 months are
  shown.
- **An account's money in and out, each month:** the posted transactions of the month, in
  the Register's signs: money in is the sum of those above 0, money out the sum of those
  below 0. For a card, payments and refunds are money in and charges are money out. An
  account that holds no transactions has neither.
- **What moved it, from one month end to the next:** markets = the investments' change − the
  money put in over the month (Calc 11); home values = the change of each property valued at
  both month ends; saved = the change in net worth − markets − home values.

After its last recorded day, every account keeps its last recorded balance, as in Calc 9.

**Data sources:** the accounts, their recorded balances, posted transactions and loan
details (`accounts`, `balances`, `transactions`, `loan_details`); the investment accounts'
rebuilt histories (Calc 11); and the properties (Calc 16). Nothing worked out here is
stored.

**Description:** Checking held 2,000.00 on 2026-12-13, after a payment of 50.00 on
2026-12-10 and a deposit of 1,000.00 on 2026-12-12, so it held 2,000.00 + 50.00 − 1,000.00
= 1,050.00 at the end of November. In a month in which net worth rose 6,405.00, the
investments rose 5,000.00 with 1,495.00 put in, and the home rose 1,000.00: markets is
3,505.00, home values 1,000.00 and saved 1,900.00. If the checking account held 51,254.53
on 2026-12-13 after receiving 2,850.00 and paying out 2,144.48 so far in December, its
December row reads 2,850.00 in, −2,144.48 out and 51,254.53, and its November balance is
51,254.53 − 2,850.00 + 2,144.48 = 50,549.01. If its November balance was 40,000.00 and
December's is 50,000.00, its change is 25.0%.

**Assumptions:**

- Pending transactions are left out, since a recorded balance counts only posted ones. A
  card whose balance already includes a pending charge is off by that charge for the days
  until it posts.
- A transaction the institution no longer reports, or one it changed after the fact, makes
  every earlier day off by that amount.
- An account held at its earliest balance or valued at an estimate, or a property held at
  today's value, is named with the day its figures are worked out from. For an investment
  account valued at an estimate, that is the day after its last estimated day.
- The line is drawn dashed up to the day every figure is known: the latest day worked out
  from among the accounts and loans held. A part held throughout and a home with no index
  do not move it. That day at or before the line's first month end leaves nothing dashed;
  after its last, the whole line is dashed with no mark.
- A property's first month counts in saved, with whatever paid for it; so does a loan's
  first month.
- Interest and dividends left in a bank account count in saved; in an investment account,
  in markets.

## Calc 18: A usual month and cash ahead

**Module:** `engine/household/calculations/usual_month.py`

**Formula:**

- **Kind** of a spending entry: Scheduled when its vendor's money out is recurring (Calc 6,
  the owner's marks included); otherwise Everyday when its category is Everyday; otherwise
  One-time. Spending with no category is Discretionary.
- **Months used:** the whole months of history, up to 12.
- **Income** = Σ recurring money in, each `a year ÷ 12`. **Scheduled** = Σ recurring money
  out, each `a year ÷ 12`, split by its category's Essential setting.
- **Everyday** = Σ over Everyday categories of the usual month (Calc 7) of their Everyday
  entries.
- **Set-aside** = Σ One-time spending in the months used ÷ their number.
- **Left over** = income − (scheduled + everyday + set-aside). **To investments** = money put
  into Brokerage accounts (Calc 11) ÷ months used, never below 0. **Cash grows by** = left
  over − to investments.
- **Cushion** = checking and savings balances ÷ the Essential part of a usual month, to 0.1
  months.
- **Cash ahead:** today's cash, then at each of the next 12 month ends the one before, plus
  income due and less bills due, less everyday + set-aside + to investments (the first month
  × days left ÷ days in the month). Each bill falls on the days found by stepping on from its
  next date by its rhythm (Calc 6); only bills after today count in the first month. Bills
  every three months or every year are named at the month they fall due.
- **Loan payments** (Calc 15): a loan with a known next payment whose payment has no
  recurring money out within 1% of it (the recurring item's usual amount against the
  payment) is added as a Scheduled Essential bill of the payment every month, named after
  the loan and due from its next payment day. A recurring payment settles one loan only.
- **Each month:** for each of the whole months used, the Scheduled, Everyday and One-time
  spending and the income as posted. Then this month, counted whole (days already gone
  included, so its bar compares with the past months), and the 5 after it: the bills and
  income falling due in the month, a usual month's everyday spending and the set-aside.
- **One-time costs list:** each One-time entry of 250.00 or more, largest first, then the
  smaller ones grouped by category (count and total, largest first). The rows add up to all
  the One-time spending of the months used.
- **No whole month of history:** the usual month, set-aside, cushion, months and cash ahead
  are not known, and the answer says so.

**Data sources:** posted transactions and their categories (`transactions`, `categories`),
the recurring items (Calc 6), the latest balances of checking and savings accounts, the money
put into Brokerage accounts (Calc 11), and each loan's next payment (Calc 15). Nothing worked
out here is stored.

**Description:** A household with 6,240.00 of recurring pay a month, 2,760.00 of recurring
bills, 1,281.00 of usual everyday spending and 5,880.00 of one-time costs over 12 months has
a set-aside of 490.00 and 1,709.00 left over each month.

**Assumptions:**

- The months ahead repeat the usual month; a bill or pay rise not yet seen is not foreseen.
- A loan payment not found among the recurring bills is added as one (requirement 14.5).
- A loan whose next payment day is not known is added from the 1st of next month.
- Money taken out of Brokerage accounts over the months used counts as nothing put in
  (money to investments is never below 0); Retirement contributions come from pay before it
  reaches the bank and do not change the cash.
- A recurring item that has ended is not projected, but its old payments stay Scheduled.

## Calc 19: The long term

**Module:** `engine/household/calculations/long_term.py`

**Formula:**

- The model steps one month at a time for 240 months; step `k` ends on the last day of the
  month `k` months after this one. `y` is the whole years passed (0 for steps 1 to 12),
  `m = (1 + R)^(1/12) − 1` for a yearly return `R`. Every rate is an exact decimal and each
  balance is rounded half to even to the cent after each step. A "year" is 12 steps; the
  answer has today and every 12th step after it (21 points).
- **Cash** (checking and savings): + income × (1 + raise)^y − other spending ×
  (1 + inflation)^y − each loan's escrow × (1 + inflation)^y − principal and interest while
  the loan runs − to investments. **Other spending** is the usual month's spending less the
  payment of each loan carried on its schedule; that payment is taken back as principal and
  interest (fixed, until the payoff month) plus escrow (raised by inflation, for as long as
  the projection runs). A loan without a schedule keeps its whole payment inside other
  spending.
- **Left over:** when the owner chose that money left over goes to investments, a step's cash
  growth (income − spending − escrow − principal and interest − to investments) above 0 is
  added to Brokerage instead of cash.
- **Investments (Brokerage):** × (1 + m) + to investments (+ the cash growth above).
  **Retirement:** × (1 + m) + the Retirement money put in a month. Brokerage contributions
  come out of cash; Retirement contributions do not, as they come straight from pay.
- **Homes:** today's value × (1 + g)^(k ÷ 12), from each home's yearly growth (Calc 16),
  not compounded on rounded values.
- **Debts** (negative): a loan follows Calc 15's schedule: each payment's interest is the
  balance × the monthly rate, the last payment clears the balance, and a payment falls in the
  step of its month (a payment still to come this month falls in step 1). After the payoff
  the loan owes 0. Cards and loans without a schedule hold at what they owe. **Other** (the
  accounts that are neither bank, investment, card nor loan) holds.
- **Range:** expected uses the expected return and each home's typical growth; low the low
  return and slowest growth; high the high return and fastest growth. Cash, debts and other
  are the same in all three. A home without growth figures is held in all three.
- **Today's dollars:** figure ÷ (1 + inflation)^(k ÷ 12), to the cent.
- **Mortgage paid off:** the payoff month (Calc 15) of the loan linked to the primary
  residence, else of the largest loan with a schedule. **Cash below zero:** the first year
  whose point has cash below 0.
- **With no whole month of history** there is no usual month: cash is held, nothing is put
  into investments, and the loans still follow their schedules.

**Data sources:** the usual month (Calc 18: its income, its spending, the loan payments it
holds, and the money put into Brokerage and Retirement accounts), today's balances (Calc 9),
the money put into investment accounts (Calc 11), each loan's schedule (Calc 15), each home's
value and growth (Calc 16), and the assumptions in Settings › Assumptions. Nothing worked out
here is stored.

**Description:** 10,000.00 invested at 7.5% a year with 100.00 put in each month is
21,562.82 after 60 steps; with 2.5% inflation that is 19,058.39 in today's dollars.

**Assumptions:**

- Returns and growth are steady from year to year; markets that rise and fall are shown
  only by the low and high range.
- Figures are before tax.

## Calc 20: What a bank's file adds

**Module:** `engine/household/calculations/imported.py`

**Formula:**

- **Match:** an account in the file matches the one checking, savings or credit card account
  of the owner's whose last 4 digits (`mask`) equal the last 4 digits of the file's account
  number. With no such account it is skipped as "none"; with more than one, as "several".
- **Plaid's first day** for an account = the earliest `posted_on` of its rows with no
  `import_id` and `pending = 0`; none when it has no such row.
- **Added** = the file's transactions for the account dated before Plaid's first day (all of
  them when there is none), less those whose id `ofx:` + FITID is already stored, less those
  whose amount cannot be read. Each is stored with the file's amount in cents, sign as given.
- **Balance check:** `file` = the file's closing balance, turned to this app's sign for a
  credit card (`file = −BALAMT`, what is owed as positive); `worked` = the balance Calc 17
  works out for the account at the end of the file's balance day. "Agrees" when
  `file = worked`; "off" by `file − worked` otherwise; "unknown" when either is missing.

**Data sources:** The file the owner chose (read by `engine/household/imports/ofx.py`); the
owner's accounts and their last 4 digits, and the transactions already stored, from the
profile.

**Description:** Everyday Checking (ending 4410) has Plaid rows from 2026-10-16. A file for
account 4410 holds four transactions: -45.10 on 2026-10-14, 2850.00 on 2026-10-15, -9.99 on
2026-10-16 and one on 2026-10-14 with no amount. The first two are added, stored as -4510 and
285000. The one on 2026-10-16 is Plaid's day, so it is left to Plaid. The one with no amount
is counted and skipped. Importing the same file again adds none and counts the two as
repeats, because `ofx:` + their ids are stored. The file's closing balance on 2026-12-15 is
4,812.33 (481233) and the app works out 4,799.93 (479993) for that day, so the answer is
"off" by 1,240 cents, 12.40. For a card the file's -250.00 is 250.00 owed, so it agrees with
an app balance of 25000. A "held" balance (Calc 17 holds a figure on days before an account's
first transaction) is treated as not worked out, so the check says "unknown".

**Assumptions:**

- A bank's OFX file writes money out of an account as a negative amount, for bank and card
  accounts alike, which is this app's sign (Calc 1); so amounts are stored as given.
- Plaid is in charge from its first day for an account, so a file never adds a day Plaid
  already holds, and the two are never compared row by row.
- The file's id for a transaction (FITID) stays the same between downloads.
