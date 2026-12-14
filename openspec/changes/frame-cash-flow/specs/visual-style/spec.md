# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: 7.19 Every planned view is in the menu
The app header SHALL list the 5 sections Overview, Cash flow, Investments, Assets and Projections with every view planned for each, each view not built yet opening on the words "Not built yet."

**Rationale:** The owner wants the whole frame in place, so that screens are not moved around as each part is built.
**Traces to:** 7, 7.11
**Verified by:** Test: `ui/src/App.test.tsx::lists every section and view, and unbuilt views say so`

#### Scenario: The menu once signed in
- **WHEN** a profile is open
- **THEN** the header shows Overview, Cash flow, Investments, Assets and Projections, and the app shows the Overview

#### Scenario: A view not built yet
- **WHEN** the owner opens Investments › Performance before it is built
- **THEN** the view shows "Not built yet." and nothing else
