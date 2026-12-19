# The Style Guide

The style guide is the app's look, written down once and checked automatically. It has two
parts: the **tokens** (the named colours, typefaces, sizes and spacing every screen draws on)
and the **components** (the building blocks screens are assembled from). Screens never state
a colour of their own; they use the tokens' names, so the look can be checked in one place
and changed in one place.

- **Code:** `ui/src/tokens/tokens.ts` (the token list), `ui/src/tokens/checks.ts` (colour
  rules), `ui/src/tokens/generate.ts` and `ui/scripts/write-tokens.ts` (generated files),
  `ui/src/tokens/hex.ts` (tokens as plain colour values), `ui/src/tokens/icon.ts` (the app
  icon's drawing), `tools/checks/style.py` (checks on the screen's files),
  `ui/.storybook/main.ts` and `ui/.storybook/preview.ts` (the living style guide's settings),
  `ui/src/tokens/Tokens.stories.tsx` (the tokens page), `ui/src/base.css` (page-wide
  styles), the components in `ui/src/components/`, the charts in `ui/src/charts/` and the
  screens in `ui/src/screens/` (all listed below), `ui/src/fixtures/sample.ts` (the invented
  figures the guide shows)
- **Runs:** the colour rules run with the screen's tests (`npm --prefix ui test`); the file
  checks run with the engine's tests (`uv run pytest`); both run on every push, and the
  style guide is built on every push (`.github/workflows/ci.yml`)
- **Tests:** `ui/src/tokens/tokens.test.ts`, `ui/src/stories.test.tsx`,
  `tests/test_visual_style.py`, a `.test.tsx` file beside each component, and
  `ui/src/charts/charts.test.tsx`

## Opening the living style guide

```powershell
npm --prefix ui run storybook
```

This opens the guide in your browser at `http://127.0.0.1:6006`. It is built with Storybook,
the standard tool for this job. The list on the left has a **Tokens** page and one entry per
component; each entry shows the component with invented figures, and its **Controls** panel
lets you change what it is given and watch it respond. The **Accessibility** panel reports
problems such as a control with no spoken name.

The guide does not need the app or the engine, and it reads no profile. It stays on this PC
(requirement 7.16): it answers only on 127.0.0.1, sends no usage reports and does not check
for updates. To stop it, press Ctrl+C in the window where it is running.

Every entry is also drawn by the screen's tests, so a broken entry fails
`npm --prefix ui test` without anyone opening the guide.

**A notice you will see when it starts.** Storybook reads each component's types to fill in
its Controls panel. The project uses TypeScript 7.0, which does not yet offer the interface
Storybook needs for that, so Storybook prints a notice and falls back to an older reader
(the `react-docgen` package). The guide works normally. When TypeScript 7.1 is released,
update the `typescript` package and remove `react-docgen` from `ui/package.json`; the notice
then goes away.

## The look

The app has one theme, dark, called the Ledger look: a green-black page, warm paper-coloured
text, a straw-coloured accent, alternate table rows lightly banded, and an accountant's
double rule under totals. Headings are set in Zilla Slab and everything else in Encode Sans
Semi Condensed. Corners are square.

## Tokens

Every token lives in `ui/src/tokens/tokens.ts`.

| Kind | Examples | Used in a stylesheet as |
|---|---|---|
| Colour | `surface`, `text`, `accent`, `gain`, `loss`, `category-1` | `var(--color-surface)` |
| Typeface | `heading`, `body` | `var(--font-heading)` |
| Type size | `xs` (11 pixels) to `2xl` (30 pixels) | `var(--text-base)` |
| Spacing | steps `1` (2 pixels) to `8` (28 pixels) | `var(--space-4)` |

Colours are written in OKLCH: lightness (0 to 1), chroma (how vivid) and hue (0 to 360).
They are named by the job they do, not by how they look, so a light theme could later be
added as a second set of values for the same names.

Two files are produced from the list by `npm --prefix ui run tokens` and are committed:
`ui/src/tokens/tokens.css` (the tokens as CSS variables) and `ui/public/favicon.svg` (the
browser-tab icon). A test fails if either no longer matches the list, so after changing a
token, run that command.

Code that cannot read a stylesheet, such as a chart library that draws on a canvas, gets a
token as a plain colour value from `tokenHex()` in `ui/src/tokens/hex.ts`.

## The colour rules

| Rule | Requirement | Checked by |
|---|---|---|
| Screen files state no colour of their own | 7.1 | `tests/test_visual_style.py` |
| Every colour is an OKLCH value a standard (sRGB) screen can show | 7.2 | `ui/src/tokens/tokens.test.ts` |
| Text reaches 4.5:1 against every background it is used on | 7.3 | same |
| Chart marks and focus rings reach 3:1 | 7.4 | same |
| The outlines of fields and buttons reach 3:1 | 7.18 | same |
| At most 8 category colours, in one fixed order | 7.5 | same |
| Neighbouring category colours stay apart for colour-blind readers | 7.6 | same |

The contrast rules know which colours are used together from the **pairings** list at the
bottom of `ui/src/tokens/tokens.ts`. Using a colour on a new background means adding that
combination to the list; the checks then cover it.

Fields and buttons are outlined in `rule-control`. It is the same hue as the hairline rules
(`rule-hair`, `rule-axis`) and lighter: those two are quiet on purpose and measure about 2.5:1
against the page, short of the 3:1 an outline needs. A field holding a wrong value is
outlined in the loss colour, and a message beside it carries a "!" mark, so the colour is
never the only sign.

Gains are teal and losses red-orange, not green and red, because that pair stays apart for
the commonest form of colour blindness. A gain or loss always carries a sign as well.

Projections colour spending by its kind, not its category: `kind-scheduled`,
`kind-everyday` and `kind-one-time` take the hues of categories 1 to 3, and each has a
lighter `-light` step for the Discretionary part (`kindColors` and `kindOrder` in
`ui/src/tokens/tokens.ts`). The six stay apart for colour-blind readers in the order the
usual month shows them, Essential then Discretionary, and a test checks it. A projection's
range is a `range-band` fill between low and high, with the low and high lines in
`range-edge` and the expected line in the accent colour over the band.

An account's history in Settings › History shows the days from Plaid in `history-plaid`
(teal) and the days imported from a bank's file in `history-imported` (gold). They take the
values of categories 2 and 5, which stay apart for colour-blind readers on both surfaces
(the palette validator measured 14.0, against a target of 8), and a legend names both.

## How to add or change a token

1. Edit `ui/src/tokens/tokens.ts`. For a colour, derive it from an existing hue where you can.
2. If a colour will sit on a background, add the combination to the pairings list.
3. Run `npm --prefix ui run tokens`, then `npm --prefix ui test`.

## How to fix a failed colour check

The failure names the token, the background and the measured ratio.

- **Contrast too low:** change the token's lightness (the first number) and keep its chroma
  and hue. On this dark theme, text and marks become more readable as lightness goes up.
- **Outside the sRGB range:** lower the chroma (the second number) until the check passes.
- **Category colours too alike for colour-blind readers:** move the lightness of one of the
  two apart from the other; a difference in lightness survives every form of colour blindness.

A change to a colour the owner has approved is shown to the owner before it is merged.

## Components

Each component is four files side by side in `ui/src/components/`: the component
(`Name.tsx`), its styles (`Name.module.css`), its entry in the living style guide
(`Name.stories.tsx`) and its tests (`Name.test.tsx`). A component with no entry fails
`tests/test_visual_style.py` (requirement 7.14).

| Component | What it is | Requirement |
|---|---|---|
| `ui/src/components/AppIcon.tsx` | The house on the total line: roof, chimney and door standing on a double rule. The browser-tab icon is the same drawing. | 7.10 |
| `ui/src/components/AppHeader.tsx` | Icon and name; the sections as plain words above a double rule, the current one underlined in the accent colour; on the right, the refresh line, the open profile and "read-only", then the gear for Settings and the padlock for Lock; below the rule, the current section's views, the current one underlined. A section with a single view, such as the Overview, lists no views; the row then holds only its controls. Settings is not a tab: while it is open, the gear is filled and Settings' views sit below the rule. With no sections it shows only the top line. It is the fixed part of the page: it stays at the top with a solid background while the content scrolls, and its measured height keeps focused controls from hiding under it. | 7.10, 7.11 |
| `ui/src/components/HeaderIcons.tsx` | The gear and the padlock, drawn on the app icon's 32-unit grid in the same manner: solid shapes, the roof's round-ended stroke for the shackle and the door's square for the keyhole. The drawings are in `ui/src/tokens/icon.ts`. | 7.10 |
| `ui/src/components/IconButton.tsx` | A square button drawn with an icon and no words. Its name is read out and shown as a tooltip; the current one is filled like the current tab. | 7.12 |
| `ui/src/components/RefreshLine.tsx` | When the data was last refreshed, the Refresh button, and a "!" mark with how many connections need attention. While a refresh runs, the button is switched off and the line names the institution being read. Dates and times are written by `ui/src/format/dates.ts`. | 10.16 |
| `ui/src/components/Panel.tsx` | A titled part of a screen, opened by a rule across its top, with an optional note on the right. | |
| `ui/src/components/DataTable.tsx` | A table with quiet column headings, banded rows, right-aligned figures, an optional selected row and an optional total row closed by a double rule. Tables stacked as the groups of one list draw their headings once; the others keep them for screen readers. Columns given a width keep it, so stacked tables line up. Rows can be marked with a faint accent band, such as transactions still to sort. | 7.9, 11.39 |
| `ui/src/components/Money.tsx` | An amount of money, in full or in whole units with the exact amount as its tooltip. The text is built by `ui/src/format/money.ts`. | 4.4, 4.5, 7.8 |
| `ui/src/components/Change.tsx` | A percentage change with a sign and an arrow, in the gain or loss colour; for spending, a rise takes the loss colour. | 7.7 |
| `ui/src/components/Legend.tsx` | Names beside their colours, for charts. | 7.13 |
| `ui/src/components/MonthStepper.tsx` | Previous and next buttons around a month's name. It reports the button pressed; it holds no data. | 7.12 |
| `ui/src/components/Plate.tsx` | The centred layout of every screen shown before a profile is open: the icon, the app's name, a double rule, an optional heading, then the screen's content. Three widths: 360, 400 and 480 pixels. | 7.17 |
| `ui/src/components/TextField.tsx` | A labelled field for text or a password, with an optional hint below it. Marked wrong, its outline takes the loss colour. The browser is told not to remember or suggest what is typed. | 7.18, 2.12 |
| `ui/src/components/SelectField.tsx` | A labelled drop-down list. It shares its styles with `TextField` (`TextField.module.css`). | 7.18 |
| `ui/src/components/Button.tsx` | A button in one of three kinds: main (filled, one per screen), plain (outlined) and link (underlined text). | 7.12, 7.18 |
| `ui/src/components/Checkbox.tsx` | A tick box with its sentence beside it. | 7.18 |
| `ui/src/components/Notice.tsx` | A message that something was refused: a "!" mark, what happened, and an optional second line such as how long to wait. Screen readers announce it when it appears. | 7.18 |
| `ui/src/components/KeyGrid.tsx` | A recovery key as 8 groups of 4 characters in a grid 4 wide, closed by a double rule. | 8.7 |
| `ui/src/components/NotBuilt.tsx` | What a view shows before it is built: the one quiet line "Not built yet." | 7.19 |
| `ui/src/components/WordChoice.tsx` | A few short words in a row, the chosen one underlined like the current view, each saying its full name to a screen reader. Used for periods, the kind of investment account and the term of a trade. | 11.23, 12.32, 12.37 |
| `ui/src/components/PeriodChoice.tsx` | Periods as words on a `WordChoice`: the Overview's MTD 3M 6M YTD 1Y, or another list such as Performance's 3M 6M YTD 1Y 2Y. | 11.23, 12.33 |
| `ui/src/components/Switch.tsx` | A boxed row of a few buttons choosing one way to show something, such as the Register's filters or Holdings' rows. The chosen one is filled. | 11.21 |
| `ui/src/components/FigureRow.tsx` | Figures across the top of a screen, separated by hairlines: a quiet label, the figure in the heading face, an optional small chart beside it and a quiet note beneath. With `noWrap`, each figure stays on one line and the figures sit side by side; below about 1,100px they fall onto two lines of three instead of wrapping inside a figure. | 11.27, 12.37 |
| `ui/src/components/CategorySelect.tsx` | One drop-down of the owner's categories: each group a heading with its categories beneath; optionally "All of" each group, and "To sort". It shares its styles with `TextField`. | 11.9 |
| `ui/src/components/CategoryPicker.tsx` | A transaction's category changed in place, small enough for a table cell: the category's name and a small arrow, or "Choose a category" in the accent colour while it is to sort. Chosen, a compact list of the owner's categories by group opens under it (above it near the window's foot), with "Every time for {vendor}" beneath and, ticked, how many other transactions change too. The arrow keys move, a letter jumps, Enter or a click picks and saves at once, Escape or a click elsewhere closes with nothing changed. A list, not a native drop-down, so that moving through it saves nothing. | 11.38 |
| `ui/src/components/SearchBox.tsx` | A search box with a magnifier, the height of the views row's controls. It tells the search 300 ms after the last key, or at once on Enter; Escape empties it. The browser's own clear cross is hidden, because Clear all does that job, and the browser is asked not to remember what is typed. Used in the Register's list title and the Trades views row. | 11.40, 12.55 |
| `ui/src/components/ColumnHeading.tsx` | A table heading that sorts, and may filter, like a spreadsheet: the column's name as a quiet button, an arrow while the list is sorted by it (the cell says so with `aria-sort`), and on a heading that filters a faint funnel. With its filter on, the heading takes the text colour, semibold and underlined, and the funnel the accent. A heading with a menu opens a small panel under it, kept inside the window; Escape or a click elsewhere closes it, and the arrow keys move between its choices. `MenuGroup` and `MenuChoice` make a set of choices with one chosen; `MenuCheck` a tick box, set in under a group's name. | 11.41, 11.42, 12.56, 12.57 |

`Change` colours a rise as a gain and a fall as a loss. That suits net worth and income. For
spending, where a rise is the bad direction, `riseIsLoss` turns the colours the other way
round; the sign and the arrow still follow the number.

## Screens

Whole screens live in `ui/src/screens/`. Each file named `...Screen.tsx` has an entry in the
living style guide beside it, under **Screens**, showing the screen in its ordinary state and
with each kind of wrong value; a screen with no entry fails `tests/test_visual_style.py`.
The entries are given invented names and answers and never call the engine.

| Screen | What it is |
|---|---|
| `ui/src/screens/SignInScreen.tsx` | Choose a profile and type its password. |
| `ui/src/screens/LockedScreen.tsx` | The open profile was locked; type its password to carry on. |
| `ui/src/screens/NewProfileScreen.tsx` | Name a new profile and type its password twice. |
| `ui/src/screens/RecoveryKeyScreen.tsx` | The new recovery key, shown once, with Copy, Print and a tick box to confirm it was saved. |
| `ui/src/screens/ResetPasswordScreen.tsx` | Set a new password with the recovery key or the Windows account. |
| `ui/src/screens/AccountsScreen.tsx` | Assets, Accounts: every account by kind with its balance and date, the net of them all, and the chosen account's figures beside the list with its latest transactions or its positions. |
| `ui/src/screens/OverviewScreen.tsx` | Overview: the chosen period at a glance. Figures across the top: for the month to date, net worth, spent so far, still to come, usual month, income so far and left at month end; for longer periods, net worth with its change since the period began, spent against usual, usual for the period, income and saved. Below: net worth by month; spending by group against the usual for the period, each group opening By category; Coming up for the month to date, or spending by month against a usual month; and the 10 latest transactions, each category changed in place with `CategoryPicker`, the rows still to sort marked, the note counting them, and "Only to sort" listing the 10 latest of them. An account left out of net worth is named under it. |
| `ui/src/screens/YearGridScreen.tsx` | Cash flow, Year grid: each spending group's spending in each of the 12 months to the current month, marked "so far", with its usual month and 12-month total, a To sort row and an "All spending" total row. A group's name opens it to its categories. Each month is shaded warm over the row's usual month or cool under it. Beneath the table, side by side: the groups stacked by month, the first 7 in their colours and the rest as Other with Other's groups named beneath; and income by source as columns, with each source's 12-month total and share and a line for the current month's deposits so far. |
| `ui/src/screens/CalendarScreen.tsx` | Cash flow, Calendar: one month in weeks from Sunday, each day's spending, each week's total, the month's total once beside the heading, and the spending added up by day. Days still to come show only their number. The month stepper for the views row is `CalendarStepper`. |
| `ui/src/screens/ByCategoryScreen.tsx` | Cash flow, By category: figures for the month so far, the usual month and 12 months, then the chart (about two thirds) beside a column of "Shares" (a group only: each category's 12 months and share) over "Each month" (each month against the usual month, the month under way marked "so far"), then its transactions. A group's categories are stacked in the chart; a single category is charted against its usual month. The choice of Income, a group or a category for the views row is `ByCategoryChoice`. |
| `ui/src/screens/ByCategoryIncome.tsx` | Cash flow, By category with Income chosen: figures for income this month, the usual month and 12 months; income by source and month as stacked columns beside "Shares" (each source's 12 months and share) over "Each month" (against a usual month of income); the deposits of the 12 months beneath. |
| `ui/src/screens/RecurringScreen.tsx` | Cash flow, Recurring: the recurring money in and out a month and what is left; while any vendors wait, "To sort (n)" with Recurring and One-time for each; then one table for each rhythm (every week to every year), each item with group, category, account, usual amount ("about" when it varies), last and next dates and its amount over a year, or "not counted". |
| `ui/src/screens/TransactionsScreen.tsx` | Cash flow, Register: all accounts' transactions together, each naming its account, or one account's; newest first, 100 to a page, and the day the history begins. Each row shows its category, "To sort" in the accent colour while none is given, and how often it repeats. Given the owner's categories, the chosen transaction sits in a panel beside the list (`TransactionPanel.tsx`: its category to change once or every time for its vendor, with how many others that changes; its account, what the bank said, its full description and whether it repeats; nothing is saved until Save). The filters (`RegisterFilters`: All, To sort with its count, Recurring, One-time) and the account picker sit in the views row. Side by side, the list and the column beside it end at the window's foot and scroll each on its own, so the chosen transaction stays in view; when they stack, the page scrolls. |
| `ui/src/screens/HoldingsScreen.tsx` | Investments, Holdings: the value, gain, today's change and the largest holding across the top; each holding rolled up across accounts, or grouped by account, with a Cash row and a Total. A holding's symbol opens its row: average paid, its gain by term, 24 months of its price with the buys and the average paid, and its lots by account. The account filter and the By holding / By account switch for the views row are `HoldingsChoice`. |
| `ui/src/screens/PerformanceScreen.tsx` | Investments, Performance: the period's value, gain, return, the S&P 500 and dividends; each account's return against the S&P 500, or its value; the change in value on one line with a thin bar; any account whose worked-out value is far from its balance; and each account by Retirement and Brokerage against the S&P 500 over 1 and 2 years. The period and account picker are `PerformanceChoice`. |
| `ui/src/screens/TradesScreen.tsx` | Investments, Trades: the gain from trades, how many had a gain, the average gain and loss, the average time held and the taxable gain; each trade as a dot of time held against return, beside the estimated tax on Brokerage trades by year, the lots that become long term in the next 90 days and the trades by group; then each trade sold with a Total. The account, term and year filters are `TradesChoice`. |
| `ui/src/screens/NetWorthScreen.tsx` | Assets, Net worth: net worth today, its change over 1 year, 2 years or all of it, and how much was saved, came from markets and came from home values; net worth at each month end as a line whose axis starts near the figures; what moved it each month as bars; each kind at 5 month ends with its change. Under the line, one key, "Some accounts estimated before their first known figures", opens a box naming each account or loan estimated and until when, on pointing, focus or a press, and closes on Escape or on leaving; a home with no index is named in a sentence, beside "Home values: Zillow" when a value follows Zillow's index. The period choice for the views row is `NetWorthChoice`. |
| `ui/src/screens/DebtsScreen.tsx` | Assets, Debts: a section for each loan, the one linked to the primary residence first, with what is owed, its rate, its payment as principal and interest plus escrow, its next due date and the month it is paid off, over its principal and interest for each year until then; then each credit card with what it owes, its statement, minimum, due date and rate, and the cards' total. A figure not given reads "–". |
| `ui/src/screens/RealEstateScreen.tsx` | Settings, Real estate: a section for each property, headed by its name and use, with where its value comes from (RentCast's estimate or the owner's own), then its value, its latest RentCast estimate and that estimate's date, what is owed on its linked loan, its equity and its ZIP code's typical yearly growth; then its fields (name, use, linked loan, address, beds, baths, square feet and month bought), kept with Save. Remove asks once. Add a property opens a blank section below. A refusal shows the engine's words above the fields; "Home values: Zillow" closes the view when an index is held. |
| `ui/src/screens/ConnectionsScreen.tsx` | Settings, Connections: each connection, its last refresh and what needs attention; the last refresh's result; adding the logins made earlier; connecting and renewing. |
| `ui/src/screens/AccountKindsScreen.tsx` | Settings, Account kinds: each account's kind, and each investment account's type, Retirement or Brokerage, as reported or as the owner sets it. |
| `ui/src/screens/AssumptionsScreen.tsx` | Settings, Assumptions: the tax rates for income and short-term gains, long-term gains and the state, each from 0 to 60 to 2 decimal places, with Save and Put back the defaults. A rate out of range is refused beside its field. |
| `ui/src/screens/CategoriesScreen.tsx` | Settings, Categories: the groups in the owner's order, each with what it counts as, its categories, up and down buttons and Change (rename the group, rename a category, add one); a form to add a group; the vendor rules with their counts and Remove; the bank's labels seen in the last 12 months, in plain words, each with its category or To sort. A refused change shows the engine's words beside the form that sent it. |
| `ui/src/screens/StatusScreen.tsx` | Settings, Status: the version, the open profile, the newest backup copy, and the requests sent to RentCast from this PC this month beside RentCast's 50 free and the app's stop at 10. |

They share `ui/src/screens/attempt.tsx` (what to show when a password is refused, and the
countdown until the next try is allowed) and `ui/src/screens/screens.module.css` (the
spacing of a form on the plate). The first five are drawn on the `Plate` (requirement 7.17);
what they ask the engine is described in `docs/profile-protection.md`. The data views share
`ui/src/screens/views.tsx` (kind names, missing figures, how often something repeats, the
tables of transactions and positions) and `ui/src/screens/views.module.css`; the cash flow views
also share `ui/src/screens/cashFlowParts.tsx` (month names, figures shaded
against a usual month, the shares and each-month tables of By category) and `ui/src/screens/cashFlowColours.ts` (the first 7 groups or
categories in colour, the rest as Other); the investment views share
`ui/src/screens/investmentParts.tsx` (signed amounts and percentages, whole dollars and
thousands, time held, account names and the account filter) and
`ui/src/screens/investments.module.css`. Every chart on a screen takes its size from
`ui/src/charts/ChartBox.tsx` ("Filling the window", below). They are shown inside the header by
`ui/src/SignedIn.tsx`, which asks the engine for their data. Where each sits is in
`docs/screen-map.md`.

**Printing.** The recovery key screen can be printed. On paper the colour tokens are swapped
for the system's own paper and ink colours (`Canvas` and `CanvasText`, in the print block of
`ui/src/base.css`), so the key prints black on white, and the buttons and tick box are left
off the page. These are colour names every browser supplies, not colours the app states, so
the rule that screens state no colour of their own still holds.

**Rows that open or are chosen.** A table row that opens something, or is chosen, answers a
click anywhere in it, not only a click on its small control. The control stays in the row so
the keyboard can reach it, and a click on a button, link or field inside the row is left to
that control, so nothing happens twice. `DataTable` does this through its `onRowClick`; a row
drawn by hand must do the same. `ui/src/stories.test.tsx` checks it for every entry: it clicks
the control in a row's first cell, then a plain cell of the same row, and expects the same
result.

### How to add a component

1. Create the four files in `ui/src/components/`. Take every colour, size and space from the
   tokens (`var(--color-...)`, `var(--text-...)`, `var(--space-...)`).
2. Write its entry with figures from `ui/src/fixtures/sample.ts`. Entries never call the
   engine and never show real data.
3. Add it to the table above and to this document's list in `docs/feature-docs.toml`.
4. Run `npm --prefix ui test` and `uv run pytest`.

## Charts

Charts are drawn with Recharts and live in `ui/src/charts/`. `ui/src/charts/theme.ts` holds
what they share: colours by the job they do, type sizes, line weights, the style of the box
that follows the pointer, and the rule that labels the value axis in round numbers. Every
chart takes its colours from the tokens through that file.

| Chart | The question it answers | Looks like |
|---|---|---|
| `ui/src/charts/TrendChart.tsx` | Where is this figure heading? | A line over time. A projection is a dashed line inside a band for its likely range. The value axis does not start at zero, so the direction of travel is visible. |
| `ui/src/charts/StackedColumns.tsx` | How big is the total each period, and what is it made of? | One column per period, split into parts with a small gap between them. Good for the total and for the bottom part; the parts higher up are hard to compare across periods, so use the next chart for those. It may carry a line across the columns, named in the legend (income on Monthly), and mark the last few periods as ahead: fainter, with "ahead" at the top of their band. |
| `ui/src/charts/ColumnsAgainstUsual.tsx` | Is this period out of the ordinary? | One column per period, the latest in the accent colour, against a dashed line at the usual level. |
| `ui/src/charts/ReturnChart.tsx` | How has each account done against the market? | One line per account in the category colours, in the order of the by-account table, with the S&P 500 as a dashed line in the quiet text colour. Each line is named in the legend and again at its right end with its latest value; names that would touch are moved apart, and the room on the right fits the longest name. Shows returns with a line at zero, or values in dollars. |
| `ui/src/charts/PriceChart.tsx` | How does what was paid compare with the price? | A holding's close over 24 months in the text colour, a ringed dot (category 2) at each buy, and a dashed accent line at the average price paid, with the latest close written at the line's end. The price axis does not start at zero. |
| `ui/src/charts/TradeDots.tsx` | Which trades worked, and did holding longer help? | A dot for each trade, placed by days held and return, its area in proportion to the amount paid, coloured by Brokerage (category 2) or Retirement (category 1) and labelled with its symbol to its right, or else its left. Where dots crowd, the larger dot keeps its label and a label with no room is left out; every dot is still named when pointed at. A dashed line at 365 days divides short term from long term. Pointing at a dot names its account, return, days held and gain. |
| `ui/src/charts/ValueBreakdown.tsx` | Where did the change in value come from? | One line of text, the start plus each part equalling the value now, above a 6px bar whose parts are in proportion, 2px apart. The start is grey; the parts take categories 7, 4 and 5, which pass the palette validator next to it and to each other. A part that took value away is written on the line and has no length on the bar. |
| `ui/src/charts/NetWorthLine.tsx` | How has net worth moved? | Net worth at each month end as an accent line over a faint area, the latest figure marked and written at the line's end, in a room measured for it as drawn; a screen can pass that figure without cents (`formatLatest`), as Accounts does, while the box that follows the pointer keeps them (requirement 7.25). When every month end is above 0, the axis starts at a round figure near the lowest one, not at 0 (requirement 13.27). The stretch estimated before the first known figures (balances held at their earliest, holdings valued at their first known price) is dashed up to the day every figure is known, marked "every figure known from {day}"; pointing at such a month names the parts estimated (13.28). |
| `ui/src/charts/MonthParts.tsx` | How much came from saving, markets and home values? | A bar a month: the parts that added stacked above 0 and those that took away below it, 2px apart, with a short text-coloured line at the month's net change, ringed in the surface colour where it crosses a bar. Saved takes category 5 and markets category 2, as in the mock-up; home values takes category 6. The three pass the palette validator next to each other on both surfaces (`netWorthPartColors` in `ui/src/tokens/tokens.ts`). |
| `ui/src/charts/LoanYears.tsx` | How much of each year's payments pays the loan down? | The stacked columns: a column a year until the loan is paid off, principal (category 2) at the bottom and interest in the muted colour above it (`loanPartColors`). Interest is quiet on purpose; it is named in the legend. |
| `ui/src/charts/UsualSteps.tsx` | Where does a usual month's income go? | A row for each step, named at the left with its signed amount at the right: income as a text-coloured bar, each cost a bar stepping in from the right end of what was left in its kind's colour (`kindColors`: Essential in the strong step, Discretionary in the light one; "Moved to investments" in the muted colour), and each subtotal ("Essentials covered", "Left over", "Cash grows by") as an outlined bar in bold. Rows are named directly, so there is no legend. Pointing at a row names it and its amount. |
| `ui/src/charts/CushionBar.tsx` | How many months would the cash last, against the usual 3 to 6? | One 12px bar in the accent colour over a track, the usual range shaded and named above it, months along the foot. The scale runs to 9 months and then grows in steps of 3 so a figure past it is never cut short. |
| `ui/src/charts/CashAhead.tsx` | Will the cash cover what is coming? | Cash from today and at each of the next 12 month ends as an accent line, the value axis starting at 0, a dashed muted line at 3 months of essentials named beside it, a ringed dot sized by the month's total where bills beyond the usual month fall due (a key above the chart says so), and the last figure written at the line's end. No bill is named on the chart: pointing at a month names its cash, each bill with its amount and their total (requirement 14.21). |
| `ui/src/charts/RangeLine.tsx` | Where is this heading, and how far off could it be? | The expected path as a solid 2px line (accent, or the part's category colour), a dashed 1px low line and high line (`range-edge`) either side of it and the band between them (`range-band`). Pointing at a year gives the year, the expected, low and high figures and today's dollars. The large version has a value axis through 0 when a figure is below 0, a legend naming the three series and a dashed marker for a moment on the way, such as a loan paid off. The small version has no value axis and no legend, writes the last expected figure at the line's end and is given its ticks by the screen so that charts beside each other share one scale. |
| `ui/src/charts/HistoryBar.tsx` | How far back does each account go, and where did it come from? | One 16px bar per bank or card account, all on one month scale from the earliest month any account holds (at least 24 months back) to this month, with a month named every 6 months along the foot. The days from Plaid are `history-plaid` and the days imported from a bank's file are `history-imported`, each part set off by a 2px edge in the surface colour. A legend names both. Pointing at a part gives its days, and for an import its number of transactions. A button swaps the bars for a table of the same figures. A row may carry words beside its bar, such as the day its history begins. |

Rules every chart follows:

- **Series are named in words** (requirement 7.13). A chart with 2 or more series has a
  `Legend`; a chart with 1 series is named by its title and has no legend.
- **Category colours keep their order.** A category takes the same colour everywhere, from
  `categoryColor()` in `ui/src/tokens/tokens.ts`. There is no ninth colour: more than 8
  categories means grouping the smallest into "Other".
- **One value axis.** Two measures on different scales get two charts, not two axes.
- **Text is never in a series colour.** Labels and figures use the text colours; the mark
  beside them carries the colour.
- **Sized by its chart box.** Each chart is given a width and a height, so it draws the same
  in the tests as on the screen. A screen puts every chart in a `ChartBox`
  (`ui/src/charts/ChartBox.tsx`), which measures the space and hands the chart its size.
  The chart takes the box's full width (requirement 7.20). Its height is its smallest
  height, below. A screen's main chart grows (requirement 7.21): with its row when it shares
  the row with another panel, or with the window up to 1.5 times its smallest height when
  it is alone across the width ("Filling the window", below). Where nothing can be
  measured, as in the screen tests, the box hands over its fallback size.

Amounts reach a chart as whole minor units (cents), like everywhere else on the screen. The
screen passes each chart two small functions that turn a value into text: a short one for
the axis and a full one for the box that follows the pointer.

### Filling the window

The screens of the five tabs use the window they are given:
- charts reach across their space;
- each screen's main chart grows, with its row or with the window up to a cap;
- no large area is left empty;
- no text runs over other text;
- no text runs past the edge of its chart.

These are requirements 7.20 to 7.24. Settings and the screens before sign-in are forms and lists, and are not held to this.

**How a main chart grows** (its `ChartBox`'s `grow`):

- **`"row"`, with its row.** A chart that shares its row with another panel is as tall as that row, so it lines up with the table beside it. It does not take the window's height. When its smallest height is taller than the panel beside it, the chart sets the row's height.
- **`"window"`, with the window, up to a cap.** A chart alone across the width takes the height left in the window, up to **1.5 times** its smallest height (`GROWTH_LIMIT` in `ui/src/charts/ChartBox.tsx`). Any height left after that stays empty below the screen's content. On a page already taller than the window, it stays at its smallest height. Several window charts on one screen share the height left equally.

**The limits:**

- A chart is at least **90%** as wide as its chart box.
- No empty rectangle under the header is larger than **20%** of the area judged.
  - The area runs from the header's foot to the foot of the window, or of the page when it is longer.
  - When each growing chart on the screen lines up with its row or is at its largest height, the area ends at the foot of the screen's content. The band below is the window being taller than the screen needs.
  - A screen with no growing chart is judged to the window's foot.
- Content is any line of text, chart, image, field, button or rule. Panel borders and backgrounds don't count.
- A growing chart is never shorter than its smallest height. A row chart's space ends level with what is beside it, within 16 pixels. A window chart is never taller than its largest height.
- No two pieces of text that are shown overlap, chart labels included. Two pieces overlap when they share at least 3 pixels across and 3 down, and the shared height is at least 20% of the smaller one's. Words side by side, and lines one under another, only touch. Text that is hidden, kept for screen readers only, or in the box that follows the pointer is not checked.
- No text in a chart runs past the chart's edge by more than 1 pixel (7.24). A chart's drawing cuts off whatever runs past it, so the check compares each piece's whole box, before the cut, with the drawing's box.

**Each screen's charts**, with the smallest height and, for a window chart, the largest (the main chart in bold):

| Screen | Charts (pixels) |
|---|---|
| Overview | **Net worth**, row, 260; **Spending by month**, row, 230 |
| Cash flow › Year grid, Charts | **Spending by group**, window, 340 to 510 |
| Cash flow › By category, Charts | **a group's chart**, window, 320 to 480; or **a category's chart**, window, 300 to 450 |
| Cash flow › Income, Charts | **Income by source and month**, window, 260 to 390 |
| Cash flow › Calendar | Added up by day 240 (none grows until the calendar is redrawn, #23) |
| Investments › Holdings | the opened holding's chart 230 (inside the table, so it doesn't grow) |
| Investments › Performance | **Return**, window, 300 to 450 |
| Investments › Trades | **Each trade**, row, 451 |
| Assets › Net worth | **Net worth**, window, 260 to 390; What moved it 200 |
| Assets › Debts | **each loan's chart**, window, 220 to 330 |
| Projections › Monthly | **Each month**, window, 280 to 420; A usual month (as tall as its steps); Cash, the next 12 months 230 |
| Projections › Long term | **Net worth**, row (beside Assumptions), 300; each part's chart 150 |

**The check.** `npm --prefix ui run test:fill` builds the screen and starts the engine on a fresh demo profile, in a new folder under the system's temporary folder. It never touches the owner's data folder.
- It opens every view of the five tabs in Edge at two sizes: 1280 × 800 (the window's first size) and 2560 × 1440 (the owner's screen, close to maximized).
- Each view is opened in each period and each Table or Charts choice.
- The Register and Trades are also measured with a search typed and a heading menu's choice made (Food ticked; Losses), the menu closed again.
- It runs on every push, in the Checks job.

The code is in `ui/e2e/`:
- `screen-fill.spec.ts` holds the rules;
- `measure.ts` reads the page;
- `fill-math.ts` does the arithmetic, which Vitest tests.

**Reading a failure.** Each line names the view, its choice, what is wrong and the figure. For example:

- `overview/overview (Period 1Y): "Spending by month" is 560 pixels wide, 56% of its space's 1006`. The chart isn't taking its box's width: draw it at the width its `ChartBox` hands over.
- `"Net worth" is not drawn in a chart box`. Put the chart in a `ChartBox`.
- `no chart grows, with its row or with the window`. Give the screen's main chart's `ChartBox` a `grow`: `"row"` when it shares its row with another panel, `"window"` when it is alone across the width.
  - A row chart's panel becomes a column and stretches in its row by itself (`ui/src/App.module.css`, `Panel.module.css`).
  - A window chart is given its height in script, so nothing else is needed.
- `"Net worth" ends 240 pixels above what is beside it; it should be as tall as its row`. Its box isn't stretched. Check that it is `grow="row"` and that the boxes between the row and the chart are flex columns.
- `"Return" is 760 pixels tall, over its largest height of 450`. The chart is drawn past its cap. Draw it at the height its `ChartBox` hands over.
- `the screen ends 500 pixels above the window's foot ... while a chart could still grow into that space`. A window chart isn't taking the height left.
- `an area of 38% of the screen is empty`. The screen has too little on it for the window. Draw more, or redraw it. Only while an issue for it is open, add it to the known gaps.
- `text overlaps other text: "Water bill" and "Car insurance, Gym membership"`. Two pieces of text are drawn over each other; both are named by their first 30 characters. Move or shorten one of them. Only while an issue for it is open, add it to the known gaps.
- `assets/accounts at 1280x800: text runs past the edge of its chart: "$44,854.53" by 28 px`. A chart's figure is cut off at its edge; it is named by its first 30 characters and how far it runs over. Leave it more room, or shorten it. For a line's latest figure, `endLabelRoom` in `ui/src/charts/NetWorthLine.tsx` measures the room. Only while an issue for it is open, add it to the known gaps.

**Known gaps** (`ui/e2e/known-gaps.json`) are the pages allowed, for now, to break rule 7.22, 7.23 or 7.24. Each entry gives:
- the rule: `"empty"` (7.22), `"overlap"` (7.23) or `"edge"` (7.24);
- the view;
- its choice: `""` for the view as it opens, or for example `"Period 3M"` or `"Group or category Income"`;
- the window size, as `1280x800` or `2560x1440`;
- the issue that will fix it;
- what was measured when it was added.

The check lists them in its report. It fails on an entry without an issue, and on an entry that now passes: take that one off. The list only shrinks.

### Price charts (candlesticks)

A holding's price is a close line (`PriceChart`), which Recharts draws. Recharts has no
candlestick chart, and none is built. If one is wanted later, the plan agreed with the owner
stands: add TradingView Lightweight Charts for candlesticks only, or ECharts if more is
needed. Both draw on a canvas and cannot read a stylesheet, which is why `tokenHex()` exists.
Lightweight Charts asks for a TradingView credit; its licence terms would be confirmed then.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The table of colour rules must match the requirements numbered 7.1 to 7.6 in the
`visual-style` spec, and the component, chart and screen tables must list every component in
`ui/src/components/`, every chart in `ui/src/charts/` and every screen in `ui/src/screens/`.
