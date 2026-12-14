-- Layout version 4: market prices, each investment account's type, and the owner's
-- settings, starting with the tax rates (docs/investments.md).
--
-- Prices are kept inside the profile, not shared between profiles: the list of symbols
-- says what the owner holds. Every figure worked out from them (past holdings, returns,
-- lots, trades, the tax estimate) is worked out on each request and never stored.

BEGIN;

-- One record per symbol per trading day (requirement 12.7). The numbers are exact decimal
-- text, as Tiingo gives them (Calc 10).
CREATE TABLE prices (
    symbol        TEXT NOT NULL,
    on_date       TEXT NOT NULL,                 -- ISO date, YYYY-MM-DD
    close         TEXT NOT NULL,                 -- the day's close, not adjusted
    adj_close     TEXT NOT NULL,                 -- adjusted for splits and dividends
    split_factor  TEXT NOT NULL DEFAULT '1',     -- other than 1 on the day a split took effect
    PRIMARY KEY (symbol, on_date)
);

-- When each symbol was last asked for, and how that went (requirements 12.4 and 12.6).
CREATE TABLE price_reads (
    symbol   TEXT PRIMARY KEY,
    read_on  TEXT NOT NULL,                      -- the PC's local date of the request
    outcome  TEXT NOT NULL CHECK (outcome IN ('read', 'not_found', 'refused'))
);

-- The owner's settings, by name. Values are text; the tax rates are percent as exact text.
CREATE TABLE settings (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);

-- The starting tax rates (requirement 12.41).
INSERT INTO settings (key, value) VALUES
    ('tax.income', '22'),
    ('tax.long_term', '15'),
    ('tax.state', '5');

-- Retirement or Brokerage, as the owner set it; NULL follows the reported subtype
-- (requirement 12.8). A refresh never writes this column.
ALTER TABLE accounts ADD COLUMN investment_type TEXT
    CHECK (investment_type IS NULL OR investment_type IN ('retirement', 'brokerage'));

COMMIT;
