# Spec Delta

## MODIFIED Requirements

### Requirement: 5.3 The engine's requests change local data only
The engine SHALL limit its data-changing requests to the owner's local records (profiles, connections and the data read through them, categories, settings).

**Rationale:** Editing a category, creating a profile or storing what a refresh read is allowed; nothing the screen can ask for changes a financial account.
**Traces to:** 5, 1
**Verified by:** Test: `tests/test_app_shell.py::test_changing_routes_are_local_only`

#### Scenario: The engine's requests are listed
- **WHEN** every request the engine accepts is listed
- **THEN** each data-changing request is on the documented list of local-record requests

#### Scenario: A refresh is asked for
- **WHEN** the screen asks the engine for a refresh
- **THEN** the only things changed are records in the open profile, and every request sent outside the PC is a read
