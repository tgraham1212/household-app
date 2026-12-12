# Spec Delta

## ADDED Requirements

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
