# Spec Delta

## ADDED Requirements

### Requirement: 2.8 API answers are kept out of browser storage
The engine SHALL mark every answer from its local API as not to be stored (`Cache-Control: no-store`).

**Rationale:** A browser, and the window's browser part, keeps a cache on disk outside the profile; figures must not be copied into it.
**Traces to:** 2
**Verified by:** Test: `tests/test_privacy.py::test_api_answers_are_marked_not_to_be_stored`

#### Scenario: An API request is answered
- **WHEN** the engine answers any request to its local API
- **THEN** the answer is marked as not to be stored

#### Scenario: An API request is refused
- **WHEN** the engine refuses a request to its local API
- **THEN** the refusal is marked as not to be stored

### Requirement: 2.9 The window program's own code connects to this PC only
The window program's own code SHALL connect to the loopback address (127.0.0.1) alone.

**Rationale:** The window program needs to reach the engine and nothing else; with no networking library in it, it has no means to send data anywhere.
**Traces to:** 2, 5
**Verified by:** Test: `tests/test_window_rules.py::test_window_program_has_no_network_library`

#### Scenario: A networking package is added to the window program
- **WHEN** a package that can contact other computers is added to the window program
- **THEN** the automated check fails and names the package

#### Scenario: The window program's code names an outside address
- **WHEN** the window program's code or settings name an address other than 127.0.0.1
- **THEN** the automated check fails and names the file and the line

#### Scenario: Code as delivered by this change
- **WHEN** the automated check runs on the window program
- **THEN** it passes with 0 findings

### Requirement: 2.10 The running window makes no outside connection
The running window SHALL open 0 network connections to addresses outside the PC.

**Rationale:** A connection the window makes on its own counts against need 2, whatever it carries.
**Traces to:** 2, 5
**Verified by:** Test: `tests/test_window_e2e.py::test_running_window_makes_no_outside_connection`

#### Scenario: A first-ever start is watched
- **WHEN** the app is started with no files kept from an earlier start, and every program the window program starts is watched for 75 seconds
- **THEN** 0 connections are opened to any address other than 127.0.0.1

#### Scenario: An everyday start is watched
- **WHEN** the app is started again with the files the first start left, and every program the window program starts is watched for 75 seconds
- **THEN** 0 connections are opened to any address other than 127.0.0.1
