# visual-style Specification

## Purpose

Defines the app's look and the living style guide that documents it: the named colours and
type every screen draws on, the contrast and colour-blindness rules those colours must meet,
how figures are shown, and the core components every later screen is assembled from.

## Requirements

### Requirement: 7.1 Colours come from named tokens
The screen SHALL take every colour it shows from the style guide's named colour tokens.

**Rationale:** One list of colours can be checked once and changed in one place.
**Traces to:** 7, 6
**Verified by:** Test: `tests/test_visual_style.py::test_screen_colours_come_from_tokens`

#### Scenario: A screen file states a colour directly
- **WHEN** a screen file other than the token list contains a colour value such as `#1a2b3c`
- **THEN** the automated check fails and names the file and the line

### Requirement: 7.2 Colour tokens are OKLCH values a standard screen can show
Every colour token SHALL be defined by OKLCH lightness, chroma and hue values that fall inside the sRGB colour range.

**Rationale:** OKLCH lets lightness be adjusted without shifting the hue, and a colour outside sRGB is displayed differently from how it was chosen.
**Traces to:** 7, 6
**Verified by:** Test: `ui/src/tokens/tokens.test.ts::every colour token is an OKLCH value inside sRGB`

#### Scenario: A token is too vivid for a standard screen
- **WHEN** a colour token's chroma places it outside the sRGB range
- **THEN** the automated check fails and names the token

### Requirement: 7.3 Text is readable on its background
Every text colour SHALL reach a contrast ratio of at least 4.5:1 against every background colour it is used on.

**Traces to:** 7, 6
**Verified by:** Test: `ui/src/tokens/tokens.test.ts::text reaches 4.5 to 1 on every background it is used on`

#### Scenario: A text colour is too faint
- **WHEN** a text colour has a contrast ratio below 4.5:1 against one of its backgrounds
- **THEN** the automated check fails and names the text colour, the background and the ratio

#### Scenario: Text on a shaded table cell
- **WHEN** a figure sits on the strongest cell shading the style guide allows
- **THEN** the figure's contrast ratio against that shading is at least 4.5:1

### Requirement: 7.4 Chart marks and focus rings stand out
Every chart mark colour and focus ring colour SHALL reach a contrast ratio of at least 3:1 against every background colour it is used on.

**Traces to:** 7, 6
**Verified by:** Test: `ui/src/tokens/tokens.test.ts::chart marks and focus rings reach 3 to 1`

#### Scenario: A category colour is too dark
- **WHEN** a category colour has a contrast ratio below 3:1 against the chart background
- **THEN** the automated check fails and names the colour, the background and the ratio

### Requirement: 7.5 Category colours are a short fixed list
The style guide SHALL provide at most 8 category colours, given to categories in one fixed order.

**Rationale:** More than 8 colours cannot be told apart reliably, and a fixed order keeps a category's colour the same on every screen.
**Traces to:** 7
**Verified by:** Test: `ui/src/tokens/tokens.test.ts::category colours are a fixed list of at most 8`

#### Scenario: The category colours are listed
- **WHEN** the category colour list is read
- **THEN** it holds between 1 and 8 colours in a set order

#### Scenario: A category appears on two charts
- **WHEN** the third category in the order is drawn on two different charts
- **THEN** it has the same colour on both

### Requirement: 7.6 Category colours work for colour-blind readers
Each pair of neighbouring category colours SHALL differ by at least 8 units of OKLab colour difference (ΔE × 100) under simulated protanopia, deuteranopia and tritanopia.

**Rationale:** Neighbouring colours sit side by side in stacked charts, where a colour-blind reader must still tell them apart.
**Traces to:** 7, 6
**Verified by:** Test: `ui/src/tokens/tokens.test.ts::neighbouring category colours stay apart for colour-blind readers`

#### Scenario: Two neighbours merge for a colour-blind reader
- **WHEN** two neighbouring category colours differ by fewer than 8 units under one of the 3 simulations
- **THEN** the automated check fails and names both colours and the simulation

### Requirement: 7.7 Gains and losses are told apart without colour
Every gain or loss figure SHALL show a plus or minus sign in addition to its colour.

**Rationale:** Colour alone fails for colour-blind readers and in a black-and-white printout.
**Traces to:** 7
**Verified by:** Test: `ui/src/components/Change.test.tsx::a gain or loss carries a sign as well as a colour`

#### Scenario: A gain
- **WHEN** a change of 4.2 percent upward is shown
- **THEN** the figure reads `+4.2%` in the gain colour

#### Scenario: A loss
- **WHEN** a change of 4.2 percent downward is shown
- **THEN** the figure reads `−4.2%` in the loss colour

#### Scenario: No change
- **WHEN** a change of 0.0 percent is shown
- **THEN** the figure reads `0.0%` in the ordinary text colour with no sign

### Requirement: 7.8 Figures line up
The screen SHALL show every monetary figure and percentage in equal-width digits.

**Rationale:** Columns of figures line up digit under digit, so amounts can be compared by eye.
**Traces to:** 7
**Verified by:** Test: `ui/src/components/Money.test.tsx::figures use equal-width digits`

#### Scenario: A column of amounts
- **WHEN** `$1,111.11` and `$8,888.88` are shown one above the other, right-aligned
- **THEN** each digit of the first sits directly above a digit of the second

### Requirement: 7.9 Totals are set apart
Every data table SHALL set its total row apart from the rows above it with a double rule.

**Rationale:** The double rule is the bookkeeper's mark for a final total, and shows at a glance which row is a sum.
**Traces to:** 7
**Verified by:** Test: `ui/src/components/DataTable.test.tsx::the total row is set apart as a total`

#### Scenario: A table with a total
- **WHEN** a table of 7 category rows and 1 total row is shown
- **THEN** the total row is the last row and carries the double rule

#### Scenario: A table without a total
- **WHEN** a table is shown with no total row
- **THEN** no row carries the double rule

### Requirement: 7.10 The header says what is open
The app header SHALL show the app icon, the app name, the name of the open profile and a read-only label.

**Rationale:** The owner can always see which profile's figures are on screen, and that nothing here can move money.
**Traces to:** 7, 3, 1
**Verified by:** Test: `ui/src/components/AppHeader.test.tsx::shows icon, name, open profile and read-only label`

#### Scenario: The demo profile is open
- **WHEN** the header is shown while `demo` is open
- **THEN** it shows the icon, `Household` and `demo profile, read-only`

#### Scenario: No profile is open
- **WHEN** the header is shown while no profile is open
- **THEN** it shows the icon, `Household` and `no profile open, read-only`

### Requirement: 7.11 Navigation has two levels
The app header SHALL offer navigation in two levels, the app's sections and the views of the current section, marking the current item of each level.

**Rationale:** The same data is viewed several ways; the first level picks the subject and the second picks the way of looking at it.
**Traces to:** 7
**Verified by:** Test: `ui/src/components/AppHeader.test.tsx::marks the current section and the current view`

#### Scenario: A view of a section is open
- **WHEN** the `Year grid` view of the `Cash flow` section is open
- **THEN** `Cash flow` is marked as the current section and `Year grid` as the current view

#### Scenario: A section with a single view
- **WHEN** the `Overview` section, which has 1 view, is open
- **THEN** `Overview` is marked as the current section, no views are listed, and the row below the tabs holds that section's own controls

#### Scenario: The app has no sections yet
- **WHEN** the header is given 0 sections
- **THEN** it shows the icon, the name and the profile line with no menu

### Requirement: 7.12 Keyboard focus is visible
Every link and control SHALL show a visible focus ring when it is reached with the keyboard.

**Rationale:** Someone moving through the screen with the Tab key must be able to see where they are.
**Traces to:** 7
**Verified by:** Inspection: row "Keyboard focus ring" in `docs/inspection-checklist.md`.

#### Scenario: Tabbing through the header
- **WHEN** the owner presses Tab until a menu item is reached
- **THEN** that item shows a ring in the focus colour

### Requirement: 7.13 Chart series are named in words
Every chart with 2 or more series SHALL name each series in a legend or a direct label.

**Rationale:** A series identified by colour alone cannot be read by a colour-blind reader.
**Traces to:** 7
**Verified by:** Test: `ui/src/charts/charts.test.tsx::every series is named in words`

#### Scenario: A stacked chart of 7 categories
- **WHEN** a stacked chart of 7 categories is shown
- **THEN** a legend names all 7 categories beside their colours

#### Scenario: A chart of 1 series
- **WHEN** a chart of 1 series is shown
- **THEN** its title names the series and it has no legend

### Requirement: 7.14 Every component is in the living style guide
Every component of the style guide SHALL have an entry in the living style guide that shows it with invented sample data.

**Rationale:** A component that is missing from the guide cannot be reviewed, and invented data keeps personal figures out of the guide.
**Traces to:** 7, 2
**Verified by:** Test: `tests/test_visual_style.py::test_every_component_has_a_catalogue_entry`, `ui/src/stories.test.tsx::every catalogue entry draws without error`

#### Scenario: A component has no entry
- **WHEN** a component exists with no entry in the living style guide
- **THEN** the automated check fails and names the component

#### Scenario: The entries are drawn
- **WHEN** the automated tests draw every entry
- **THEN** each entry draws with 0 errors

### Requirement: 7.15 The living style guide opens with one command
The living style guide SHALL open on the owner's PC from one command.

**Traces to:** 7, 5
**Verified by:** Demonstration: running the style guide command opens the guide in the browser (task 8.3).

#### Scenario: Owner opens the guide
- **WHEN** the owner runs the style guide command
- **THEN** the guide opens within 60 seconds and lists the tokens and every component

### Requirement: 7.16 The living style guide stays on this PC
The living style guide SHALL run on this PC alone, answering on the loopback address (127.0.0.1) and sending 0 usage reports.

**Rationale:** The guide is a development tool; other devices have no reason to reach it and its maker has no need to hear about it.
**Traces to:** 7, 2
**Verified by:** Test: `tests/test_visual_style.py::test_catalogue_stays_on_this_pc`

#### Scenario: The guide's settings are checked
- **WHEN** the guide's start command and settings are checked
- **THEN** the command names 127.0.0.1 as its address and usage reporting is switched off

### Requirement: 7.17 Screens without an open profile share one layout
Every screen shown while no profile is open SHALL use one centred layout headed by the app icon and the app name.

**Rationale:** Sign in, new profile, recovery key, locked and reset password are one family; the owner chose this layout from the mock-ups.
**Traces to:** 7, 8
**Verified by:** Test: `ui/src/App.test.tsx::every screen shown without an open profile uses the plate`

#### Scenario: Each of the five screens is shown
- **WHEN** the sign-in, new profile, recovery key, locked and reset password screens are each shown
- **THEN** each has the app icon and name centred above its fields, and no app header

#### Scenario: A rule must be met
- **WHEN** a field has a rule the person must meet, such as the password's minimum length
- **THEN** the rule is stated under that field, and the screen has no panel or note that explains the step

### Requirement: 7.18 Fields and buttons have clear outlines
The outline of every field and button SHALL reach a contrast of 3 to 1 against the background it is used on.

**Rationale:** A field that cannot be told from the page cannot be found; 3 to 1 is the accessibility standard's figure for the edges of controls.
**Traces to:** 7
**Verified by:** Test: `ui/src/tokens/tokens.test.ts::field and button outlines reach 3 to 1`

#### Scenario: Outline colours are checked
- **WHEN** the colour of field and button outlines is measured against each background fields and buttons are used on
- **THEN** every ratio is 3 to 1 or more

#### Scenario: A field holds a wrong value
- **WHEN** a field is marked as wrong
- **THEN** its outline takes the loss colour, and a message with a mark that is not colour alone says what is wrong

### Requirement: 7.19 Every planned view is in the menu
The app header SHALL list the 5 sections Overview, Cash flow, Investments, Assets and Projections with every view planned for each, each view not built yet opening on the words "Not built yet."

**Rationale:** The owner wants the whole frame in place, so that screens are not moved around as each part is built.
**Traces to:** 7, 7.11
**Verified by:** Test: `ui/src/App.test.tsx::lists every section and view, and unbuilt views say so`

#### Scenario: The menu once signed in
- **WHEN** a profile is open
- **THEN** the header shows Overview, Cash flow, Investments, Assets and Projections, and the app shows the Overview

#### Scenario: A view not built yet
- **WHEN** the owner opens a view that is planned but not built yet
- **THEN** the view shows "Not built yet." and nothing else

#### Scenario: Projections' views
- **WHEN** the owner opens Projections
- **THEN** its views are Monthly and Long term, and Monthly is shown first

### Requirement: 7.20 Every chart fills the width of its space
Every chart on the screens of the five tabs SHALL be at least 90% as wide as the space the screen gives it, at every window size from 1280 × 800 to 2560 × 1440.

**Rationale:** A chart drawn at a fixed width leaves empty space beside it in a larger window, which the owner has found several times (owner, 2026-12-14 and 2026-12-17).
**Traces to:** 7
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::every chart fills the width of its space`

#### Scenario: The Overview on the owner's window
- **WHEN** the Overview is shown at 2560 × 1440 with the 1Y period
- **THEN** the Net worth chart and the Spending by month chart each reach at least 90% of the width of their space

#### Scenario: A chart drawn at a fixed width
- **WHEN** a screen draws a chart 760 pixels wide in a space 1,400 pixels wide
- **THEN** the automated check fails and names the screen, the window size and the chart

### Requirement: 7.21 A screen's main chart grows with the window
The main chart of each screen of the five tabs SHALL be as tall as its row when it shares the row with another panel, and otherwise take the height left in the window up to 1.5 times its smallest height; never below its smallest height.

**Rationale:** Taller charts fill a large window, but unchecked they outgrow the table beside them and the screen (owner, 2026-12-17).
**Traces to:** 7
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::the main chart grows with the window`

#### Scenario: Performance on the owner's window
- **WHEN** Investments › Performance is shown at 2560 × 1440
- **THEN** its Return chart is 450 pixels tall, 1.5 times its smallest height of 300, and the height left below the screen's content stays empty

#### Scenario: The window at its first size
- **WHEN** Investments › Performance is shown at 1280 × 800, where its content already reaches the window's foot
- **THEN** its Return chart is 300 pixels tall, as it was before this requirement

#### Scenario: A chart beside a table on the owner's window
- **WHEN** the Overview is shown at 2560 × 1440 with the 1Y period
- **THEN** the foot of the Net worth chart's space is level with the foot of the Spending by group table beside it, within 16 pixels, and not at the window's foot

#### Scenario: A chart taller than the table beside it
- **WHEN** a chart's smallest height is greater than the height of the panel beside it
- **THEN** the chart is drawn at its smallest height and sets the row's height

#### Scenario: A chart grown past its limit
- **WHEN** a chart alone across the width is drawn taller than 1.5 times its smallest height
- **THEN** the automated check fails and names the screen, the window size, the chart, its height and its limit

### Requirement: 7.22 No screen leaves a large area empty
At 1280 × 800 and 2560 × 1440, no view of the five tabs (in any period, and By category with Income chosen) SHALL leave an empty area under the header over 20% of the screen, unless it is a known gap with the issue that fixes it.

**Rationale:** An empty screen shows less than it could (owner, 2026-12-14). The band below a screen whose charts are done growing is not counted (2026-12-17).
**Traces to:** 7
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::no screen leaves a large area empty`

#### Scenario: A screen with too little on it
- **WHEN** a view that is not a known gap is shown at 2560 × 1440 with an empty area of 30% of the screen beside its content
- **THEN** the automated check fails and names the view, its choice, the window size and the share left empty

#### Scenario: A known gap
- **WHEN** Cash flow › Recurring is listed as a known gap for issue #65 and leaves 38% of the screen empty
- **THEN** the automated check passes it and names it among the known gaps

#### Scenario: A known gap that is fixed
- **WHEN** a view listed as a known gap leaves less than 20% of the screen empty
- **THEN** the automated check fails and says to take the view off the list

#### Scenario: Settings
- **WHEN** a Settings screen is shown
- **THEN** it is not checked, because its forms and lists are expected to have space around them

#### Scenario: The band below a screen whose charts are at their limit
- **WHEN** Investments › Performance is shown at 2560 × 1440, its Return chart at its 450-pixel limit, with the window's foot below its last table
- **THEN** the band between the last table and the window's foot is not counted as empty

#### Scenario: The band below a screen with no growing chart
- **WHEN** a view with no growing chart, such as Assets › Accounts, ends halfway down the window
- **THEN** the band below its content is counted as empty

#### Scenario: Income in By category
- **WHEN** the check measures Cash flow › By category
- **THEN** it measures the view as it opens and again with Income chosen, and names the second "Group or category Income"

### Requirement: 7.23 No text overlaps other text
At 1280 × 800 and 2560 × 1440, no two pieces of visible text on a view of the five tabs, in any period, and By category also with Income chosen, SHALL overlap, chart labels included, unless listed as a known gap with the issue that fixes it.

**Rationale:** Text drawn over other text can't be read; the owner found bill names crossing on the cash chart (owner, 2026-12-17, #67).
**Traces to:** 7
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::no text overlaps other text`

#### Scenario: Two chart labels cross
- **WHEN** a chart writes two bill names so that one runs over the other
- **THEN** the automated check fails and names the view, its choice, the window size and the start of both texts

#### Scenario: Text side by side
- **WHEN** two words sit next to each other on one line, or one line sits directly under another
- **THEN** the automated check passes them, because their boxes only touch

#### Scenario: Hidden text
- **WHEN** a chart holds text that is not shown, such as the box that follows the pointer before it is pointed at, or text kept for screen readers only
- **THEN** that text is not checked

#### Scenario: A known overlap
- **WHEN** an overlap is listed as a known gap of this rule with the issue that fixes it
- **THEN** the automated check passes it, names it among the known gaps, and fails once the overlap is gone, saying to take it off the list

### Requirement: 7.24 No text runs past the edge of its chart
At 1280 × 800 and 2560 × 1440, no visible text of a chart on a view of the five tabs, in any period, and By category also with Income chosen, SHALL run past the edge of that chart, unless listed as a known gap with the issue that fixes it.

**Rationale:** Text cut off at the edge can't be read; the latest balance on Accounts was cut off and no check caught it (#82).
**Traces to:** 7, 7.23
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::no text runs past the edge of its chart`

#### Scenario: A figure cut off
- **WHEN** a chart writes its latest figure so that its end runs past the chart's right edge
- **THEN** the automated check fails and names the view, its choice, the window size and the start of the text

#### Scenario: A figure inside
- **WHEN** a chart's text ends exactly at the chart's edge or inside it
- **THEN** the automated check passes it

#### Scenario: Hidden text
- **WHEN** a chart holds text that is not shown, such as the box that follows the pointer before it is pointed at, or text kept for screen readers only
- **THEN** that text is not checked

#### Scenario: A known gap
- **WHEN** a piece of text past its chart's edge is listed as a known gap of this rule with the issue that fixes it
- **THEN** the automated check passes it, names it among the known gaps, and fails once the text fits, saying to take it off the list

### Requirement: 7.25 A line's latest figure has no cents
The latest figure written at the end of a net worth or balance line SHALL have no cents and fit inside the room left for it, while pointing at the line shows the figure as the screen's tables write it.

**Rationale:** Cents made the figure too long for the room guessed for it (#82); the exact figure is one point away (owner, 2026-12-18).
**Traces to:** 7, 7.24, 10.28
**Verified by:** Test: `ui/src/charts/charts.test.tsx::writes the latest figure without cents, with room for it`

#### Scenario: A checking account
- **WHEN** the chosen account's latest month-end balance is 44,854.53 USD
- **THEN** the line ends with "$44,855", all of it inside the chart, and pointing at that month shows "$44,854.53"

#### Scenario: A long figure in a narrow chart
- **WHEN** the latest figure is "$1,234,568" at 1280 × 800
- **THEN** the line ends far enough from the chart's right edge for the whole figure
