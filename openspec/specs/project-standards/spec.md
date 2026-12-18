# project-standards Specification

## Purpose

Sets the engineering rules that every change to the app follows, and requires that each rule
is checked automatically so the standard holds without relying on memory.

## Requirements

### Requirement: 6.1 Requirements follow one format
Every requirement SHALL carry a numbered heading, one statement with one normative verb, a **Traces to:** line and a **Verified by:** line.

**Rationale:** A uniform, traceable format shows why each requirement exists and how it is proven. Top-level needs carry no **Traces to:** line.
**Traces to:** 6
**Verified by:** Test: `tests/test_requirements.py::test_requirement_format`

#### Scenario: A requirement lacks its verification line
- **WHEN** a spec holds a requirement with no **Verified by:** line
- **THEN** the automated check fails and names the requirement

#### Scenario: A requirement names a test that does not exist
- **WHEN** a **Verified by:** line names a test that is missing from the project
- **THEN** the automated check fails and names the requirement and the test

### Requirement: 6.2 Requirement numbers are unique and permanent
Every requirement number SHALL identify one requirement for the life of the project.

**Rationale:** Reusing a number makes old references point at the wrong requirement.
**Traces to:** 6
**Verified by:** Test: `tests/test_requirements.py::test_ids_unique_and_never_reused`

#### Scenario: Two requirements share a number
- **WHEN** two requirements carry the same number
- **THEN** the automated check fails and names both

#### Scenario: A retired number is used again
- **WHEN** a new requirement carries a number listed in `openspec/retired-requirements.md`
- **THEN** the automated check fails and names the number

### Requirement: 6.3 Calculations are documented
Every calculation module SHALL have a section in `docs/calculations.md` giving its formula, data sources, plain-English description and assumptions.

**Rationale:** The owner must be able to see how every figure is produced without reading code.
**Traces to:** 6, 4
**Verified by:** Test: `tests/test_calculations_doc.py::test_every_calculation_module_is_documented`

#### Scenario: A calculation module has no section
- **WHEN** a module exists in the calculations folder with no section in `docs/calculations.md`
- **THEN** the automated check fails and names the module

### Requirement: 6.4 Feature documents stay current
Every feature document in `docs/` SHALL be registered with the code files it describes.

**Rationale:** Registration lets a check flag a document whose code changed without it.
**Traces to:** 6
**Verified by:** Test: `tests/test_feature_docs.py::test_docs_registered_and_paths_exist`

#### Scenario: A document cites a file that does not exist
- **WHEN** a feature document names a code file that is missing from the project
- **THEN** the automated check fails and names the document and the path

#### Scenario: A document is not registered
- **WHEN** a feature document exists in `docs/` with no registration
- **THEN** the automated check fails and names the document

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

### Requirement: 6.6 Changes arrive by pull request
Every change to the main branch SHALL arrive through a pull request whose checks have passed.

**Rationale:** Keeps the main branch always working and gives each change one reviewable record.
**Traces to:** 6
**Verified by:** Inspection: row "Branch protection on main" in `docs/inspection-checklist.md`; and Demonstration: a direct push to the main branch is refused on the owner's PC (task 2.5 of project-foundation).

#### Scenario: A direct push to the main branch
- **WHEN** a commit is pushed straight to the main branch from the owner's PC
- **THEN** the push is refused before it leaves the PC, with a message to use a branch

#### Scenario: A direct push that gets past the PC
- **WHEN** a commit is pushed straight to the main branch with the PC's hook skipped
- **THEN** GitHub refuses the push

#### Scenario: A pull request with a failed check
- **WHEN** a pull request's Checks, Window or Secret scan job has failed or has not finished
- **THEN** GitHub does not let it be merged
