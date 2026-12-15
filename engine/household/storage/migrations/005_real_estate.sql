-- Layout version 5: the owner's properties, RentCast's estimates of their values, and
-- Zillow's home value index for their areas (docs/assets.md).
--
-- All of it sits inside the encrypted profile: an address says where the owner lives.
-- Every figure worked out from it (past home values, loan schedules, past balances, growth
-- stretches, net worth over time) is worked out on each request and never stored.

BEGIN;

-- The properties, as the owner recorded them in Settings › Real estate (requirement 13.1).
-- Written only by the owner's requests; a refresh never changes one.
CREATE TABLE properties (
    id               INTEGER PRIMARY KEY,
    name             TEXT NOT NULL,
    use              TEXT NOT NULL CHECK (use IN ('primary', 'second')),
    street           TEXT NOT NULL,
    city             TEXT NOT NULL,
    state            TEXT NOT NULL CHECK (length(state) = 2),
    zip              TEXT NOT NULL CHECK (length(zip) = 5 AND zip NOT GLOB '*[^0-9]*'),
    beds             INTEGER,
    baths            TEXT,                               -- exact text, such as '2.5'
    square_feet      INTEGER,
    bought_in        TEXT,                               -- YYYY-MM
    value_source     TEXT NOT NULL CHECK (value_source IN ('rentcast', 'own')),
    own_value_minor  INTEGER,
    loan_account_id  INTEGER REFERENCES accounts (id) ON DELETE SET NULL,
    currency         TEXT NOT NULL DEFAULT 'USD',
    CHECK (value_source <> 'own' OR own_value_minor IS NOT NULL)
);

-- Each RentCast estimate, with the address it was for, so a changed address is seen
-- (requirements 13.4 and 13.17). Removed with its property, by the engine.
CREATE TABLE home_estimates (
    property_id  INTEGER NOT NULL REFERENCES properties (id),
    on_date      TEXT NOT NULL,                          -- ISO date, YYYY-MM-DD
    address      TEXT NOT NULL,                          -- the address as it was sent
    value_minor  INTEGER NOT NULL,
    low_minor    INTEGER,
    high_minor   INTEGER,
    currency     TEXT NOT NULL,
    PRIMARY KEY (property_id, on_date)
);

-- Zillow's typical home value of a ZIP code or a metro area, one record per area per
-- month, as the exact decimal text Zillow gives (requirement 13.13). A metro area is
-- recorded by the full name Zillow's ZIP code file gives it.
CREATE TABLE home_index (
    area       TEXT NOT NULL CHECK (area IN ('zip', 'metro')),
    region     TEXT NOT NULL,
    month_end  TEXT NOT NULL,                            -- ISO date of the month's last day
    value      TEXT NOT NULL,
    PRIMARY KEY (area, region, month_end)
);

-- The metro area chosen for each property's ZIP code, so the join is the same on every
-- request (requirement 13.12).
CREATE TABLE zip_metros (
    zip    TEXT PRIMARY KEY,
    metro  TEXT NOT NULL
);

COMMIT;
