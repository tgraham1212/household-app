# Inspection Checklist

Some requirements cannot be proven by an automated test, because they are about settings on
GitHub or about something a person watches happen. Those requirements are verified by
**inspection** (looking at a setting) or **demonstration** (doing the thing and watching the
result), and each one has a row here recording when it was last checked and what was seen.

Re-check a row whenever the thing it covers changes.

## Inspections

| Row | Requirement | How to check | Last checked | Result |
|---|---|---|---|---|
| GitHub repository visibility | 2.4 | `gh repo view --json visibility` reports `PRIVATE` | 2026-12-11 | Passed: visibility is PRIVATE |
| CI secret scan | 2.7 | The "Secret scan" job is green on the latest pull request | 2026-12-12 | Passed: green on pull request 5, full history scanned |
| CI run on pull request | 6.5 | The "Checks" and "Window" jobs are green on the latest pull request | 2026-12-12 | Passed: green on pull request 5. Checks: code style, screen tests, screen build, style guide build, engine tests. Window: Rust format, lint and unit tests, the window build, and 33 window tests with none skipped |
| Keyboard focus ring | 7.12 | In the living style guide, open the AppHeader entry "Spending, Year grid" and press Tab through its section tabs, its views and the month stepper's buttons; each shows a ring in the accent colour | 2026-12-12 | Passed: Tab was pressed through the entry in Edge. All 5 section tabs, all 5 views and the stepper's "Previous month" button showed a solid 2-pixel ring in the accent colour, 2 pixels clear of the control; "Next month" is switched off in that entry and was skipped, as it should be. In the MonthStepper entry both buttons showed the same ring. |

## Demonstrations

| Row | Requirement | What was done | Last done | Result |
|---|---|---|---|---|
| Commit with a secret is rejected | 2.3 | A file holding a randomly generated string shaped like a GitHub access token was staged and `git commit` was run | 2026-12-11 | Passed: the secret scan reported 1 leak, the commit was refused and the branch did not move. The file was then discarded. |
| Push to main is refused | 6.6 | `main` was pushed to a throwaway local repository (allowed, as a first push), then a second push to its `main` was attempted | 2026-12-11 | Passed: the second push was refused on the PC with the message to use a branch and a pull request, and the throwaway repository's `main` did not move. A push to a branch was allowed. The throwaway repository was then deleted. |
| App starts with one command | 5.6 | `uv run household` is run on a PC with no profiles and timed until the status screen is shown in the browser it opens | 2026-12-12 | Passed, with the session key in place: `uv run household` was run with a throwaway data folder and with the browser it opens set to a headless Edge, so the page could be read. The engine listened on 127.0.0.1 only, built and opened the `demo` profile, and the browser, opened at the `/enter` address, showed the status screen (version 0.1.0, profile `demo`) 2.4 seconds after the command. The same address without the key, and the used-up key presented again, were each refused with code 401. First demonstrated 2026-12-11, when the owner confirmed the tab opened in the default browser. |
| Style guide opens with one command | 7.15 | `npm --prefix ui run storybook` is run and timed until the guide appears in the browser, listing the tokens and every component | 2026-12-12 | Passed: the owner ran the command and confirmed the guide opened in the browser within 60 seconds and listed the tokens and every component. The owner also compared the guide with rounds 3 to 5 of the mock-ups and noted no differences. |
| App starts with the network disconnected | 5.7 | With the PC's network turned off, `uv run household` was run and the screen opened | 2026-12-12 | Passed: the owner confirmed the status screen appeared in its typefaces with its icon. |
| App starts from the Start menu | 5.12 | The window program is built, `npm --prefix window run shortcut` is run, and `Household` is chosen in the Start menu. Watched for: the window within 10 seconds, the house icon in the title bar and on the taskbar, no terminal window; after closing, no `Household` or engine program in Task Manager; a second start gives one window | 2026-12-12 | Passed: the entry was created with the command and read back (target, working folder and icon as expected). The owner chose `Household` in the Start menu and confirmed each point watched for: the start, the close with nothing left in Task Manager, and one window from two starts. The automated tests cover the same points on a throwaway data folder. |
| Window starts with the network disconnected | 5.7 | With the PC's network turned off, `Household` is chosen in the Start menu and the screen is looked at | 2026-12-12 | Passed: the owner started the app from the Start menu with the network turned off and confirmed it opened and showed the screen as before. |
