# Spec Delta

## ADDED Requirements

### Requirement: 5.8 The engine answers its own session only
The engine SHALL answer only requests that carry the key of its current session.

**Rationale:** Without a key, any program or web page on the PC could ask the engine for financial figures.
**Traces to:** 5, 2
**Verified by:** Test: `tests/test_app_shell.py::test_requests_without_the_session_key_are_refused`

#### Scenario: A request arrives without the session key
- **WHEN** a request for an API path or for one of the screen's files arrives without the session key
- **THEN** the engine refuses it with code 401 and the answer holds 0 items of app data

#### Scenario: A request arrives with the session key
- **WHEN** a request arrives with the current session key
- **THEN** the engine answers it as the local API describes

#### Scenario: A key from an earlier start is used
- **WHEN** a request carries the session key of an earlier start of the engine
- **THEN** the engine refuses it with code 401

### Requirement: 5.9 The start-up key works once
The engine SHALL exchange its start-up key for a session key 1 time per start.

**Rationale:** The start-up key travels in an address, which a browser may record; a key that works once is worthless afterwards.
**Traces to:** 5, 2
**Verified by:** Test: `tests/test_app_shell.py::test_start_up_key_works_once`

#### Scenario: The start-up key is presented for the first time
- **WHEN** the start-up key is presented to the engine for the first time
- **THEN** the engine issues a session key that page scripts cannot read and that accompanies only requests made from the engine's own pages, and sends the caller on to the screen

#### Scenario: The start-up key is presented again
- **WHEN** the start-up key is presented a second time
- **THEN** the engine refuses it with code 401 and issues 0 session keys

#### Scenario: A wrong key is presented
- **WHEN** a key other than the start-up key is presented
- **THEN** the engine refuses it with code 401, and the true start-up key still works afterwards

#### Scenario: The engine is started twice
- **WHEN** the engine is started 2 times
- **THEN** each start has its own start-up key, made from at least 32 random bytes

### Requirement: 5.10 Pages are limited to the engine by a content security policy
The engine SHALL send, with every page it serves, a content security policy that limits the page to loading from and connecting to the engine's own address.

**Rationale:** The window's browser part then enforces while the app runs what requirement 5.7 checks in the code.
**Traces to:** 5, 2
**Verified by:** Test: `tests/test_app_shell.py::test_pages_carry_a_content_security_policy`

#### Scenario: The screen's page is requested
- **WHEN** the screen's page is requested with the session key
- **THEN** the answer carries a content security policy whose default source is the engine itself

#### Scenario: The policy is read
- **WHEN** every source named in the policy is listed
- **THEN** the list holds 0 addresses other than the engine's own
