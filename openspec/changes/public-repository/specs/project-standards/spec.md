## MODIFIED Requirements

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
