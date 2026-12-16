-- Layout version 7: what the projections need (docs/projections.md, docs/cash-flow.md).
--
-- Each category is Essential or Discretionary, and Everyday or not (requirement 11.28);
-- the starting categories take the written list's values by name, so a profile made before
-- this layout starts as a new one does. A category the owner renamed or added keeps 0 and
-- 0 (Discretionary, not Everyday). The six assumptions start at their defaults (14.19).
-- Every row is kept as it was.

BEGIN;

ALTER TABLE categories ADD COLUMN essential INTEGER NOT NULL DEFAULT 0
    CHECK (essential IN (0, 1));
ALTER TABLE categories ADD COLUMN everyday INTEGER NOT NULL DEFAULT 0
    CHECK (everyday IN (0, 1));

-- The 38 Essential categories.
UPDATE categories SET essential = 1 WHERE name IN (
    'Mortgage/rent', 'Property taxes', 'HOA/common charges', 'Home insurance',
    'Maintenance & repairs',
    'Electricity', 'Gas/oil', 'Water & sewer', 'Trash', 'Phone', 'Internet',
    'Groceries',
    'Car payment/lease', 'Fuel', 'Auto insurance', 'Repairs', 'Parking & tolls',
    'Public transit', 'Registration & fees', 'Tickets',
    'Health insurance', 'Doctor & dentist', 'Pharmacy', 'Life insurance',
    'Personal supplies',
    'Childcare & babysitting', 'Tuition & school fees', 'School supplies',
    'Pet supplies', 'Vet',
    'Federal tax', 'State & local tax', 'Lawyer', 'Accountant & tax prep',
    'Student loan', 'Personal loan',
    'Bank fees', 'Postage'
);

-- The 10 Everyday categories.
UPDATE categories SET everyday = 1 WHERE name IN (
    'Groceries', 'Dining out', 'Fast food & coffee',
    'Fuel', 'Parking & tolls', 'Public transit', 'Taxi & rideshare',
    'Pharmacy', 'Personal supplies', 'Pet supplies'
);

INSERT INTO settings (key, value) VALUES
    ('projection.return_low', '4.5'),
    ('projection.return_expected', '7.5'),
    ('projection.return_high', '9.5'),
    ('projection.raise', '3.5'),
    ('projection.inflation', '2.5'),
    ('projection.left_over', 'cash');

COMMIT;
