# Proposal

## Why

Signing in shows the data from the last time someone pressed Refresh, which may be days old, so the first thing to do on every visit is press Refresh and wait. And when a refresh goes wrong, its message is gone as soon as the app locks or closes. In the demo of 2026-12-15, a RentCast refusal could not be read after the app closed, and a separate script had to be written to find out why (#35).

## What Changes

- **Refresh on sign-in and unlock.** Whenever a profile with 1 or more connections is opened, by sign-in, unlock or a password reset, the engine starts a refresh at once. The owner chose every sign-in and unlock, with no switch to turn it off (2026-12-18). The Refresh button stays for refreshing by hand. A profile with no connections, such as the demo, starts none and so still contacts nothing.
- **Keep the last refresh's result.** The result is kept in the encrypted profile: the overall line, the prices line, the home-values line, one line per connection, and when it ran. Settings › Connections › Last refresh shows it after the app is reopened or unlocked. Only the latest is kept. A refresh stopped by the app locking is not kept, since a locked profile cannot be written; the result before it stays.
- **The "only when the owner asks" rules widen.** Requirements 10.5 (Plaid), 12.3 (Tiingo) and 13.8 (RentCast and Zillow) now read: contacted only while carrying out a refresh the owner asked for, or one started by the owner signing in or unlocking. Nothing else changes about what is read: the app stays read-only.
- **Backup copies are kept one a day for 30 days.** Because each refresh now changes the profile file, nearly every unlock would make a new backup copy, and "the 30 newest" would reach back only a few days. Instead, the newest copy of each of the last 30 days is kept: a later sign-in on the same day replaces that day's copy (requirement 9.7). Safety copies are unchanged: they are made only when a refresh writes new data, and the 10 newest are kept.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `connected-accounts`: 10.5 widened to sign-in and unlock. Two added: 10.29, the last refresh's result is kept; 10.30, a refresh starts at sign-in and unlock.
- `market-prices`: 12.3 widened to the refresh started at sign-in and unlock.
- `real-estate`: 13.8 widened to the refresh started at sign-in and unlock.
- `profile-backup`: 9.7 becomes one backup copy a day for the last 30 days.

## Impact

- **Engine:**
  - `engine/household/connections/refresh.py`: `Refresher` saves each finished result and starts a refresh when a profile opens.
  - `engine/household/protection/signin.py`: after a profile opens, the refresh is started.
  - `engine/household/api/__init__.py`: `GET /api/connections` answers the stored result when none is in memory.
  - `engine/household/backup.py`: keeping copies by day.
  - A new migration, `009_last_refresh.sql` (layout 9).
- **Screen:** none of its parts change. The header's refresh line already shows a refresh under way, and every open view already asks again when a refresh ends. Settings › Connections › Last refresh already draws a finished result. Only the sample answers and tests change.
- **Docs:** `docs/connected-accounts.md`, `docs/backups.md`, `docs/privacy.md` (backup row), `docs/read-only.md` if it names when outside services are contacted, and `docs/local-api.md`.
- **Cost:** Plaid's Trial has no request limit. Tiingo is asked only for days not yet priced. RentCast is asked only when a home's monthly estimate is due. Frequent refreshes therefore add almost nothing.
