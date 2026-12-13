# read-only-access Specification

## Purpose

Guarantees that the app can read financial data and has no way to act on an account. The
guarantee comes from how the app is built, so it holds for every data source added later.

## Requirements

### Requirement: 1.1 Data sources fetch only
Every data source SHALL expose fetch operations only (accounts, balances, transactions, holdings, prices, investment activity, card and loan details).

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
The app SHALL send to financial services only HTTP GET requests and HTTP POST requests to the addresses on its written list, each of which reads data or sets up a read-only connection.

**Rationale:** Plaid uses POST for every call, including pure reads, so the kind of request no longer tells a read from a change; naming every allowed address does.
**Traces to:** 1
**Verified by:** Test: `tests/test_read_only.py::test_engine_sends_read_requests_only`, `tests/test_read_only.py::test_post_is_refused_off_the_written_list`

#### Scenario: Code that sends a changing request is added
- **WHEN** engine code that sends a PUT, PATCH or DELETE request to an outside service, or a POST outside the one listed-address function, is added
- **THEN** the automated check fails and names the file and line

#### Scenario: A POST to an address that is not listed
- **WHEN** the engine is asked to send a POST to an address missing from the written list, on a host that is on the allow list
- **THEN** the request is refused before anything leaves the PC

#### Scenario: The written list is inspected
- **WHEN** the written list of POST addresses is read
- **THEN** it holds 9 addresses, each with a stated reason, and none of them is an address that moves money, moves holdings or removes a login

#### Scenario: Code as delivered by this change
- **WHEN** the automated check runs on the engine
- **THEN** it passes with 0 findings

### Requirement: 1.3 Credentials are read-scope
The app SHALL accept a financial-service credential only when it grants read access alone.

**Rationale:** A credential that cannot move money is the last line of defence if the code is wrong.
**Traces to:** 1, 2
**Verified by:** Test: `tests/test_connections.py::test_only_read_logins_are_accepted`

#### Scenario: Owner supplies a credential
- **WHEN** the owner connects a financial service
- **THEN** the app stores a read-only access token and never asks for the account's login password

#### Scenario: A login with read products only
- **WHEN** a login is offered whose products are transactions, investments and liabilities, or fewer
- **THEN** the login is accepted

#### Scenario: A login with any other product
- **WHEN** a login is offered whose products include one outside transactions, investments and liabilities
- **THEN** the login is refused with a message naming the product, and its token is not stored

#### Scenario: A stored login gains a product
- **WHEN** a refresh finds that a connection's login now carries a product outside the three
- **THEN** that connection is not read and is reported as needing attention
