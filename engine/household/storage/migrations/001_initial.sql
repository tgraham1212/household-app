-- Layout version 1: accounts and their transactions.
-- Amounts are whole minor units (cents) with a currency code (requirement 4.1).

CREATE TABLE accounts (
    id        INTEGER PRIMARY KEY,
    name      TEXT    NOT NULL,
    kind      TEXT    NOT NULL CHECK (kind IN ('checking', 'savings', 'credit_card')),
    currency  TEXT    NOT NULL CHECK (length(currency) = 3)
);

CREATE TABLE transactions (
    id            INTEGER PRIMARY KEY,
    account_id    INTEGER NOT NULL REFERENCES accounts (id),
    posted_on     TEXT    NOT NULL,              -- ISO date, YYYY-MM-DD
    description   TEXT    NOT NULL,
    amount_minor  INTEGER NOT NULL CHECK (typeof(amount_minor) = 'integer'),
    currency      TEXT    NOT NULL CHECK (length(currency) = 3)
);

CREATE INDEX transactions_by_account_date ON transactions (account_id, posted_on);
