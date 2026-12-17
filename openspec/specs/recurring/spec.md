# recurring Specification

## Purpose

Finds the money that comes in and goes out regularly from the app's own transaction history,
lets the owner settle the vendors it is unsure of, and says when each recurring item is next
due.

## Requirements

### Requirement: 11.10 A regular vendor with a steady amount is recurring
The app SHALL mark as recurring a vendor's money in, or its money out, when it is seen on at least 3 days (2 days for yearly), at least 80% of the gaps between those days fit one of the recognised rhythms, and at least 80% of its amounts are within 10% of the median amount.

**Rationale:** Same vendor, same rhythm, similar amount is what a bill or a paycheck looks like. A bonus paid on payday, a holiday or a partial week must not hide it (owner, 2026-12-17).
**Traces to:** 11
**Verified by:** Test: `tests/test_recurring.py::test_steady_vendor_is_recurring`, `tests/test_recurring.py::test_paycheck_events_keep_it_recurring`

#### Scenario: A monthly subscription
- **WHEN** Streamline TV takes 17.99 USD on the 3rd of each of the last 6 months
- **THEN** Streamline TV is recurring every month at 17.99 USD

#### Scenario: Seen twice
- **WHEN** a vendor takes 17.99 USD on 2 dates 1 month apart
- **THEN** it is not recurring

#### Scenario: A yearly bill
- **WHEN** Ridgeway Home Insurance takes 1,184.00 USD on 14 March 2025 and 14 March 2026
- **THEN** it is recurring every year at 1,184.00 USD

#### Scenario: The recognised rhythms
- **WHEN** the gaps between visits are measured
- **THEN** 6 to 8 days is every week, 13 to 15 days is every two weeks, two days of each month each within 3 days of their usual day is twice a month, 27 to 33 days is every month, 85 to 97 days is every three months, and 355 to 375 days is every year

#### Scenario: A bonus paid on payday
- **WHEN** Brightwater Design pays 2,400.00 USD every 14 days on 8 paydays, and on one of them also pays 1,400.00 USD the same day
- **THEN** Brightwater Design is recurring every two weeks at 2,400.00 USD

#### Scenario: A partial first week
- **WHEN** Harbor Logistics pays 830.00 USD in its first week and 1,000.00 USD in each of the 9 weeks after
- **THEN** Harbor Logistics is recurring every week at 1,000.00 USD

#### Scenario: A payday moved by a holiday
- **WHEN** Brightwater Design pays 2,400.00 USD on its first 4 paydays, whose gaps are 14, 12 and 15 days
- **THEN** Brightwater Design is recurring every two weeks, because for every week and every two weeks a gap outside the window fits when it and the gap next to it come to 2 rhythm lengths within 1 day

#### Scenario: Weekly shopping
- **WHEN** Greenfield Grocery is visited every week for amounts between 60.00 and 140.00 USD, fewer than 80% of them within 10% of the median
- **THEN** Greenfield Grocery is not recurring by this requirement

### Requirement: 11.11 A monthly bill whose amount varies is recurring
The app SHALL mark as recurring, with its amount shown as approximate, a vendor seen every month or less often whose gaps fit as in requirement 11.10 and at least 80% of whose amounts are within 35% of the median amount.

**Rationale:** Power and water bills come on time but change with the season; one unusual bill, such as a leak, must not hide the rest (owner, 2026-12-17).
**Traces to:** 11, 11.10
**Verified by:** Test: `tests/test_recurring.py::test_varying_bill_is_recurring`

#### Scenario: The power bill
- **WHEN** City Power & Light takes between 110.00 and 190.00 USD on the 12th of each of the last 12 months, with a median of 160.00 USD
- **THEN** City Power & Light is recurring every month at about 160.00 USD

#### Scenario: One unusual bill
- **WHEN** Riverbend Water & Sewer takes between 50.00 and 75.00 USD on the 10th of 11 of the last 12 months and 240.00 USD once, with a median of 62.00 USD
- **THEN** Riverbend Water & Sewer is recurring every month at about 62.00 USD

### Requirement: 11.12 Vendors the app is unsure of wait for the owner
The app SHALL list as "to sort" each vendor whose visits fit a rhythm as in requirement 11.10 but whose amounts fit neither 11.10 nor 11.11, until the owner marks it Recurring or One-time, after which the owner's mark decides for that vendor.

**Rationale:** A grocer visited every week may or may not be a fixed cost; only the owner knows.
**Traces to:** 11, 11.10
**Verified by:** Test: `tests/test_recurring.py::test_unsure_vendors_wait_for_the_owner`

#### Scenario: A regular grocer
- **WHEN** Greenfield Grocery is visited every week for amounts between 60.00 and 140.00 USD
- **THEN** Greenfield Grocery is listed to sort, and is neither recurring nor one-time

#### Scenario: The owner marks it Recurring
- **WHEN** the owner marks Greenfield Grocery Recurring
- **THEN** it leaves the to-sort list and is recurring with its amount shown as approximate

#### Scenario: The owner marks a steady vendor One-time
- **WHEN** the owner marks Tempo Music One-time although it meets requirement 11.10
- **THEN** Tempo Music is not recurring

### Requirement: 11.13 Each recurring item says when it is next due
The app SHALL give each recurring item a next date, its last date plus its rhythm, and drop an item from the recurring list once no visit has come for twice its rhythm.

**Rationale:** "Still to come this month" needs the dates, and a cancelled subscription should stop showing.
**Traces to:** 11, 11.10
**Verified by:** Test: `tests/test_recurring.py::test_next_date_and_ended_items`

#### Scenario: A monthly item
- **WHEN** Daily Ledger News was last taken on 21 November 2026 and recurs every month
- **THEN** its next date is 21 December 2026

#### Scenario: A cancelled subscription
- **WHEN** Tempo Music recurred every month and its last visit was 64 days before today
- **THEN** it is not on the recurring list
