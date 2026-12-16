## MODIFIED Requirements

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
