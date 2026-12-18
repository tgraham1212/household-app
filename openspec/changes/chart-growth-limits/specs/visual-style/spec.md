## MODIFIED Requirements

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
At 1280 × 800 and 2560 × 1440, no view of the five tabs, in any period or Table and Charts choice, SHALL leave an empty area under the header larger than 20% of the screen, unless listed as a known gap with the issue that fixes it.

**Rationale:** An empty screen shows less than it could (owner, 2026-12-14). The band below content whose charts are lined up or capped is the window's surplus (2026-12-17).
**Traces to:** 7
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::no screen leaves a large area empty`

#### Scenario: A screen with too little on it
- **WHEN** a view that is not a known gap is shown at 2560 × 1440 with an empty area of 30% of the screen beside its content
- **THEN** the automated check fails and names the view, its choice, the window size and the share left empty

#### Scenario: A known gap
- **WHEN** Cash flow › Calendar is listed as a known gap for issue #23 and leaves 68% of the screen empty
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

## ADDED Requirements

### Requirement: 7.23 No text overlaps other text
At 1280 × 800 and 2560 × 1440, no two pieces of visible text on a view of the five tabs, in any period or Table and Charts choice, SHALL overlap, chart labels included, unless listed as a known gap with the issue that fixes it.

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
