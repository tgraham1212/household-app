# Cash Flow

The app sorts every transaction into a category, and each category into a group. A group
counts as spending, income or not counted (transfers between your own accounts). Your
sorting is your own bookkeeping, kept in the profile on this PC. Nothing about it is sent to
a bank or to Plaid, and the app still cannot change anything at an institution
(`docs/read-only.md`).

- **Code:** `engine/household/cashflow/records.py` (your groups, categories, changes,
  rules, label matches and recurring marks),
  `engine/household/cashflow/views.py` (what each view is given),
  `engine/household/api/__init__.py` (the requests, listed in `docs/local-api.md`),
  `engine/household/calculations/vendors.py` (the vendor name of a transaction, Calc 4),
  `engine/household/calculations/categories.py` (the category of a transaction, Calc 5),
  `engine/household/calculations/recurring.py` (recurring items, Calc 6),
  `engine/household/cashflow/recurring_ahead.py` (their due days, due soon and bills by
  month, Calc 6),
  `engine/household/calculations/periods.py` (periods and the usual, Calc 7),
  `engine/household/calculations/cash_flow.py` (the sums, Calc 8),
  `engine/household/calculations/net_worth.py` (net worth, Calc 9),
  `engine/household/storage/migrations/003_cash_flow.sql` (the tables and the starting
  categories), the screens named in "Where each figure shows" below,
  `ui/src/screens/cashFlowParts.tsx` and `ui/src/screens/cashFlowColours.ts` (what the
  cash flow screens share)
- **Runs:** each time a view is opened, on what the profile holds then; and when you change a
  category, a rule, a label match or a recurring mark
- **Tests:** `tests/test_categories.py`, `tests/test_recurring.py`, `tests/test_recurring_ahead.py`,
  `tests/test_cash_flow.py`,
  `tests/test_overview.py`, `tests/test_cash_flow_api.py`, `tests/test_refresh.py`,
  `tests/test_layout.py`, `tests/test_demo_profile.py`, and each screen's `.test.tsx` beside it
  in `ui/src/screens/`

## Where the data comes from

Everything here is worked out from what the profile already holds: the transactions and
balances read from your institutions (`docs/connected-accounts.md`), the older months you
added from a bank's file (`docs/statement-import.md`), and your own choices.
No figure is stored; each is worked out again when a view is opened, so a changed rule shows
at once everywhere. The app contacts nothing to do it.

For the demo profile the app takes 13 December 2026, the demo's last day, as today
(`docs/profiles.md`). For any other profile, today is the PC's date.

## Groups and categories

A new profile starts with 16 groups holding 77 categories: 14 spending groups from Housing to
Fees & other, then Income (counted as income) and Transfers (not counted). You can add and
rename groups and categories, move a group up or down, and change what a group counts as.
Two groups, or two categories, cannot share a name, with capital letters ignored.

Each category of a spending group also has two settings of its own, which Projections reads
(`docs/projections.md`):

- **Essential or Discretionary.** Essential is spending that must be paid, such as the
  mortgage or groceries; Discretionary is spending that could be cut, such as dining out.
- **Everyday or not.** Everyday spending comes all month, such as groceries and fuel, rather
  than as a bill or an occasional cost.

A new profile starts from a written list: of the 68 spending categories, 38 are Essential,
30 are Discretionary and 10 are Everyday. A profile made earlier takes the same list when it
is first opened, matched by name. A category you add starts Discretionary and not Everyday,
and a category you rename keeps its settings. You change either setting for a category in
Settings › Categories; it is kept at once. The categories of Income and Transfers show
neither setting.

## How a transaction gets its category

The first of these that applies:

1. Your change to this one transaction.
2. Your rule for its vendor, "every time".
3. The bank's label for it, matched to one of your categories.
4. For a transaction from a bank's file only (`docs/statement-import.md`): the category its
   vendor has most often among your transactions not from a file. The Register names this
   source "Vendor's usual".
5. "To sort".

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
gaps in 5 fitting the rhythm. Two on the same day, such as a bonus on payday, are one visit.
For every week and every two weeks, a payday moved by a holiday still fits when the next one
makes up for it: 12 days then 15 counts as two gaps of two weeks.

- At least 4 amounts in 5 within 10% of the usual amount: recurring.
- Monthly or slower, at least 4 amounts in 5 within 35%: recurring, with the amount shown as
  "about".
- On a rhythm but with amounts that vary more: listed under To sort, until you mark the
  vendor Recurring or One-time. Your mark decides for that vendor from then on.

Each item's next date is its last date plus its rhythm. An item with no visit for two of its
rhythm lengths has ended and is no longer listed. The rules are written out in Calc 6 of
`docs/calculations.md`.

The Recurring view shows, across the top, the recurring money in and out a month (with how
many bills that is), what is left, and what the bills due in the next 30 days come to, with
their count and last day. Under them each rhythm has a table of vendor, category, usual
amount, a line of dots and the amount over a year. The line runs over the next 12 calendar
months, shared by every row, with a dot on each day the item is due after today. A dot's area
grows with the amount; money in is a filled dot in the colour the Calendar gives money in, a
bill a filled dot in the colour of money out, and a transfer a hollow ring, with "not
counted" in place of its year. Under the list, "Bills ahead by month" is a column chart of
what the bills due after today come to in each of those months, so a month with a quarterly or
yearly bill stands out. Money in and transfers are left out of the bills.

## Periods, the usual month and net worth

The Overview's periods all start on the 1st of a month and run through today: MTD, 3M,
6M, YTD and 1Y. A category's usual month is the median of its spending in up to 12 whole
months before this one. For a period, the usual month is scaled by the whole months in it
plus the share of this month gone. Net worth is every account's latest balance, with cards
and loans counted as owed, plus each home's value today. The rules are Calcs 7 to 9 in
`docs/calculations.md`. Its line, and the figure its change is from, are the month ends of
Assets › Net worth (Calc 17, `docs/assets.md`), so the two views agree.

## Searching and sorting the Register

The Register can be searched, narrowed to some categories and sorted by any column. The
engine does this over every transaction, not only the page on the screen, and then hands
over 100 at a time.

**The order of the work.** The account, then the vendor, then Show, then the search, then
the categories, then the sort, then the page.

**The search.** The typed text is cut into words at the spaces. A transaction is found when
every word appears, in any order and with capital letters ignored, in its description, in
its merchant as the bank gave it, or in its vendor's name. "farmers market" finds "Saturday
Farmers Market".

A word that reads as a number, such as `48.33`, `$48.33`, `-48.33`, `1,204` or `48`, also
finds transactions by amount, whether the money went in or out. With cents it finds that
exact amount. Without cents it finds the whole dollar, so `48` finds everything from 48.00
to 48.99. The word is still looked for as text too, so `7702` finds a card number in a
description. A transaction with no amount can only be found by its words. An empty search,
or one of only spaces, is no search. A search can be up to 100 characters.

**Categories.** The Register can be narrowed to the categories listed, by their ids. A
transaction is kept when its category is one of them. A transaction still to sort is kept
only when no categories are listed. A category that is not one of the profile's is refused.

**Sorting.** Each column sorts the list, and turning the order around reverses it.
- Date: the day it posted, newest first. Transactions on the same day keep a fixed order.
- Account: by the account's name.
- Description: by the vendor's name, capital letters ignored.
- Category: the owner's order of groups, then the owner's order of categories inside each
  group, as set in Settings › Categories. A transaction still to sort comes last.
- Amount: the largest amount out comes first, and turned around the largest amount in. A
  transaction with no amount comes last.

Whatever the column, transactions with equal values stay newest first.

**The counts.** `total` is how many transactions match, and the pages are made from those.
`of` is how many the account, vendor and Show hold before the search and the categories,
so a screen can say "26 of 649". The count shown beside To sort stays the count before the
search.

## Where each figure shows

Each view's screen is in `ui/src/screens/`, named in the last column.

| View | Request | Shows | Screen |
|---|---|---|---|
| Overview | `GET /api/overview` | Net worth and its change, spent, income, saved, the usual month and the usual for the period (Calc 7), spending by group against the usual, the 10 latest transactions, and how many are still to sort with the 10 latest of them (each category changed in place, 11.38 and 11.39); for MTD, Coming up, still to come and left at month end (Calc 8) | `OverviewScreen.tsx` |
| Cash flow › Year grid | `GET /api/cash-flow/year-grid` | Spending of each group and category in each of 12 months, with each row's usual month, as a table; beneath it, spending by group as stacked columns, and income by source as columns with each source's 12-month total and share and the current month's deposits so far | `YearGridScreen.tsx` |
| Cash flow › Calendar | `GET /api/cash-flow/calendar` | One month by day: each day's spending split by group in the owner's order, the money that came in, and the recurring bills due on days after today; the chosen day's transactions by group (the latest day with one is chosen first); spent so far against a usual month spread evenly over its days (Calc 8), the biggest day and, this month, what is still to come; and the spending added up by day against the usual line | `CalendarScreen.tsx` |
| Cash flow › By category | `GET /api/cash-flow/by-category` | One group's or category's 12 months as a chart, a group's categories' shares, each month against its usual month, and its transactions | `ByCategoryScreen.tsx` |
| Cash flow › By category, Income chosen | `GET /api/cash-flow/income` | Income from each source in each of 12 months as a chart, each source's 12 months and share, each month against a usual month of income, and the deposits of the 12 months | `ByCategoryIncome.tsx` |
| Cash flow › Recurring | `GET /api/cash-flow/recurring` | Recurring items by rhythm with their due days over 12 months, money in and out a month, bills due in the next 30 days, bills by month, and vendors to sort (Calc 6) | `RecurringScreen.tsx` |
| Cash flow › Register | `GET /api/transactions`, `GET /api/transactions/{id}/vendor` | Each transaction's category, where it came from, its vendor and bank label, and how often it repeats; filters All, To sort, Recurring and One-time; the account list, which names only accounts with at least one transaction (the chosen one stays, even with none); under the chosen transaction, its vendor: how many times seen and since when, the usual visit and rhythm, the last 12 months' total with a bar for each month, and the 8 latest other times (Calc 4); "Show all N in the list" lists only that vendor's transactions across all accounts, with the vendor named beside the filters until it is cleared; a search box in the list's title line (descriptions, vendors and amounts); every heading but Repeats sorts the list, a second choice turning its order around, with an arrow on the heading in use; the Category heading opens a menu that sorts by group, then category, and ticks groups and categories to list only theirs (Clear empties the ticks); while anything is set the title shows how many match out of how many the account and filters hold, with Clear all | `TransactionsScreen.tsx`, `TransactionPanel.tsx`, `views.tsx` |
| Settings › Categories | `GET /api/categories` | Groups and categories, vendor rules, and the bank labels seen in the last 12 months | `CategoriesScreen.tsx` |

Your changes are made through the requests that change local records, listed in
`docs/local-api.md`. A name already used is refused.

## What is stored

| Table | Holds |
|---|---|
| `category_groups` | Each group's name, what it counts as, and its place in your order |
| `categories` | Each category's name, its group, its place in the group, and whether it is Essential and whether it is Everyday |
| `vendor_rules` | Your "every time" rules: the vendor, its category and the day it was set |
| `label_matches` | The bank's labels matched to a category; an empty category means "To sort" |
| `vendor_repeats` | Your Recurring or One-time mark for a vendor, and the day it was set |

`transactions.owner_category_id` holds your change to one transaction. A refresh never
writes it. When a pending payment is replaced by its posted form, your change moves to the
posted one (`docs/connected-accounts.md`).

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above.
