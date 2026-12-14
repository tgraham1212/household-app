-- Layout version 3: the owner's groups and categories, and the owner's choices about
-- transactions (docs/cash-flow.md). Everything here is the owner's own bookkeeping; none
-- of it is sent anywhere (requirement 11.8).
--
-- A transaction's category is the first of these that applies (requirement 11.1): the
-- owner's change to that transaction (transactions.owner_category_id), the owner's rule
-- for its vendor (vendor_rules), the match for its bank label (label_matches), or else
-- "To sort". Nothing derived from these is stored: it is worked out on each request.

BEGIN;

CREATE TABLE category_groups (
    id         INTEGER PRIMARY KEY,
    name       TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    counts_as  TEXT    NOT NULL CHECK (counts_as IN ('spending', 'income', 'not_counted')),
    position   INTEGER NOT NULL                  -- the owner's order, from 1
);

CREATE TABLE categories (
    id        INTEGER PRIMARY KEY,
    group_id  INTEGER NOT NULL REFERENCES category_groups (id),
    name      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    position  INTEGER NOT NULL                   -- the order within its group, from 1
);

-- "Every time for <vendor>": the vendor's key is its name folded to lower case (Calc 4).
CREATE TABLE vendor_rules (
    id           INTEGER PRIMARY KEY,
    vendor_key   TEXT    NOT NULL UNIQUE,
    vendor       TEXT    NOT NULL,
    category_id  INTEGER NOT NULL REFERENCES categories (id),
    set_on       TEXT    NOT NULL                -- ISO date
);

-- A bank label matched to a category. A row with no category sends the label to
-- "To sort" even when the primary label above it is matched.
CREATE TABLE label_matches (
    label        TEXT    PRIMARY KEY,
    category_id  INTEGER REFERENCES categories (id)
);

-- The owner's Recurring or One-time mark for a vendor (requirement 11.12).
CREATE TABLE vendor_repeats (
    vendor_key  TEXT    PRIMARY KEY,
    vendor      TEXT    NOT NULL,
    decision    TEXT    NOT NULL CHECK (decision IN ('recurring', 'one_time')),
    set_on      TEXT    NOT NULL
);

-- The owner's change to one transaction. A refresh never writes this column, so it is kept
-- when the transaction is read again (requirement 11.7).
ALTER TABLE transactions ADD COLUMN owner_category_id INTEGER REFERENCES categories (id);

-- The 16 starting groups (requirement 11.3).
INSERT INTO category_groups (id, name, counts_as, position) VALUES
    (1, 'Housing', 'spending', 1),
    (2, 'Utilities', 'spending', 2),
    (3, 'Food', 'spending', 3),
    (4, 'Transportation', 'spending', 4),
    (5, 'Health', 'spending', 5),
    (6, 'Personal care', 'spending', 6),
    (7, 'Entertainment', 'spending', 7),
    (8, 'Subscriptions', 'spending', 8),
    (9, 'Kids & education', 'spending', 9),
    (10, 'Pets', 'spending', 10),
    (11, 'Giving', 'spending', 11),
    (12, 'Taxes & advisors', 'spending', 12),
    (13, 'Debt payments', 'spending', 13),
    (14, 'Fees & other', 'spending', 14),
    (15, 'Income', 'income', 15),
    (16, 'Transfers', 'not_counted', 16);

-- The 77 starting categories, in order within each group.
INSERT INTO categories (group_id, name, position) VALUES
    (1, 'Mortgage/rent', 1), (1, 'Property taxes', 2), (1, 'HOA/common charges', 3),
    (1, 'Home insurance', 4), (1, 'Maintenance & repairs', 5), (1, 'Cleaning services', 6),
    (1, 'Furniture & household', 7),
    (2, 'Electricity', 1), (2, 'Gas/oil', 2), (2, 'Water & sewer', 3), (2, 'Trash', 4),
    (2, 'Phone', 5), (2, 'Internet', 6), (2, 'Cable', 7),
    (3, 'Groceries', 1), (3, 'Dining out', 2), (3, 'Fast food & coffee', 3),
    (4, 'Car payment/lease', 1), (4, 'Fuel', 2), (4, 'Auto insurance', 3), (4, 'Repairs', 4),
    (4, 'Parking & tolls', 5), (4, 'Public transit', 6), (4, 'Taxi & rideshare', 7),
    (4, 'Registration & fees', 8), (4, 'Tickets', 9),
    (5, 'Health insurance', 1), (5, 'Doctor & dentist', 2), (5, 'Pharmacy', 3), (5, 'Gym', 4),
    (5, 'Life insurance', 5),
    (6, 'Clothing', 1), (6, 'Dry cleaning', 2), (6, 'Personal supplies', 3),
    (6, 'Salon & barber', 4), (6, 'Spa & nails', 5),
    (7, 'Games', 1), (7, 'Movies', 2), (7, 'Concerts & shows', 3), (7, 'Books', 4),
    (7, 'Hobbies', 5), (7, 'Sports', 6), (7, 'Outdoor recreation', 7),
    (7, 'Travel & vacation', 8),
    (8, 'News & magazines', 1), (8, 'Streaming TV', 2), (8, 'Music', 3),
    (8, 'Memberships & dues', 4), (8, 'Software & storage', 5),
    (9, 'Childcare & babysitting', 1), (9, 'Tuition & school fees', 2),
    (9, 'School supplies', 3),
    (10, 'Pet supplies', 1), (10, 'Vet', 2),
    (11, 'Gifts', 1), (11, 'Charity', 2), (11, 'Religious donations', 3), (11, 'Holidays', 4),
    (12, 'Federal tax', 1), (12, 'State & local tax', 2), (12, 'Lawyer', 3),
    (12, 'Accountant & tax prep', 4), (12, 'Financial advisor', 5),
    (13, 'Student loan', 1), (13, 'Personal loan', 2),
    (14, 'Bank fees', 1), (14, 'Postage', 2), (14, 'Other', 3),
    (15, 'Paycheck', 1), (15, 'Interest', 2), (15, 'Dividends', 3), (15, 'Refunds', 4),
    (15, 'Other income', 5),
    (16, 'To savings', 1), (16, 'To investments', 2), (16, 'Card payments', 3),
    (16, 'Between my accounts', 4);

-- The starting matches of bank labels (Plaid's personal finance categories) to
-- categories (requirement 11.4; design Decision 2). A detailed label is looked up first,
-- then its primary label.
CREATE TEMP TABLE starting_matches (label TEXT, category TEXT);
INSERT INTO starting_matches VALUES
    ('LOAN_PAYMENTS_MORTGAGE_PAYMENT', 'Mortgage/rent'),
    ('RENT_AND_UTILITIES_RENT', 'Mortgage/rent'),
    ('HOME_IMPROVEMENT_REPAIR_AND_MAINTENANCE', 'Maintenance & repairs'),
    ('HOME_IMPROVEMENT_HARDWARE', 'Maintenance & repairs'),
    ('HOME_IMPROVEMENT_FURNITURE', 'Furniture & household'),
    ('RENT_AND_UTILITIES_GAS_AND_ELECTRICITY', 'Electricity'),
    ('RENT_AND_UTILITIES_WATER', 'Water & sewer'),
    ('RENT_AND_UTILITIES_SEWAGE_AND_WASTE_MANAGEMENT', 'Water & sewer'),
    ('RENT_AND_UTILITIES_TELEPHONE', 'Phone'),
    ('RENT_AND_UTILITIES_INTERNET_AND_CABLE', 'Internet'),
    ('FOOD_AND_DRINK_GROCERIES', 'Groceries'),
    ('FOOD_AND_DRINK_RESTAURANT', 'Dining out'),
    ('FOOD_AND_DRINK_FAST_FOOD', 'Fast food & coffee'),
    ('FOOD_AND_DRINK_COFFEE', 'Fast food & coffee'),
    ('LOAN_PAYMENTS_CAR_PAYMENT', 'Car payment/lease'),
    ('TRANSPORTATION_GAS', 'Fuel'),
    ('GENERAL_SERVICES_AUTOMOTIVE', 'Repairs'),
    ('TRANSPORTATION_PARKING', 'Parking & tolls'),
    ('TRANSPORTATION_TOLLS', 'Parking & tolls'),
    ('TRANSPORTATION_PUBLIC_TRANSIT', 'Public transit'),
    ('TRANSPORTATION_TAXIS_AND_RIDE_SHARES', 'Taxi & rideshare'),
    ('MEDICAL_PRIMARY_CARE', 'Doctor & dentist'),
    ('MEDICAL_DENTAL_CARE', 'Doctor & dentist'),
    ('MEDICAL_EYE_CARE', 'Doctor & dentist'),
    ('MEDICAL_PHARMACIES_AND_SUPPLEMENTS', 'Pharmacy'),
    ('PERSONAL_CARE_GYMS_AND_FITNESS_CENTERS', 'Gym'),
    ('GENERAL_MERCHANDISE_CLOTHING_AND_ACCESSORIES', 'Clothing'),
    ('PERSONAL_CARE_LAUNDRY_AND_DRY_CLEANING', 'Dry cleaning'),
    ('PERSONAL_CARE_HAIR_AND_BEAUTY', 'Salon & barber'),
    ('ENTERTAINMENT_VIDEO_GAMES', 'Games'),
    ('ENTERTAINMENT_SPORTING_EVENTS_AMUSEMENT_PARKS_AND_MUSEUMS', 'Concerts & shows'),
    ('GENERAL_MERCHANDISE_BOOKSTORES_AND_NEWSSTANDS', 'Books'),
    ('GENERAL_MERCHANDISE_SPORTING_GOODS', 'Sports'),
    ('TRAVEL', 'Travel & vacation'),
    ('ENTERTAINMENT_TV_AND_MOVIES', 'Streaming TV'),
    ('ENTERTAINMENT_MUSIC_AND_AUDIO', 'Music'),
    ('GENERAL_SERVICES_CHILDCARE', 'Childcare & babysitting'),
    ('GENERAL_SERVICES_EDUCATION', 'Tuition & school fees'),
    ('GENERAL_MERCHANDISE_PET_SUPPLIES', 'Pet supplies'),
    ('MEDICAL_VETERINARY_SERVICES', 'Vet'),
    ('GENERAL_MERCHANDISE_GIFTS_AND_NOVELTIES', 'Gifts'),
    ('GOVERNMENT_AND_NON_PROFIT_DONATIONS', 'Charity'),
    ('GOVERNMENT_AND_NON_PROFIT_TAX_PAYMENT', 'Federal tax'),
    ('GENERAL_SERVICES_CONSULTING_AND_LEGAL', 'Lawyer'),
    ('GENERAL_SERVICES_ACCOUNTING_AND_FINANCIAL_PLANNING', 'Accountant & tax prep'),
    ('LOAN_PAYMENTS_STUDENT_LOAN_PAYMENT', 'Student loan'),
    ('LOAN_PAYMENTS_PERSONAL_LOAN_PAYMENT', 'Personal loan'),
    ('BANK_FEES', 'Bank fees'),
    ('GENERAL_SERVICES_POSTAGE_AND_SHIPPING', 'Postage'),
    ('INCOME_WAGES', 'Paycheck'),
    ('INCOME_INTEREST_EARNED', 'Interest'),
    ('INCOME_DIVIDENDS', 'Dividends'),
    ('INCOME_TAX_REFUND', 'Refunds'),
    ('INCOME', 'Other income'),
    ('TRANSFER_IN_SAVINGS', 'To savings'),
    ('TRANSFER_OUT_SAVINGS', 'To savings'),
    ('TRANSFER_IN_INVESTMENT_AND_RETIREMENT_FUNDS', 'To investments'),
    ('TRANSFER_OUT_INVESTMENT_AND_RETIREMENT_FUNDS', 'To investments'),
    ('LOAN_PAYMENTS_CREDIT_CARD_PAYMENT', 'Card payments'),
    ('TRANSFER_IN', 'Between my accounts'),
    ('TRANSFER_OUT', 'Between my accounts');

INSERT INTO label_matches (label, category_id)
SELECT starting_matches.label, categories.id
FROM starting_matches JOIN categories ON categories.name = starting_matches.category;

-- Labels that start as "To sort" on purpose, so their primary label's match does not
-- catch them: a deposit may be income, cash taken out may be spent on anything, and
-- insurance may be for the home, a car, health or life.
INSERT INTO label_matches (label, category_id) VALUES
    ('TRANSFER_IN_DEPOSIT', NULL),
    ('TRANSFER_OUT_WITHDRAWAL', NULL),
    ('GENERAL_SERVICES_INSURANCE', NULL);

DROP TABLE starting_matches;

COMMIT;
