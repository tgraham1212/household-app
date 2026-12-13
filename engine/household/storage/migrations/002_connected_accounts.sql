-- Layout version 2: connected institutions and what is read from them.
-- Amounts are whole minor units with a currency code (requirement 4.1). An
-- amount, a currency or any other value the institution did not give is NULL,
-- never 0 (requirement 10.9). Quantities and unit prices are exact decimal text.
--
-- SQLite cannot widen a table's list of allowed kinds in place, so `accounts`
-- and `transactions` are rebuilt: new table, rows copied, old table dropped,
-- new table renamed. Foreign keys are switched off while that happens.

PRAGMA foreign_keys = OFF;
BEGIN;

CREATE TABLE connections (
    id                     INTEGER PRIMARY KEY,
    login_id               TEXT    NOT NULL UNIQUE,   -- the outside service's id of the login
    institution            TEXT    NOT NULL,
    permission_ends_on     TEXT,                      -- ISO date; NULL when no end is stated
    transactions_bookmark  TEXT,                      -- where the next read of transactions starts
    refreshed_at           TEXT,                      -- last refresh that read it, ISO date and time (UTC)
    tried_at               TEXT,                      -- last refresh that tried, ISO date and time (UTC)
    outcome                TEXT,                      -- how the last try ended
    outcome_code           TEXT                       -- the outside service's code for a refusal
);

CREATE TABLE accounts_new (
    id                 INTEGER PRIMARY KEY,
    name               TEXT    NOT NULL,
    kind               TEXT    NOT NULL CHECK (
        kind IN ('checking', 'savings', 'credit_card', 'investment', 'loan', 'other')
    ),
    currency           TEXT    CHECK (currency IS NULL OR length(currency) = 3),
    connection_id      INTEGER REFERENCES connections (id),
    institution        TEXT,                          -- for an account that has no connection
    source_id          TEXT,                          -- the institution's own id of the account
    official_name      TEXT,
    mask               TEXT,                          -- the last digits of the account number
    reported_type      TEXT,
    reported_subtype   TEXT,
    kind_set_by_owner  INTEGER NOT NULL DEFAULT 0 CHECK (kind_set_by_owner IN (0, 1)),
    UNIQUE (connection_id, source_id)
);

INSERT INTO accounts_new (id, name, kind, currency)
SELECT id, name, kind, currency FROM accounts;

CREATE TABLE transactions_new (
    id            INTEGER PRIMARY KEY,
    account_id    INTEGER NOT NULL REFERENCES accounts (id),
    posted_on     TEXT    NOT NULL,              -- ISO date, YYYY-MM-DD
    description   TEXT    NOT NULL,
    amount_minor  INTEGER CHECK (amount_minor IS NULL OR typeof(amount_minor) = 'integer'),
    currency      TEXT    CHECK (currency IS NULL OR length(currency) = 3),
    source_id     TEXT,                          -- the institution's own id of the transaction
    pending       INTEGER NOT NULL DEFAULT 0 CHECK (pending IN (0, 1)),
    purchased_on  TEXT,
    merchant      TEXT,
    category      TEXT,
    subcategory   TEXT,
    channel       TEXT,                          -- how it was paid, as reported
    UNIQUE (account_id, source_id)
);

INSERT INTO transactions_new (id, account_id, posted_on, description, amount_minor, currency)
SELECT id, account_id, posted_on, description, amount_minor, currency FROM transactions;

DROP TABLE transactions;
DROP TABLE accounts;
ALTER TABLE accounts_new RENAME TO accounts;
ALTER TABLE transactions_new RENAME TO transactions;

CREATE INDEX transactions_by_account_date ON transactions (account_id, posted_on);

CREATE TABLE balances (
    account_id       INTEGER NOT NULL REFERENCES accounts (id),
    on_date          TEXT    NOT NULL,           -- the PC's local date of the refresh
    current_minor    INTEGER CHECK (current_minor IS NULL OR typeof(current_minor) = 'integer'),
    available_minor  INTEGER CHECK (available_minor IS NULL OR typeof(available_minor) = 'integer'),
    limit_minor      INTEGER CHECK (limit_minor IS NULL OR typeof(limit_minor) = 'integer'),
    currency         TEXT    CHECK (currency IS NULL OR length(currency) = 3),
    PRIMARY KEY (account_id, on_date)
);

CREATE TABLE securities (
    id         INTEGER PRIMARY KEY,
    source_id  TEXT    NOT NULL UNIQUE,          -- the outside service's id of the security
    ticker     TEXT,
    name       TEXT,
    kind       TEXT,
    currency   TEXT    CHECK (currency IS NULL OR length(currency) = 3),
    cash_like  INTEGER CHECK (cash_like IS NULL OR cash_like IN (0, 1))
);

CREATE TABLE positions (
    account_id        INTEGER NOT NULL REFERENCES accounts (id),
    security_id       INTEGER NOT NULL REFERENCES securities (id),
    on_date           TEXT    NOT NULL,          -- the PC's local date of the refresh
    quantity          TEXT    NOT NULL,          -- exact decimal text
    price             TEXT,                      -- exact decimal text
    price_on          TEXT,
    value_minor       INTEGER CHECK (value_minor IS NULL OR typeof(value_minor) = 'integer'),
    cost_basis_minor  INTEGER CHECK (cost_basis_minor IS NULL OR typeof(cost_basis_minor) = 'integer'),
    currency          TEXT    CHECK (currency IS NULL OR length(currency) = 3),
    PRIMARY KEY (account_id, security_id, on_date)
);

CREATE TABLE investment_activity (
    id            INTEGER PRIMARY KEY,
    account_id    INTEGER NOT NULL REFERENCES accounts (id),
    security_id   INTEGER REFERENCES securities (id),
    source_id     TEXT    NOT NULL,              -- the institution's own id of the item
    on_date       TEXT    NOT NULL,
    kind          TEXT,
    subkind       TEXT,
    quantity      TEXT,                          -- exact decimal text
    price         TEXT,                          -- exact decimal text
    amount_minor  INTEGER CHECK (amount_minor IS NULL OR typeof(amount_minor) = 'integer'),
    fees_minor    INTEGER CHECK (fees_minor IS NULL OR typeof(fees_minor) = 'integer'),
    currency      TEXT    CHECK (currency IS NULL OR length(currency) = 3),
    description   TEXT    NOT NULL DEFAULT '',
    UNIQUE (account_id, source_id)
);

CREATE INDEX investment_activity_by_account_date ON investment_activity (account_id, on_date);

CREATE TABLE card_details (
    account_id               INTEGER PRIMARY KEY REFERENCES accounts (id),
    statement_balance_minor  INTEGER CHECK (statement_balance_minor IS NULL OR typeof(statement_balance_minor) = 'integer'),
    statement_on             TEXT,
    minimum_payment_minor    INTEGER CHECK (minimum_payment_minor IS NULL OR typeof(minimum_payment_minor) = 'integer'),
    next_due_on              TEXT,
    last_payment_minor       INTEGER CHECK (last_payment_minor IS NULL OR typeof(last_payment_minor) = 'integer'),
    last_payment_on          TEXT,
    purchase_rate            TEXT,               -- percent a year, exact decimal text
    currency                 TEXT    CHECK (currency IS NULL OR length(currency) = 3)
);

CREATE TABLE loan_details (
    account_id          INTEGER PRIMARY KEY REFERENCES accounts (id),
    interest_rate       TEXT,                    -- percent a year, exact decimal text
    next_payment_on     TEXT,
    next_payment_minor  INTEGER CHECK (next_payment_minor IS NULL OR typeof(next_payment_minor) = 'integer'),
    maturity_on         TEXT,
    last_payment_minor  INTEGER CHECK (last_payment_minor IS NULL OR typeof(last_payment_minor) = 'integer'),
    last_payment_on     TEXT,
    currency            TEXT    CHECK (currency IS NULL OR length(currency) = 3)
);

COMMIT;
PRAGMA foreign_keys = ON;
