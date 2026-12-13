# Spec Delta

## ADDED Requirements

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
