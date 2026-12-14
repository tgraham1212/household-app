# Cash Flow

The app sorts every transaction into a category, and each category into a group. A group
counts as spending, income or not counted (transfers between your own accounts). Your
sorting is your own bookkeeping, kept in the profile on this PC. Nothing about it is sent to
a bank or to Plaid, and the app still cannot change anything at an institution
(`docs/read-only.md`).

- **Code:** `engine/household/cashflow/records.py` (your groups, categories, changes,
  rules, label matches and recurring marks),
  `engine/household/calculations/vendors.py` (the vendor name of a transaction, Calc 4),
  `engine/household/calculations/categories.py` (the category of a transaction, Calc 5),
  `engine/household/calculations/recurring.py` (recurring items, Calc 6),
  `engine/household/calculations/periods.py` (periods and the usual, Calc 7),
  `engine/household/calculations/cash_flow.py` (the sums, Calc 8),
  `engine/household/calculations/net_worth.py` (net worth, Calc 9),
  `engine/household/storage/migrations/003_cash_flow.sql` (the tables and the starting
  categories)
- **Runs:** when you change a category, a rule, a label match or a recurring mark
- **Tests:** `tests/test_categories.py`, `tests/test_recurring.py`, `tests/test_cash_flow.py`,
  `tests/test_overview.py`, `tests/test_refresh.py`, `tests/test_layout.py`

## Groups and categories

A new profile starts with 16 groups holding 77 categories: 14 spending groups from Housing to
Fees & other, then Income (counted as income) and Transfers (not counted). You can add and
rename groups and categories, move a group up or down, and change what a group counts as.
Two groups, or two categories, cannot share a name, with capital letters ignored.

## How a transaction gets its category

The first of these that applies:

1. Your change to this one transaction.
2. Your rule for its vendor, "every time".
3. The bank's label for it, matched to one of your categories.
4. "To sort".

A vendor is the merchant name the bank gives, or else the description with store numbers
and card-processor tags such as `SQ *` removed, so 2 visits to one shop share 1 vendor.

Before a rule is saved, the app says how many other transactions of that vendor it will
move. Transactions you changed one by one keep your change. Removing a rule lets the bank's
label decide again. A group that counts as not counted (Transfers, to start with) is left
out of every spending and income total. A transaction still to sort counts as spending when
money went out and as income when it came in.

## Recurring items

The app looks for money that comes in or goes out on a rhythm: every week, every two weeks,
twice a month, every month, every three months or every year. It looks at money in and money
out of each vendor apart. A vendor needs at least 3 visits (2 for yearly), with at least 4
gaps in 5 fitting the rhythm.

- Every amount within 10% of the usual amount: recurring.
- Monthly or slower, every amount within 35%: recurring, with the amount shown as "about".
- On a rhythm but with amounts that vary more: listed under To sort, until you mark the
  vendor Recurring or One-time. Your mark decides for that vendor from then on.

Each item's next date is its last date plus its rhythm. An item with no visit for two of its
rhythm lengths has ended and is no longer listed. The rules are written out in Calc 6 of
`docs/calculations.md`.

## Periods, the usual month and net worth

The Overview's periods all start on the 1st of a month and run through today: MTD, 3M,
6M, YTD and 1Y. A category's usual month is the median of its spending in up to 12 whole
months before this one. For a period, the usual month is scaled by the whole months in it
plus the share of this month gone. Net worth is every account's latest balance, with cards
and loans counted as owed. The rules are Calcs 7 to 9 in `docs/calculations.md`.

## What is stored

| Table | Holds |
|---|---|
| `category_groups` | Each group's name, what it counts as, and its place in your order |
| `categories` | Each category's name, its group and its place in the group |
| `vendor_rules` | Your "every time" rules: the vendor, its category and the day it was set |
| `label_matches` | The bank's labels matched to a category; an empty category means "To sort" |
| `vendor_repeats` | Your Recurring or One-time mark for a vendor, and the day it was set |

`transactions.owner_category_id` holds your change to one transaction. A refresh never
writes it. When a pending payment is replaced by its posted form, your change moves to the
posted one (`docs/connected-accounts.md`).

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above.
