## ADDED Requirements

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
On each screen of the five tabs that has a chart, the main chart SHALL take the height left in the window once the screen's other content is drawn, and SHALL never be drawn shorter than its smallest height in the style guide.

**Rationale:** In a tall window a chart of fixed height leaves the bottom of the screen empty; the owner chose taller charts over empty space (owner, 2026-12-17).
**Traces to:** 7
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::the main chart grows with the window`

#### Scenario: Performance on the owner's window
- **WHEN** Investments › Performance is shown at 2560 × 1440
- **THEN** its Return chart is taller than its smallest height of 300 pixels, and the screen ends within 20% of the window's foot

#### Scenario: The window at its first size
- **WHEN** Investments › Performance is shown at 1280 × 800, where its content already reaches the window's foot
- **THEN** its Return chart is 300 pixels tall, as it was before this requirement

### Requirement: 7.22 No screen leaves a large area empty
At 1280 × 800 and 2560 × 1440, no view of the five tabs, in any period or Table and Charts choice, SHALL leave an empty area under the header larger than 20% of the screen, unless listed as a known gap with the issue that fixes it.

**Rationale:** An empty screen shows less than it could (owner, 2026-12-14); listing today's gaps lets the check start before every screen is redrawn.
**Traces to:** 7
**Verified by:** Test: `ui/e2e/screen-fill.spec.ts::no screen leaves a large area empty`

#### Scenario: A screen with too little on it
- **WHEN** a view that is not a known gap is shown at 2560 × 1440 with an empty area of 30% of the screen under its content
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
