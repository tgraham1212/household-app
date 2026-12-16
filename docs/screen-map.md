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
  - The frame: https://claude.ai/artifact/VFXvoACL9rKNpVuYQ1u4pa (rounds 1 to 7)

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
view not built yet opens on "Not built yet." (requirement 7.19). The app opens on the Overview.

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
| Overview | (one view) | The chosen period at a glance: net worth, spent, income and saved against a usual month; spending by group; for the month to date, what is still to come and what is left at month end | Frame, rounds 2 and 3, 2026-12-13 | Built by frame-cash-flow |
| Cash flow | Year grid | Spending by group and month, each group opening to its categories | Look, round 3; frame, round 2 | Built by frame-cash-flow |
| Cash flow | Calendar | Spending by day | Look, round 3; frame, round 2 | Built by frame-cash-flow |
| Cash flow | By category | A group or one category by month, as a table or charts, with its transactions | Look, round 3; frame, round 2 | Built by frame-cash-flow |
| Cash flow | Income | Each source of income by month, as a table or charts | Frame, round 2 | Built by frame-cash-flow |
| Cash flow | Recurring | Recurring items grouped by how often they come; a To sort list while vendors wait | Frame, round 3, 2026-12-13 | Built by frame-cash-flow |
| Cash flow | Register | Every transaction, newest first, for all accounts or one; filters for To sort, recurring and one-time; a detail panel beside the list to change a category | Look, round 3; accounts, round 2; frame, round 3 (option B), 2026-12-13 | Built by connected-accounts; extended by frame-cash-flow |
| Investments | Holdings | Every holding rolled up across accounts, with value, gain, today's change and the largest holding across the top; filters All, Retirement and Brokerage and a By holding or By account switch; a row opens in place to show the average paid, the gain by term, a 24-month price chart with the buys and the average paid, and the lots by account | Frame, round 6, option A, 2026-12-14 (round 5's option A, with the chart and lots side by side) | Built by frame-investments |
| Investments | Performance | Value, gain, return, the S&P 500 and dividends for a period and a choice of accounts; each account's return against the S&P 500 as a line chart, with a switch to value; the change in value on one line over a thin bar; each account against the S&P 500 | Frame, round 7, 2026-12-14 (round 6's option A, with an "Against S&P 500" column) | Built by frame-investments |
| Investments | Trades | Each trade sold, filtered by account type, term and year: the figures across the top, a dot for each trade by days held and return, the estimated taxes, lots soon long term, the trades by group, and the list | Frame, round 7, 2026-12-14 (round 6's option A, tidied) | Built by frame-investments |
| Assets | Accounts | Every account by kind with its balance; the chosen account's latest transactions or positions beside it | Accounts, round 2 (layout B of round 1), 2026-12-13 | Built by connected-accounts |
| Assets | Net worth | Net worth over time for 1 year, 2 years or all of it: the figure, its change, and how much was saved, came from markets and came from home values; a line with its axis near the figures; bars of each month's parts; a table of the parts at month ends | Frame, round 5, option A, 2026-12-14 | Built by frame-assets |
| Assets | Debts | Each loan, the home's first, with what is owed, its rate, its payment split and its payoff by year; the cards below with their statement, minimum and due day | Frame, round 4, option B, 2026-12-14 | Built by frame-assets |
| Projections | Outlook | Where net worth is heading | Not drawn | Not built yet |

## Settings

Settings is not a tab. It is reached from the gear on the right side of the header and has
its own views.

| View | What it shows | Decided in | State |
|---|---|---|---|
| Connections | Each connected institution, its last refresh and what needs attention; connecting a new one | Accounts, round 2, 2026-12-13 | Built by connected-accounts |
| Categories | The owner's groups and categories with what each counts as, the vendor rules, and which category each bank label goes to | Frame, rounds 2 and 3, 2026-12-13 | Built by frame-cash-flow |
| Account kinds | Each account's kind, as the institution reports it or as the owner sets it; an investment account's type, Retirement or Brokerage | Accounts, round 2, 2026-12-13; the type added by frame-investments | Built by connected-accounts; extended by frame-investments |
| Real estate | Each property: its address and details, its value from RentCast or the owner's own figure, the loan linked to it, its equity and its ZIP code's growth; adding, changing and removing a property | Frame, round 6, option B without rentals, 2026-12-14 | Built by frame-assets |
| Assumptions | The tax rates for the estimated tax on trades; later the market, income and savings assumptions of the projections | Frame, round 6, 2026-12-14 (the tax rates only) | Tax rates built by frame-investments; the rest waits for change 2b |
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
| Category charts as a view of its own | By category shows charts through its Table and Charts switch | 2026-12-13 |
| Investments › Activity (frame, round 4) | Money put in and dividends show in Performance; buys and sales in Holdings and Trades | 2026-12-14 |
| Holdings round 5 B and round 6 B, Performance round 5 and round 6 B, Trades round 5 and round 6 B | The owner chose the options recorded in the table above | 2026-12-14 |

## Keeping This Document Current

Update this page in the same change as any edit to the files listed under **Code** above, and
whenever the owner chooses or sets aside a mock-up.
