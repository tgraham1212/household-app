# Design

## Context

See proposal.md for why. How it works today:

- **The refresh runner.** A refresh runs in the engine's `Refresher` (`engine/household/connections/refresh.py`), on its own thread. Its state is idle, running or finished, and the finished state holds the result. That state lives only in memory, and `forget()` drops it when the app locks.
- **What the screen does.** `GET /api/connections` answers the state for the open profile. The screen polls it while a refresh runs, shows "Refreshing…" in the header's refresh line, and asks every open view for its data again when the refresh ends. Settings › Connections draws a finished result in its Last refresh panel.
- **Signing in.** Sign-in, unlock and a password reset all open the profile through `SignIn._hold` (`engine/household/protection/signin.py`), which first makes the backup copy (requirement 9.6). Locking closes the profile; a refresh still running then stops at its next check with "The app was locked…".
- **Copies.** Safety copies are made only when a refresh writes data (`before_bulk_rewrite`). The 10 newest are kept. Backup copies are made at sign-in when the file differs from the newest copy, and the 30 newest are kept (`engine/household/backup.py`).

## Goals / Non-Goals

**Goals:**
- A refresh starts in the engine itself when a profile opens, so the screen needs no new request.
- The last result survives locking and closing, inside the encrypted profile.
- Backups still reach back a month.

**Non-Goals:**
- No history of refreshes, and no timer refresh while the app stays open.
- No change to what a refresh reads, or how.
- No change to the Connections screen's layout.

## Decisions

### 1. The engine starts the refresh when a profile opens

`SignIn` gains an "on open" hook, called at the end of `_hold`. `create_app` connects that hook to the refresher. If the opened profile has 1 or more connections, the hook starts a refresh and records it as the open profile's refresh (`working_for["refresh"]`), as the Refresh route does now. A new profile, or the demo, has no connections, so nothing starts.

*Alternative:* the screen sends `POST /api/connections/refresh` after a sign-in succeeds. Rejected: there are three ways a profile opens (sign-in, unlock and reset), each would need the request, and an engine test could not prove that signing in starts a refresh.

### 2. A refresh still ending is followed, not refused

If the app locks during a refresh and is unlocked at once, the old refresh may still be running: it stops only at its next check. `Refresher.start` refuses while busy, which is right for the Refresh button. The sign-in hook uses a new `start_after`, which remembers the profile and starts its refresh when the running one ends, if that profile is still open. Only one is ever waiting; a newer sign-in replaces it.

### 3. The result is kept in a one-row table

Migration `009_last_refresh.sql` (layout 9) adds a `last_refresh` table:
- `id` is always 1;
- `at` is when the refresh ran;
- `result` is the result as JSON text, in the same shape `GET /api/connections` answers.

*Alternative:* a row in `settings`. Rejected: that table holds the owner's choices, read as text by the Assumptions screen and projections; a refresh's result is a record of what happened.

### 4. Saved once, after every finished refresh

`Refresher._work` saves the result in its own `profile.change()` after `refresh()` returns, whatever the path: a full read, "There are no connections to refresh.", Plaid unreachable, or an error. It is not saved when the profile has closed (the locked case, so the earlier result stays). This write is not a bulk rewrite, so no safety copy is made. If the save itself fails, the result is still shown from memory and nothing else changes.

*Alternative:* save inside the refresh's own write. Rejected: the early exits and errors never reach that write, and those are the results most worth keeping.

### 5. The stored result fills in when memory has none

`connections_now()` answers, in order:
1. the refresher's state when it belongs to the open profile;
2. otherwise the stored result, as `{"state": "finished", "result": …}`;
3. otherwise idle.

The screen's `RefreshState` type already fits, so the screen does not change. `forget()` stays as it is, so another profile never sees this one's result in memory, and the stored one belongs to its own profile.

### 6. Backup copies are kept by day

After a backup copy is written, copies are pruned: within each day, only the newest copy is kept, and only the 30 newest days. A day is the PC's local date of the copy's time; the file name keeps its UTC time. The same pruning cleans up an existing backup folder on the first copy after the update. Safety copies keep the 10-newest rule: they are for undoing one bad refresh, and the newest is what matters.

### 7. Tests use the fake Plaid already in `tests/test_refresh.py`

- **New engine tests:** the result is kept, and a refresh starts at sign-in. Each sign-in test checks that no refresh starts for 0 connections.
- **Updated tests:** the three "contacted only on request" tests gain the sign-in case. `tests/test_backup.py` replaces the thirty-copies test with the one-a-day test.
- **Screen tests:** gain a case where the stored result is shown on opening Connections. No real service is contacted.

## Risks / Trade-offs

- [Every unlock now saves the profile file (the result), so sign-ins nearly always differ from the newest backup] → Decision 6 keeps a month of backups, one a day.
- [The PC is offline at an unlock] → The refresh ends with "Plaid could not be reached". That shows in the header and Last refresh, and the data already held stays.
- [The app locks again within a minute, during the refresh] → The refresh stops with nothing half-written, as today; the earlier result stays (Decision 4); the next unlock starts again.
- [A same-day backup copy replaces the morning's] → If something goes wrong in the afternoon, the safety copies (10 newest) still hold the state before each refresh that wrote data.
- [Plaid may limit frequent calls] → Not seen on the Trial. A refusal shows per connection in Last refresh, and the next unlock tries again.

## Migration Plan

Migration 009 runs as the profile is opened after the update, like earlier layouts. The backup folder is pruned to one copy a day at the first backup copy afterwards. To roll back, sign in with the older app version to a copy made before the update: a profile at layout 9 is refused by an app that knows only layout 8.
