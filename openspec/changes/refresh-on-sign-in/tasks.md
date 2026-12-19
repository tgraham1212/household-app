# Tasks

I build this alone, in order, without helpers: it is small and every group touches the refresh runner. This plan merges on its own. The build goes in a new branch and pull request once the owner says to apply it.

## 1. Keep the last refresh's result (10.29)

- [x] 1.1 Test first: write `tests/test_refresh.py::test_last_result_is_kept` (replacing the plan's placeholder) with the fake Plaid already in that file. It covers:
  - a refresh with one connection refused and RentCast refusing, then lock and sign in again: the same lines and time come back from `GET /api/connections`;
  - two refreshes: only the second is kept;
  - a lock during a refresh: the earlier result stays;
  - "There are no connections to refresh." and Plaid unreachable are kept too.

  Verify that it fails before the build.
- [x] 1.2 Add `engine/household/storage/migrations/009_last_refresh.sql` (layout 9) with the one-row `last_refresh` table (design Decision 3), and raise the layout the app brings a profile up to. Verify with the storage tests and `tests/test_migrations*` if present: a layout 8 profile opens and gains the table.
- [x] 1.3 In `Refresher._work`, save each finished result in its own write unless the profile has closed (Decision 4). In `connections_now()`, answer the stored result when memory has none for the open profile (Decision 5). Verify with 1.1 and the whole `tests/test_refresh.py`.
- [x] 1.4 Screen: add a sample answer with a stored result, and a `ConnectionsScreen.test.tsx` case showing Last refresh from it on opening. Verify with `npx vitest run src/screens/ConnectionsScreen.test.tsx`.
- [x] 1.5 Docs: in `docs/connected-accounts.md`, say that the last result is kept and where, and list the `last_refresh` table wherever the profile's tables are listed. Verify that the feature-docs check passes.

## 2. Refresh at sign-in and unlock (10.30, 10.5, 12.3, 13.8)

- [x] 2.1 Test first: write `tests/test_refresh.py::test_refresh_starts_at_sign_in` (replacing the placeholder). It covers:
  - sign-in, unlock and password reset each start a refresh of a profile with connections;
  - a profile with 0 connections starts none;
  - an unlock while the locked profile's refresh is still ending starts the new one after it.

  Widen `test_plaid_is_contacted_only_on_request`, `tests/test_market_prices.py::test_tiingo_is_contacted_only_on_request` and `tests/test_real_estate.py::test_rentcast_and_zillow_are_contacted_only_on_request` to the new scenarios: 0 requests at sign-in with 0 connections; requests only until the sign-in's refresh ends. Verify that the new cases fail before the build.
- [x] 2.2 Give `SignIn` an "on open" hook called at the end of `_hold`, and `Refresher` a `start_after` that waits for a running refresh (Decisions 1 and 2). Connect them in `create_app`, setting `working_for["refresh"]`. Verify with 2.1, `tests/test_read_only.py`, `tests/test_privacy.py` and the whole `uv run pytest`.
- [x] 2.3 Screen: a `SignedIn.test.tsx` case. After sign-in, the connections answer says a refresh is running; the header shows "Refreshing…", and the open view asks again when it ends. The existing polling should already do this, so the test only proves it. Verify with `npx vitest run src/SignedIn.test.tsx`.
  - Note: the test went into `ui/src/App.test.tsx`, beside the header's Refresh test, which already has the stand-in engine this needs.
- [x] 2.4 Docs: `docs/connected-accounts.md` and `docs/read-only.md` (or wherever "sends nothing" is written, such as `docs/investments.md` and `docs/assets.md`) say that a refresh starts at sign-in and unlock. Add a row to `docs/local-api.md` if an answer changed. Verify that the feature-docs check passes.

## 3. Backup copies one a day for 30 days (9.7)

- [x] 3.1 Test first: write `tests/test_backup.py::test_one_backup_copy_a_day_is_kept` (replacing the placeholder) with the test clock. Cover a second copy on the same day replacing the first, a 31st day dropping the oldest day, and a folder with several copies on old days being pruned to one a day. Remove `test_thirty_backup_copies_are_kept`. Verify that the new test fails before the build.
- [x] 3.2 In `engine/household/backup.py`, prune backup copies by local day after each copy (Decision 6), and leave safety copies at the 10 newest. Verify with the whole `tests/test_backup.py`.
- [x] 3.3 Docs: `docs/backups.md` ("Kept" row and text) and `docs/privacy.md` (backup row). Verify that the feature-docs check passes.

## 4. Join and check

- [ ] 4.1 Verify that every check passes:
  - `uv run pytest`;
  - `uv run ruff check`;
  - `npx vitest run`;
  - `npm run build`;
  - `npm run test:fill`.

  Check that no placeholder is left in the named tests.
- [ ] 4.2 On the demo profile, take a screenshot of Settings › Connections, which shows nothing new because the demo has no connections. Then open the pull request, with "Closes #35." in its body.
- [ ] 4.3 Remind the owner of the in-person check on their own profile:
  - sign in, and see "Refreshing…" in the header, then fresh data;
  - lock and unlock, and see a refresh start again;
  - close the app and reopen it, and read Last refresh in Settings › Connections;
  - after a day, see that the backup folder holds one copy per day.
