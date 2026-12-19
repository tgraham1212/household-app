## MODIFIED Requirements

### Requirement: 12.49 Holdings shows what the money is in
Below the gain chart, the Holdings view SHALL show the value shown, cash included, split into Cash, US stocks, International stocks, Single stocks, Bonds, Funds and Other (each fund by the kind the owner set for it, 12.60, and every other security by the bank connection's kind) for All, Retirement and Brokerage, or for the one type chosen, as a bar of shares for each and a table of value and share.

**Rationale:** "Funds" said little about most retirement money; the owner chose this layout in mock-up round 11 (option C, revised) on 2026-12-18 (#77).
**Traces to:** 12, 12.30
**Verified by:** Test: `tests/test_holding_lines.py::test_what_it_is_in_by_account_type`, `ui/src/screens/HoldingsScreen.test.tsx::shows what the money is in`

#### Scenario: Funds of two kinds
- **WHEN** the holdings shown are a mutual fund the owner set to US stocks worth 31,229.00 USD, an exchange-traded fund not yet set worth 4,185.00 USD and 54,961.00 USD of cash
- **THEN** All reads Cash 54,961.00 USD at 61%, US stocks 31,229.00 USD at 35% and Funds 4,185.00 USD at 5%

#### Scenario: A kind with nothing in it
- **WHEN** no holding shown is a bond
- **THEN** Bonds is left out of the bars and the table

#### Scenario: Each account type
- **WHEN** All is chosen, the Retirement accounts hold 2,960.00 USD of cash and a fund set to Bonds worth 11,561.00 USD, and the Brokerage accounts hold 52,001.00 USD of cash
- **THEN** the All column reads Cash 54,961.00 USD at 83% and Bonds 11,561.00 USD at 17%; the Retirement column Bonds at 80% and Cash at 20%; the Brokerage column Cash at 100% with its Bonds cell empty

#### Scenario: One type chosen
- **WHEN** Retirement is chosen, or every investment account is a Retirement account
- **THEN** the panel shows one column only

## ADDED Requirements

### Requirement: 12.60 The owner sets each fund's kind
Settings › Account kinds SHALL list each fund held today and let the owner set its kind, split it by shares (12.61), or put it back to the bank's kind, a choice that later refreshes keep.

**Rationale:** The bank does not say what a fund holds (#77); the owner chose this in mock-up round 11, option B (2026-12-18).
**Traces to:** 12, 10.10
**Verified by:** Test: `tests/test_fund_kinds.py::test_the_owner_sets_a_funds_kind`, `ui/src/screens/AccountKindsScreen.test.tsx::sets each fund's kind`

#### Scenario: Setting a kind
- **WHEN** the owner sets a bond index fund to Bonds, one of US stocks, International stocks, Bonds, Cash and Other
- **THEN** Holdings counts its value under Bonds, and Settings shows Bonds for it

#### Scenario: A refresh reports the fund again
- **WHEN** a later refresh reports the same fund, still as a mutual fund
- **THEN** its kind is still Bonds

#### Scenario: Back to the bank's kind
- **WHEN** the owner chooses "As reported: Funds" for it
- **THEN** Holdings counts it under Funds again

#### Scenario: What is listed
- **WHEN** the accounts hold a mutual fund, an exchange-traded fund, a single stock, a cash-like fund and nothing of a fund sold last year
- **THEN** only the mutual fund and the exchange-traded fund are listed, each with its symbol, name, accounts, value and the bank's label

### Requirement: 12.61 A split fund counts by its shares
The app SHALL count a fund split by shares under each of its kinds by its share of the fund's value, in whole cents that add up to the value exactly.

**Rationale:** Target-date and balanced funds hold several kinds; the owner chose a split by share over a "Mixed" kind (2026-12-18).
**Traces to:** 12, 12.60, 12.49
**Verified by:** Test: `tests/test_fund_kinds.py::test_a_split_fund_counts_by_its_shares`

#### Scenario: A target-date fund
- **WHEN** a fund worth 14,240.00 USD is split 54% US stocks, 36% International stocks and 10% Bonds
- **THEN** it adds 7,689.60 USD to US stocks, 5,126.40 USD to International stocks and 1,424.00 USD to Bonds

#### Scenario: A cent left over
- **WHEN** a fund worth 10.01 USD is split 50% US stocks and 50% Bonds
- **THEN** US stocks gains 5.01 USD and Bonds 5.00 USD

### Requirement: 12.62 A split must add up to 100
The app SHALL refuse a split whose shares are not whole numbers from 0 to 100 adding up to 100, keep the fund's earlier kind, and say "Shares add up to 100%."

**Rationale:** A split that does not add up would count more or less than the fund's value.
**Traces to:** 12, 12.61
**Verified by:** Test: `tests/test_fund_kinds.py::test_a_split_must_add_up_to_100`, `ui/src/screens/AccountKindsScreen.test.tsx::sends a split only when it adds up to 100`

#### Scenario: Shares that add up to 99
- **WHEN** the owner enters 54% US stocks, 36% International stocks and 9% Bonds
- **THEN** nothing is changed and "Shares add up to 100%." is shown beside the boxes

#### Scenario: A share that is not whole
- **WHEN** a split is sent with 12.5% Bonds
- **THEN** it is refused and the fund's earlier kind stays

#### Scenario: One kind at 100
- **WHEN** a split is sent with 100% US stocks and 0% for the rest
- **THEN** the fund is set to US stocks
