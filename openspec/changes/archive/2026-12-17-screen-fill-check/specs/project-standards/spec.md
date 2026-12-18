## MODIFIED Requirements

### Requirement: 6.5 Every push is checked automatically
The repository SHALL run all automated checks (engine tests, screen tests, the screen-fill check, window program tests, code style, secret scan) on every push and pull request.

**Traces to:** 6, 2
**Verified by:** Inspection: row "CI run on pull request" in `docs/inspection-checklist.md`.

#### Scenario: A pull request with a failing test
- **WHEN** a pull request is opened with a failing test
- **THEN** the pull request shows a failed check

#### Scenario: A pull request breaks the window program
- **WHEN** a pull request is opened in which the window program fails its formatting check, its linter or one of its tests
- **THEN** the pull request shows a failed check

#### Scenario: A pull request leaves a screen half empty
- **WHEN** a pull request is opened in which a view of the five tabs leaves more than 20% of the screen empty and is not a known gap
- **THEN** the pull request shows a failed check
