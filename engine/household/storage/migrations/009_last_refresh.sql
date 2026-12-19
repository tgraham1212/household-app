-- Layout version 9: the last refresh's result (docs/connected-accounts.md).
--
-- One row at most: what the latest finished refresh said, so Settings > Connections can show
-- it after the app is closed or locked (requirement 10.29). `result` is the result as JSON
-- text, in the shape GET /api/connections answers it. A newer refresh replaces the row.
-- Only a table is added, so every row is kept as it was.

BEGIN;

CREATE TABLE last_refresh (
    id      INTEGER PRIMARY KEY CHECK (id = 1),
    at      TEXT,                                -- when it ran, ISO date and time (UTC)
    result  TEXT NOT NULL CHECK (json_valid(result))
);

COMMIT;
