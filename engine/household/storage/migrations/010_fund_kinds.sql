-- Layout version 10: the owner's kind for each fund (docs/investments.md, requirement 12.60).
--
-- A fund with no rows follows the kind the bank gives it. A single kind is one row at 100.
-- A split is one row for each kind with a share above 0, the rows adding up to 100: the
-- engine checks that total when it writes, as a check here cannot span rows (12.62).
-- The refresh never writes this table, and a security keeps its id across refreshes, so the
-- owner's choice is kept. Only a table is added, so every row is kept as it was.

BEGIN;

CREATE TABLE fund_kinds (
    security_id  INTEGER NOT NULL REFERENCES securities (id),
    kind         TEXT    NOT NULL
                 CHECK (kind IN ('us_stocks', 'international_stocks', 'bonds', 'cash', 'other')),
    share        INTEGER NOT NULL CHECK (share BETWEEN 1 AND 100),
    PRIMARY KEY (security_id, kind)
);

COMMIT;
