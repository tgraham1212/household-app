-- Layout version 6: each loan's original amount and term (docs/assets.md).
--
-- Some lenders give no maturity date. The original amount and the term give the payment
-- the lender charges, and from it the month the loan is paid off (requirement 13.20).
-- Columns only: every row is kept as it was, and the two start empty.

BEGIN;

ALTER TABLE loan_details ADD COLUMN original_minor INTEGER
    CHECK (original_minor IS NULL OR (typeof(original_minor) = 'integer' AND original_minor > 0));
ALTER TABLE loan_details ADD COLUMN term_months INTEGER       -- "30 year" is kept as 360
    CHECK (term_months IS NULL OR (typeof(term_months) = 'integer' AND term_months > 0));

COMMIT;
