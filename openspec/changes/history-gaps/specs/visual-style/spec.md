## ADDED Requirements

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
