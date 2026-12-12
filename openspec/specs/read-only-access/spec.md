# read-only-access Specification

## Purpose

Guarantees that the app can read financial data and has no way to act on an account. The
guarantee comes from how the app is built, so it holds for every data source added later.

## Requirements

### Requirement: 1.1 Data sources fetch only
Every data source SHALL expose fetch operations only (accounts, balances, transactions, holdings, prices).

**Rationale:** If the shared definition of a data source has no operation that changes an account, no data source can offer one.
**Traces to:** 1
**Verified by:** Test: `tests/test_read_only.py::test_source_interface_is_fetch_only`

#### Scenario: A data source is inspected
- **WHEN** the operations of the data source definition are listed
- **THEN** each operation name begins with `fetch_`

#### Scenario: A data source adds another kind of operation
- **WHEN** a data source declares a public operation whose name does not begin with `fetch_`
- **THEN** the automated check fails and names that operation

### Requirement: 1.2 Financial services are contacted with read requests only
The app SHALL send only read requests (HTTP GET) to financial services.

**Rationale:** Requests that create or change something (POST, PUT, PATCH, DELETE) are how money gets moved.
**Traces to:** 1
**Verified by:** Test: `tests/test_read_only.py::test_engine_sends_get_requests_only`

#### Scenario: Code that sends a changing request is added
- **WHEN** engine code that sends a POST, PUT, PATCH or DELETE request to an outside service is added
- **THEN** the automated check fails and names the file and line

#### Scenario: Code as delivered by this change
- **WHEN** the automated check runs on the engine
- **THEN** it passes with 0 findings

### Requirement: 1.3 Credentials are read-scope
The app SHALL accept a financial-service credential only when it grants read access alone.

**Rationale:** A credential that cannot move money is the last line of defence if the code is wrong.
**Traces to:** 1, 2
**Verified by:** Gap: this change stores no financial credentials; the aggregator-sync change adds the test.
**TBR:** Verification method settled when the aggregator vendor is chosen; target 2027-06-30.

#### Scenario: Owner supplies a credential
- **WHEN** the owner connects a financial service
- **THEN** the app stores a read-only access token and never asks for the account's login password
