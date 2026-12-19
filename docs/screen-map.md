# The Screen Map

This page shows where every screen of the app sits: which tab, which view, which mock-up
decided its layout, and whether it is built yet. Read it before designing a new screen, and
record the outcome here in the same change.

- **Code:** `ui/src/menu.ts` (every tab and view, and which are built), `ui/src/App.tsx` (the
  signed-out screens), `ui/src/SignedIn.tsx` (which view each choice shows),
  `ui/src/components/AppHeader.tsx` (the header itself), `ui/src/fixtures/sample.ts` (the
  sections the living style guide shows, taken from `menu.ts`)
- **Mock-ups:** kept privately at claude.ai; only the owner can open these links.
  - The look: https://claude.ai/artifact/4hkoZLdpqVqXhhtSMyruZh (rounds 1 to 5)
  - Sign-in: https://claude.ai/artifact/V7BW5xCvv1WD1mWaRYfx3K (rounds 1 and 2)
  - Accounts: https://claude.ai/artifact/G9nCKfhAgwM9SnkkQXRUso (rounds 1 to 3)
  - The frame: https://claude.ai/artifact/VFXvoACL9rKNpVuYQ1u4pa (rounds 1 to 9)

## Placing a new screen

1. Find its tab and view below. Data the owner reads often goes in a tab. Setup, which is
   done once or rarely (connecting an institution, choosing an account's kind), goes in
   Settings.
2. Draw the mock-ups inside the chosen header, as it appears in "The header" below.
3. When the owner chooses, record here the tab, the view, the mock-up and the date.

## The header

The header has five tabs as plain words above a double rule, the current one underlined, with
the current tab's views underneath (the frame mock-ups, round 3, 2026-12-13; the app icon in
round 5 of the look). Its right side shows the refresh line, the open profile, "read-only", and
the Settings and Lock buttons (requirement 7.10). Every tab and view is shown, built or not; a
view not built yet opens on "Not built yet." (requirement 7.19). The app opens on the Overview. The header and the views row under it stay fixed at the top
while the content scrolls beneath them, on every tab and in Settings.

The mouse's back and forward buttons move between the screens shown, as in a browser: back
returns to the tab and view shown before, forward goes again to the one left, and this works
across the tabs and Settings. Choosing somewhere new after going back drops the screens that
lay ahead. Only the tab and the view are remembered, not an opened row or a page of the
register. The list is kept in memory only, and it is gone when the profile is locked.

| Part | Decided in | State |
|---|---|---|
| Five tabs, views under the current one | Look, rounds 4 and 5, 2026-12-12; restyled in the frame, round 3, 2026-12-13 | Built (`AppHeader`); every tab shown by frame-cash-flow |
| The Overview has no views row: its periods MTD, 3M, 6M, YTD and 1Y sit there instead, MTD first, with no date-range line | Frame, round 3, 2026-12-13 | Built by frame-cash-flow (`PeriodChoice`) |
| Refresh line on the right: when the data was last refreshed, a Refresh button, and a mark when a connection needs attention | Accounts, round 2, 2026-12-13 | Built by connected-accounts (`RefreshLine`) |
| Settings and Lock as two icon buttons side by side: a gear and a padlock, drawn like the app icon | Accounts, round 2, 2026-12-13 (beside Lock, as icons); icons in round 3, set B (a solid gear with a round hole; a padlock with the roof's round-ended shackle and the door's square keyhole), 2026-12-13 | Built by connected-accounts (`HeaderIcons`, `IconButton`) |

## Tabs and views

| Tab | View | What it shows | Decided in | State |
|---|---|---|---|---|
| Overview | (one view) | The chosen period at a glance: net worth, spent, income and saved against a usual month; spending by group; for the month to date, what is still to come and what is left at month end; the latest transactions, each category changed in place, the rows to sort marked and counted, with "Only to sort" | Frame, rounds 2 and 3, 2026-12-13; the transactions list, round 9, option B revised, 2026-12-17 | Built by frame-cash-flow; the transactions list by overview-categories |
| Cash flow | Year grid | Spending by group and month, each group opening to its categories, on top; below it, spending by group as stacked columns beside income by source, with each source's share and this month's deposits | Frame, round 9, option B, 2026-12-17 | Built by frame-cash-flow; laid out again by cash-flow-views |
| Cash flow | Calendar | Spent so far against a usual month, the biggest day and what is still to come across the top; the month, each day with its spending split by group, money in and the bills due, beside the chosen day's transactions by group with subtotals and transfers last; the spending added up by day against a usual month across the full width beneath; no legend | Frame, round 9, option B revised as "Busy 1", 2026-12-17 | Built by frame-cash-flow; laid out again by cash-flow-views |
| Cash flow | By category | A group, one category or Income: the figures, the 12 months as a chart beside the shares (a group or Income) and each month against the usual, then the transactions or deposits | Frame, round 9, option C, 2026-12-17 | Built by frame-cash-flow; laid out again by cash-flow-views |
| Cash flow | Recurring | Money in, money out and what is due in the next 30 days across the top; recurring items grouped by how often they come, each with its due days over the next 12 months as a line of dots; the bills ahead by month as a chart; a To sort list while vendors wait | Frame, round 3, 2026-12-13; round 9, option B, 2026-12-17, with the bills-ahead chart added by the owner, 2026-12-18 | Built by frame-cash-flow; laid out again by fuller-views |
| Cash flow | Register | Every transaction, newest first, for all accounts or one (only accounts with transactions are listed); filters for To sort, recurring and one-time; a search box in the list's title line, every heading sorting, the Category heading sorting by group and filtering by a checklist of groups and categories, and how many match with Clear all, all kept until the app locks; beside the list, the chosen transaction to change its category, then its vendor's visits, usual amount, 12 months and latest visits, with Show all to list that vendor's transactions | Look, round 3; accounts, round 2; frame, round 3 (option B), 2026-12-13; round 9, option A, 2026-12-17, with Show all and the shorter account list added by the owner, 2026-12-18; search and headings, round 10, option C, 2026-12-18 | Built by connected-accounts; extended by frame-cash-flow, fuller-views and search-and-filters |
| Investments | Holdings | Every holding rolled up across accounts, with value, gain, today's change and the largest holding across the top; filters All, Retirement and Brokerage and a By holding or By account switch; a row opens in place to show the average paid, the gain by term, a 24-month price chart with the buys and the average paid, and the lots by account | Frame, round 6, option A, 2026-12-14 (round 5's option A, with the chart and lots side by side); round 9, option B, 2026-12-17: each row's 2-year line and share as a bar, the shares and price moved into the opened row, and the gain by holding and what the money is in (by the bank's kinds) below; round 11, option C revised, 2026-12-18: what the money is in at full width, each kind against All, Retirement and Brokerage, with each fund by the kind the owner sets | Built by frame-investments; laid out again by fuller-views; planned by fund-kinds |
| Investments | Performance | Value, gain, return, the S&P 500 and dividends for a period and a choice of accounts; each account's return against the S&P 500 as a line chart, with a switch to value; the change in value on one line over a thin bar; each account against the S&P 500 | Frame, round 7, 2026-12-14 (round 6's option A, with an "Against S&P 500" column) | Built by frame-investments |
| Investments | Trades | Each trade sold, filtered by account type, term and year, and by a search box in the views row and the Gain heading (gains, losses or any), kept until the app locks: the figures across the top, a dot for each trade by days held and return, the estimated taxes, lots soon long term, the trades by group, and the list, each heading sorting it, with how many match and Clear all; the taxes and lots soon long term stay for every Brokerage trade | Frame, round 7, 2026-12-14 (round 6's option A, tidied); search and headings, round 10, option C, 2026-12-18 | Built by frame-investments; extended by search-and-filters |
| Assets | Accounts | Every account by kind with its balance, its last 12 months as a small line and their change, and a net that takes away what is owed; beside it, the chosen account's last 12 months as a balance chart and a table of each month, with its positions for an investment account | Accounts, round 2 (layout B of round 1), 2026-12-13; round 9, option B, 2026-12-17, with the balance chart added by the owner, 2026-12-18 | Built by connected-accounts; laid out again by fuller-views |
| Assets | Net worth | Net worth over time for 1 year, 2 years or all of it: the figure, its change, and how much was saved, came from markets and came from home values; a line with its axis near the figures; bars of each month's parts; a table of the parts at month ends; the stretch estimated before the first known figures dashed (balances held flat, or a first known price), with one key naming the parts | Frame, round 5, option A, 2026-12-14; round 9, option B, 2026-12-17 | Built by frame-assets; drawn again by chart-fixes; estimates named by history-gaps |
| Assets | Debts | Each loan, the home's first, with what is owed, its rate, its payment split and its payoff by year; the cards below with their statement, minimum and due day | Frame, round 4, option B, 2026-12-14 | Built by frame-assets |
| Projections | Monthly | A usual month: income, spending, what is left over, the one-time costs set aside and the cushion across the top; each month by kind (scheduled bills, everyday, one-time) against income, 12 months back and 6 ahead; the usual month as steps from income to what cash grows by, with a switch to a table; cash over the next 12 months, each month with bills beyond the usual marked by a dot sized by their total and named only when pointed at; the cushion against 3 to 6 months; the one-time costs of the last 12 months | Frame, round 5, option B (columns first, then the steps), 2026-12-14; the cash chart, round 9, option C, 2026-12-17 | Built by projections; the cash chart drawn again by chart-fixes |
| Projections | Long term | Net worth today and in 5, 10 and 20 years with a low and high range, and when the mortgage is paid off; net worth ahead as a line with its range for 5, 10 or 20 years; the assumptions in words with a link to change them; each part (cash, investments, retirement, homes, loans) on its own small chart on one scale; a table of the parts, expected and in today's dollars | Frame, round 5, option B (each part on its own chart, on one scale), 2026-12-14 | Built by projections |

## Settings

Settings is not a tab. It is reached from the gear on the right side of the header and has
its own views.

| View | What it shows | Decided in | State |
|---|---|---|---|
| Connections | Each connected institution, its last refresh and what needs attention; connecting a new one | Accounts, round 2, 2026-12-13 | Built by connected-accounts |
| History | Importing an OFX file a bank gives, with what it added for each account; each bank and card account's history as one bar on a shared month scale, from Plaid and imported, with Remove the import | Frame, round 8, option C revised, 2026-12-17 | Built by statement-import |
| Categories | The owner's groups and categories with what each counts as; each spending category Essential or Discretionary, and Everyday or not; the vendor rules, and which category each bank label goes to | Frame, rounds 2 and 3, 2026-12-13; essential and everyday in round 4, 2026-12-14 | Built by frame-cash-flow; essential and everyday by projections |
| Account kinds | Each account's kind, as the institution reports it or as the owner sets it; an investment account's type, Retirement or Brokerage | Accounts, round 2, 2026-12-13; the type added by frame-investments; round 11, option B, 2026-12-18: a Funds table below, each fund's kind or a split by share | Built by connected-accounts; extended by frame-investments; Funds planned by fund-kinds |
| Real estate | Each property: its address and details, its value from RentCast or the owner's own figure, the loan linked to it, its equity and its ZIP code's growth; adding, changing and removing a property | Frame, round 6, option B without rentals, 2026-12-14 | Built by frame-assets |
| Assumptions | The market return a year (low, expected, high); income raises, inflation and where money left over goes; the tax rates for the estimated tax on trades; Save and Put back the defaults | Frame, round 6, 2026-12-14 | Tax rates built by frame-investments; the rest by projections |
| Status | The app's version, the open profile and the newest backup | Accounts, round 2, 2026-12-13 | Moved here by connected-accounts |

## Screens without the header

The screens shown while no profile is open stand on a plate in the middle of the window,
with the app icon and name above their fields (requirement 7.17).

| Screen | Decided in | State |
|---|---|---|
| Sign in, Locked, New profile, Recovery key, Reset password | Sign-in, round 2, 2026-12-13 | Built by profile-protection |

## Set aside

| What | Why | When |
|---|---|---|
| Accounts, round 1: Accounts, Connections and Status as tabs of their own | It added three tabs beside the five already chosen, and put setup in the tabs | 2026-12-13 |
| Menu B's boxed tabs, and the Overview's Dashboard and Statement views | The frame, round 3, chose plain words with an underline, and one Overview with periods in place of views | 2026-12-13 |
| Category charts as a view of its own | By category shows a group's or category's months as a chart beside its table | 2026-12-13 |
| Investments › Activity (frame, round 4) | Money put in and dividends show in Performance; buys and sales in Holdings and Trades | 2026-12-14 |
| Holdings round 5 B and round 6 B, Performance round 5 and round 6 B, Trades round 5 and round 6 B | The owner chose the options recorded in the table above | 2026-12-14 |
| Cash flow › Income as a view of its own | Income became a choice in By category (round 9, option C), and the Year grid shows income by source too | 2026-12-17 |
| The Table and Charts switch on Year grid and By category | The table and the charts show together | 2026-12-17 |
| Round 9: the Year grid as a statement of money in, spending and what was left (A); the Calendar with each day listing its spending (A), with a colour legend (B as first drawn), and with the 8 largest of a busy day and the rest behind a link ("Busy 2") | The owner chose the options recorded in the table above | 2026-12-17 |
| Round 9: Recurring as a list beside what comes next and what a year costs (A); the Register's list across the whole width with a chosen row opening in place (B); Holdings with today's change in the list and what the money is in and each account beside it (A); Accounts with the chosen account's balance over 12 months above its transactions (A) | The owner chose the options recorded in the table above | 2026-12-17 |
| Round 9: the cash chart with one name per month, the largest bill and how many more (A), or with numbered months and the bills listed below (B); the Net worth line with one line of the count and the list behind a link (A), or one line per date with the names when pointing at the count (C) | The owner chose the options recorded in the table above | 2026-12-17 |
| Round 9: the Overview with a To sort panel at its top, a category for each new item (A) | The owner chose option B, revised to change every category in place | 2026-12-17 |
| Round 10: search and filters in the views row (A), or a search line with each filter as a removable tag (B) | The owner chose option C, the search box with filters and sorting in the column headings, for both screens | 2026-12-18 |
| Round 11: what the money is in with finer flat rows (A) or grouped into Stocks, Bonds and Cash (B); each fund's kind in a new Fund kinds view (A), or suggested from the fund's name (C); a Mixed kind | The owner chose Holdings option C, revised with a mixed fund split by share, and Settings option B: a Funds table under Account kinds | 2026-12-18 |

## Keeping This Document Current

Update this page in the same change as any edit to the files listed under **Code** above, and
whenever the owner chooses or sets aside a mock-up.
