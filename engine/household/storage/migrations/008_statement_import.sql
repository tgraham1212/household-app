-- Layout version 8: older history from a bank's file (docs/statement-import.md).
--
-- Each import adds one account's transactions from one OFX file the owner chose. It keeps
-- the days it added, how many, the day it was made and its balance check (requirements
-- 10.23 and 10.24). Each transaction names the import it came from; a transaction a
-- refresh wrote names none, so "from Plaid" is `import_id IS NULL`. Nothing else from the
-- file is kept: not the file, and not the full account number (requirement 2.19).
-- Every row is kept as it was.

BEGIN;

CREATE TABLE imports (
    id           INTEGER PRIMARY KEY,
    account_id   INTEGER NOT NULL REFERENCES accounts(id),
    first_day    TEXT NOT NULL,        -- the earliest posted_on it added (YYYY-MM-DD)
    last_day     TEXT NOT NULL,        -- the latest posted_on it added
    transactions INTEGER NOT NULL CHECK (transactions > 0),  -- how many it added
    imported_on  TEXT NOT NULL,        -- the PC's date when it was made
    balance_on   TEXT,                 -- the day of the file's closing balance, if it gave one
    file_minor   INTEGER,              -- the file's balance that day, in this app's sign
    worked_minor INTEGER               -- the balance this app worked out for that day, if any
);

ALTER TABLE transactions ADD COLUMN import_id INTEGER REFERENCES imports(id);

CREATE INDEX transactions_by_import ON transactions (import_id);

COMMIT;
