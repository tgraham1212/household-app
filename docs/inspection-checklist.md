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
| CI secret scan | 2.7 | The "Secret scan" job is green on the latest pull request | 2026-12-11 | Passed: green on pull request 1, full history scanned |
| CI run on pull request | 6.5 | The "Checks" job is green on the latest pull request | 2026-12-11 | Passed: green on pull request 1 (code style, screen tests and build, 61 engine tests) |

## Demonstrations

| Row | Requirement | What was done | Last done | Result |
|---|---|---|---|---|
| Commit with a secret is rejected | 2.3 | A file holding a randomly generated string shaped like a GitHub access token was staged and `git commit` was run | 2026-12-11 | Passed: the secret scan reported 1 leak, the commit was refused and the branch did not move. The file was then discarded. |
| Push to main is refused | 6.6 | `main` was pushed to a throwaway local repository (allowed, as a first push), then a second push to its `main` was attempted | 2026-12-11 | Passed: the second push was refused on the PC with the message to use a branch and a pull request, and the throwaway repository's `main` did not move. A push to a branch was allowed. The throwaway repository was then deleted. |
| App starts with one command | 5.6 | `uv run household --no-browser` was run on a PC with no profiles | 2026-12-11 | Passed: the engine answered in 1.2 seconds on 127.0.0.1 only, built and opened the `demo` profile, and served the built screen page. The owner then ran `uv run household` and confirmed the browser window opened and showed the Household screen correctly. |
