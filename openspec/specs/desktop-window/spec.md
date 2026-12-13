# desktop-window Specification

## Purpose

Describes the Windows program that is the everyday way into the app: how it starts and stops
the engine, what its window may show, and what the page inside the window may do.

## Requirements

### Requirement: 5.11 The app opens in a window of its own
The window program SHALL show the app's screen in 1 window titled `Household`.

**Rationale:** A window of its own keeps the figures apart from a general browser's tabs, extensions and history.
**Traces to:** 5
**Verified by:** Test: `tests/test_window_e2e.py::test_window_opens_on_the_engine`

#### Scenario: The window program is started
- **WHEN** the window program is started on a PC where the app is not running
- **THEN** within 10 seconds exactly 1 window titled `Household` is open and has loaded the screen from the engine the window program started

#### Scenario: The engine's address is checked
- **WHEN** the address of the engine started by the window program is read
- **THEN** it is 127.0.0.1 with a port that was free at that start

### Requirement: 5.12 The app starts from the Start menu
The app SHALL start from a Start menu entry named `Household` that carries the app icon.

**Rationale:** The everyday way in needs no terminal and no typed command.
**Traces to:** 5
**Verified by:** Demonstration: the owner starts the app from the Start menu and sees the window, the icon and no terminal window (task 8.4).

#### Scenario: Owner starts the app from the Start menu
- **WHEN** the owner chooses `Household` in the Start menu
- **THEN** the window appears within 10 seconds, the window's title bar and its taskbar button show the house icon, and 0 terminal windows appear

#### Scenario: The Start menu entry is removed
- **WHEN** the owner runs the documented command that removes the entry
- **THEN** the Start menu holds 0 entries named `Household` and the owner's profiles are untouched

### Requirement: 5.13 The engine stops when the window program ends
The window program SHALL stop the engine it started within 5 seconds of ending, however it ends.

**Rationale:** An engine left running would keep answering requests with no window to show that it is there.
**Traces to:** 5, 2
**Verified by:** Test: `tests/test_window_e2e.py::test_engine_stops_however_the_window_ends`

#### Scenario: The window is closed normally
- **WHEN** the owner closes the window
- **THEN** within 5 seconds 0 programs started by the window program are running and the engine's port accepts 0 connections

#### Scenario: The window program is ended by force
- **WHEN** the window program is ended abruptly, as a crash or Task Manager would end it
- **THEN** within 5 seconds 0 programs started by the window program are running and the engine's port accepts 0 connections

### Requirement: 5.14 One copy of the app runs at a time
The app SHALL run as 1 copy per Windows user at a time.

**Rationale:** Two engines working on one profile could disagree about what it holds.
**Traces to:** 5
**Verified by:** Test: `tests/test_window_e2e.py::test_second_start_hands_over_to_the_first`

#### Scenario: The app is started while it is already open
- **WHEN** the window program is started while a copy is already running
- **THEN** the open window comes to the front, the second copy ends within 5 seconds, and exactly 1 engine is running

### Requirement: 5.15 The window shows the engine's pages only
The window SHALL load pages, and everything a page asks for, from the engine's own address alone.

**Rationale:** A window that cannot ask anything of another address cannot be used to show a page from anywhere else or to carry figures to one.
**Traces to:** 5, 2
**Verified by:** Test: `tests/test_window_e2e.py::test_window_stays_on_the_engine_address`

#### Scenario: A page asks to go to another address
- **WHEN** a page in the window asks to load an address other than the engine's
- **THEN** the window stays on the engine's page and 0 requests reach the other address

#### Scenario: A page asks another address for a picture or for data
- **WHEN** a page in the window asks an address other than the engine's for a picture or for data
- **THEN** 0 requests reach the other address

#### Scenario: A page asks for a new window
- **WHEN** a page in the window asks to open a new window
- **THEN** 0 new windows open

### Requirement: 5.16 The page has no access to the PC
The window program SHALL refuse every request from a page to use a function of the PC.

**Rationale:** The page needs the engine's local API and nothing more; a page that could reach files or programs is the largest risk a desktop window adds.
**Traces to:** 5, 1, 2
**Verified by:** Test: `tests/test_window_rules.py::test_window_grants_the_page_nothing`, `tests/test_window_e2e.py::test_page_calls_to_the_pc_are_refused`

#### Scenario: A page calls a function of the PC
- **WHEN** a page in the window asks the window program to change the window's title, read a file or start a program
- **THEN** each request is refused and nothing on the PC changes

#### Scenario: Code that grants the page a permission is added
- **WHEN** a permission for pages, or a function that pages can call, is added to the window program
- **THEN** the automated check fails and names the file

### Requirement: 5.17 The window remembers its place
The window SHALL reopen at the size and position it had when it was last closed.

**Traces to:** 5
**Verified by:** Test: `tests/test_window_e2e.py::test_window_reopens_where_it_was_left`

#### Scenario: The window is moved, closed and reopened
- **WHEN** the window is moved to 180, 140 and sized to 1320 by 840 pixels, closed, and the app is started again
- **THEN** the window opens at 180, 140 with a size of 1320 by 840 pixels

#### Scenario: The app is started for the first time
- **WHEN** the app is started with no remembered size
- **THEN** the window's content area is 1280 by 800 pixels

#### Scenario: The owner shrinks the window
- **WHEN** the owner drags the window's edge inward as far as it goes
- **THEN** the window's content area stays at least 1100 by 700 pixels

### Requirement: 5.18 A failed start is explained
The window program SHALL show a message naming the problem whenever the engine it started is not answering.

**Rationale:** An empty or frozen window gives the owner nothing to act on.
**Traces to:** 5
**Verified by:** Test: `tests/test_window_e2e.py::test_failed_start_shows_a_message`

#### Scenario: The engine does not start
- **WHEN** the engine has not answered 15 seconds after the window program started it
- **THEN** a message says the engine did not start and quotes the engine's own last words, 0 app windows are shown, and after the message is closed 0 programs started by the window program are running

#### Scenario: The engine stops while the window is open
- **WHEN** the engine stops while the window is open
- **THEN** within 5 seconds a message says the engine has stopped, and the window program ends when the message is closed
