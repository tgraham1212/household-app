# app-shell Specification

## Purpose

Describes the running app that every later feature is added to: an engine on the owner's PC
that answers requests, and a screen that shows what the engine provides.

## Requirements

### Requirement: 5.1 The engine answers this PC only
The engine SHALL accept connections on the loopback address (127.0.0.1) alone.

**Rationale:** Other devices on the home network or the internet have no reason to reach the app.
**Traces to:** 5, 2
**Verified by:** Test: `tests/test_app_shell.py::test_engine_binds_loopback_only`

#### Scenario: The engine starts
- **WHEN** the engine is started
- **THEN** it listens on 127.0.0.1 and on 0 other addresses

#### Scenario: A start is requested on another address
- **WHEN** the engine is asked to listen on an address other than 127.0.0.1
- **THEN** it stops with a message naming the problem

### Requirement: 5.2 The engine reports its status
The engine SHALL report its version, the name of the open profile and the name of a locked profile on request.

**Rationale:** Gives the screen, the tests and the owner one place to confirm the app is running and on which data.
**Traces to:** 5, 3
**Verified by:** Test: `tests/test_app_shell.py::test_status_reports_version_and_profile`

#### Scenario: Status is requested with the demo profile open
- **WHEN** status is requested while `demo` is open
- **THEN** the answer holds the app version and the profile name `demo`

#### Scenario: Status is requested before anyone has signed in
- **WHEN** status is requested while no profile is open and none is locked
- **THEN** the answer holds the app version and names no profile

#### Scenario: Status is requested while a profile is locked
- **WHEN** status is requested after `home` was open and has been locked
- **THEN** the answer holds the app version, names no open profile and names `home` as locked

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

### Requirement: 5.4 The screen shows the app's status
The screen SHALL show the app name, the app version and the name of the open profile.

**Traces to:** 5, 3
**Verified by:** Test: `ui/src/App.test.tsx::shows version and open profile`

#### Scenario: The screen is opened with the demo profile
- **WHEN** the owner opens the screen while `demo` is open
- **THEN** the screen shows the app name, the version and `demo`

#### Scenario: The engine is not running
- **WHEN** the screen is opened and the engine does not answer within 5 seconds
- **THEN** the screen shows a message that the engine is not running

### Requirement: 5.5 The screen gets its data from the engine alone
The screen SHALL obtain all of its data through the engine's local API.

**Rationale:** A screen with one source of data and no dependence on a particular browser can later run in its own window unchanged.
**Traces to:** 5
**Verified by:** Test: `tests/test_app_shell.py::test_ui_has_single_data_client`

#### Scenario: Screen code is checked
- **WHEN** the screen's code is checked for network requests
- **THEN** every request is made by the one API client module and goes to the engine

### Requirement: 5.6 The app starts with one command
The app SHALL start the engine and open the screen from one command.

**Traces to:** 5
**Verified by:** Demonstration: running the start command opens the status screen (task 8.2).

#### Scenario: Owner starts the app
- **WHEN** the owner runs the start command
- **THEN** the engine starts and the screen opens within 10 seconds

### Requirement: 5.7 The screen loads from the app's own files
The screen SHALL load every font, stylesheet, script and image from the app's own files.

**Rationale:** A font or script fetched from an outside address tells that address when the app is used, and stops the app working offline.
**Traces to:** 5, 2
**Verified by:** Test: `tests/test_app_shell.py::test_ui_loads_no_outside_resources`

#### Scenario: A stylesheet names an outside font address
- **WHEN** a screen stylesheet or page names a font, stylesheet, script or image at an outside address
- **THEN** the automated check fails and names the file and the line

#### Scenario: The PC is offline
- **WHEN** the owner opens the screen with the PC disconnected from the internet
- **THEN** the screen appears in its own typefaces with its icon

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
