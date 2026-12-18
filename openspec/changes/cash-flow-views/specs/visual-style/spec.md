## MODIFIED Requirements

### Requirement: 7.22 No screen leaves a large area empty
At 1280 × 800 and 2560 × 1440, no view of the five tabs, in any period, and By category also with Income chosen, SHALL leave an empty area under the header larger than 20% of the screen, unless listed as a known gap with the issue that fixes it.

**Rationale:** An empty screen shows less than it could (owner, 2026-12-14). The band below a screen whose charts are done growing is not counted (2026-12-17). The Table and Charts switch is gone, and Income is now a choice in By category with a layout of its own (2026-12-17).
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
