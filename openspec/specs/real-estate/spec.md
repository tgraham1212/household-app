# real-estate Specification

## Purpose

The properties the owner records in Settings › Real estate, and their values: today's value
from a RentCast estimate or the owner's own figure, and past values and growth from Zillow's
monthly home value index for the property's ZIP code.

## Requirements

### Requirement: 13.1 The owner records each property
Settings › Real estate SHALL let the owner add, change and remove properties, each with a name, a use (primary residence or second home), a street address, city, state and 5-digit ZIP code, optional beds, baths, square feet and month bought, a value source (RentCast estimate or own value), and a linked loan account or none.

**Traces to:** 13, 10
**Verified by:** Test: `ui/src/screens/RealEstateScreen.test.tsx::adds, changes and removes a property`

#### Scenario: Adding a second home
- **WHEN** the owner adds "Cabin", a second home with an own value of 245,000.00 USD and no loan, and saves
- **THEN** Cabin is listed with its address and value, and is still listed after signing out and in again

#### Scenario: Removing a property
- **WHEN** the owner removes a property linked to a loan account
- **THEN** the property and its estimates are gone and the loan account is unchanged

#### Scenario: A ZIP code of 4 digits
- **WHEN** the owner saves a property whose ZIP code is `1234`
- **THEN** nothing is saved and the screen says a ZIP code has 5 digits

### Requirement: 13.2 Real estate shows each property's figures
Settings › Real estate SHALL show for each property its value, its latest RentCast estimate with its date, what is owed on its linked loan, its equity (value less owed) and its ZIP code's typical yearly growth.

**Traces to:** 13, 13.3
**Verified by:** Test: `ui/src/screens/RealEstateScreen.test.tsx::shows each property's figures`

#### Scenario: A home with a mortgage
- **WHEN** a home's estimate is 431,500.00 USD, it takes its value from RentCast, and its linked loan owes 186,411.00 USD
- **THEN** its value and estimate read 431,500.00 USD, owed 186,411.00 USD and equity 245,089.00 USD

#### Scenario: A second home with the owner's value
- **WHEN** a cabin has an own value of 245,000.00 USD, an estimate of 238,000.00 USD and no loan
- **THEN** its value reads 245,000.00 USD, its estimate 238,000.00 USD, owed none and equity 245,000.00 USD

### Requirement: 13.3 A property's value is the chosen figure
The app SHALL take a property's value today as its latest RentCast estimate when its value source is RentCast, and as the owner's own figure otherwise.

**Traces to:** 13, 4
**Verified by:** Test: `tests/test_real_estate.py::test_property_value`

#### Scenario: Value from RentCast
- **WHEN** a property's value source is RentCast and its estimates are 425,000.00 USD in November and 431,500.00 USD in December
- **THEN** its value is 431,500.00 USD

#### Scenario: No estimate yet
- **WHEN** a property's value source is RentCast and it holds no estimate
- **THEN** its value is not known, and net worth leaves it out and names it

### Requirement: 13.4 RentCast is asked at most once in 30 days for a property
A refresh SHALL ask RentCast for a property's value only when its value source is RentCast and it holds no estimate for its current address from the last 30 days.

**Rationale:** Home values move slowly; one estimate a month is enough.
**Traces to:** 13, 13.6
**Verified by:** Test: `tests/test_real_estate.py::test_rentcast_is_asked_monthly`

#### Scenario: An estimate 31 days old
- **WHEN** a property's latest estimate is from 2026-11-13 and the profile is refreshed on 2026-12-14
- **THEN** RentCast is asked for that property once

#### Scenario: An estimate 12 days old
- **WHEN** a property's latest estimate is from 2026-12-02 and the profile is refreshed on 2026-12-14
- **THEN** RentCast is not asked for that property

#### Scenario: A changed address
- **WHEN** the owner corrected a property's street on 2026-12-13 and its latest estimate, from 2026-12-02, is for the old street
- **THEN** a refresh on 2026-12-14 asks RentCast for that property

#### Scenario: The owner's own value
- **WHEN** a property's value source is the owner's own value
- **THEN** no refresh asks RentCast for it

### Requirement: 13.5 Only the address and details are sent to RentCast
Each request to RentCast SHALL carry only the property's address, its beds, baths and square feet when given, `suppressLogging=true` and the app's key.

**Rationale:** RentCast learns which address is valued, and nothing about accounts, loans or the owner.
**Traces to:** 13, 2
**Verified by:** Test: `tests/test_real_estate.py::test_only_the_address_is_sent`

#### Scenario: The requests of a refresh are inspected
- **WHEN** every request sent to RentCast during a refresh is recorded
- **THEN** each is a GET to `https://api.rentcast.io/v1/avm/value` with the address as "street, city, state ZIP", the key in the `X-Api-Key` header, and no property name, value, loan or account in any of them

### Requirement: 13.6 At most 10 RentCast requests a month on this PC
The app SHALL send at most 10 requests to RentCast in a calendar month on this PC, counted across profiles and restarts, and name each property left to a later month.

**Rationale:** RentCast bills each request past its 50 free a month instead of refusing it.
**Traces to:** 13, 2
**Verified by:** Test: `tests/test_real_estate.py::test_rentcast_requests_are_capped`

#### Scenario: The tenth request of the month
- **WHEN** 10 requests were sent in December 2026 and a refresh on 2026-12-20 finds a property due for an estimate
- **THEN** RentCast is not asked, and the result names the property and says it is read in January

#### Scenario: Two profiles on one PC
- **WHEN** the `home` profile sent 6 requests this month and another profile on this PC sent 4, and the app was restarted in between
- **THEN** no profile sends another request to RentCast this month

### Requirement: 13.7 Settings › Status shows the RentCast count
Settings › Status SHALL show the number of requests sent to RentCast from this PC this month, beside RentCast's 50 free and the app's limit of 10.

**Rationale:** The owner can check at a glance that the bill stays at 0.
**Traces to:** 13, 13.6
**Verified by:** Test: `ui/src/screens/StatusScreen.test.tsx::shows the RentCast count`

#### Scenario: Three requests this month
- **WHEN** 3 requests were sent to RentCast this month
- **THEN** Status reads "RentCast this month: 3 of 50, the app stops at 10"

### Requirement: 13.8 RentCast and Zillow are contacted only when the owner asks
The app SHALL send requests to RentCast and Zillow only while carrying out a refresh of a profile with 1 or more connections that the owner asked for, or that the owner's signing in or unlocking started (10.30).

**Rationale:** The owner decides when data moves: by asking, or by opening the profile. Opening a view sends nothing.
**Traces to:** 13, 2
**Verified by:** Test: `tests/test_real_estate.py::test_rentcast_and_zillow_are_contacted_only_on_request`

#### Scenario: Starting, signing in and opening the views
- **WHEN** the app is started, a profile with no connections is signed in to, Net worth, Debts and Real estate are opened, and a property is saved
- **THEN** 0 requests have been sent to RentCast or Zillow

#### Scenario: The demo profile
- **WHEN** a refresh is asked for on the demo profile, which holds 0 connections
- **THEN** 0 requests are sent to RentCast or Zillow and the demo's invented estimates and index are unchanged

### Requirement: 13.9 A failure at RentCast or Zillow leaves the rest of the refresh whole
When RentCast or Zillow refuses a request or cannot be reached, or no RentCast key is held, the refresh SHALL keep the estimates and index values already held, store everything else it read, and name what was not read.

**Traces to:** 13, 10.6
**Verified by:** Test: `tests/test_real_estate.py::test_a_failure_leaves_the_rest_whole`

#### Scenario: No key on this PC
- **WHEN** a profile with 2 connections and a property valued by RentCast is refreshed and Credential Manager holds no `rentcast-key`
- **THEN** both connections are read as usual and the result says home values were not read because no RentCast key is held

#### Scenario: An address RentCast does not know
- **WHEN** RentCast answers a property's request with "not found"
- **THEN** the property's earlier estimates are kept and the result names the property

#### Scenario: Zillow cannot be reached
- **WHEN** Zillow does not answer
- **THEN** the index values held are unchanged and the result says Zillow could not be reached

### Requirement: 13.10 Zillow is asked for its whole national file
The app SHALL read Zillow's home values by downloading its whole national file of ZIP codes, or of metro areas, with a GET that carries nothing about the owner or the properties.

**Rationale:** Zillow learns nothing of where the owner lives.
**Traces to:** 13, 2
**Verified by:** Test: `tests/test_home_values.py::test_zillow_learns_nothing`

#### Scenario: The requests of a refresh are inspected
- **WHEN** every request sent to Zillow during a refresh is recorded
- **THEN** each is a GET of `https://files.zillowstatic.com/research/public_csvs/zhvi/Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv` or of the metro file beside it, with no query, key or header naming the owner

### Requirement: 13.11 Zillow's file is read once a month
A refresh SHALL read Zillow's ZIP code file when a property's ZIP code has no index held, or when it is on or after the 17th of a month and the newest month held ends before the previous month, at most once a day.

**Rationale:** Zillow adds the previous month around the 16th, and the file is 125 MB.
**Traces to:** 13, 13.8
**Verified by:** Test: `tests/test_home_values.py::test_zillow_is_read_monthly`

#### Scenario: Before Zillow's update
- **WHEN** the newest month held is October 2026 and the profile is refreshed on 2026-12-14
- **THEN** Zillow is not asked

#### Scenario: After Zillow's update
- **WHEN** the newest month held is October 2026 and the profile is refreshed on 2026-12-17
- **THEN** Zillow's file is read once

#### Scenario: Zillow has not updated yet
- **WHEN** a refresh on 2026-12-17 read the file and it still ended in October 2026
- **THEN** a second refresh on 2026-12-17 does not ask Zillow, and a refresh on 2026-12-18 asks again

#### Scenario: A property in a new ZIP code
- **WHEN** the owner adds a property in a ZIP code with no index held and refreshes on 2026-12-05
- **THEN** Zillow's file is read once

### Requirement: 13.12 Only the properties' ZIP codes are kept
From Zillow's files the app SHALL keep only the monthly values of the properties' ZIP codes, and of the metro area of each property whose ZIP code lacks months.

**Rationale:** The rest of the file says nothing about the owner's homes.
**Traces to:** 13, 2
**Verified by:** Test: `tests/test_home_values.py::test_only_the_properties_zip_codes_are_kept`

#### Scenario: A ZIP code with every month
- **WHEN** the file holds 3 ZIP codes and the profile's 1 property is in one with a value for every month since March 2000
- **THEN** the profile holds that ZIP code's values and no other

#### Scenario: A ZIP code whose values start in 2010
- **WHEN** a property's ZIP code has values from January 2010 only
- **THEN** its metro area's values are kept too, and the months before 2010 follow the metro area's values, scaled to meet the ZIP code's at January 2010

#### Scenario: A ZIP code not in the file
- **WHEN** a property's ZIP code is not in the file
- **THEN** the metro area named by the file's other ZIP codes of the same city and state is kept in its place

### Requirement: 13.13 Index values are kept exactly, one record per area per month
The app SHALL keep 1 record per ZIP code or metro area per month, holding the value as the exact decimal Zillow gives.

**Traces to:** 13, 4
**Verified by:** Test: `tests/test_home_values.py::test_index_values_are_kept_exactly`

#### Scenario: A value with decimals
- **WHEN** Zillow gives 412345.6789 for a ZIP code for November 2026
- **THEN** the record for that ZIP code and month holds `412345.6789`

#### Scenario: A month read twice
- **WHEN** a ZIP code's November 2026 value is read twice with different figures
- **THEN** 1 record is held for that month, with the later figure

### Requirement: 13.14 A property's past values follow the index
The app SHALL take a property's value at a past month end as its value today times the index for that month over the index for the newest month held, from the month it was bought.

**Rationale:** An estimate exists only for today; the area's index says how values moved before it.
**Traces to:** 13, 13.12
**Verified by:** Test: `tests/test_home_values.py::test_past_values_follow_the_index`

#### Scenario: A year back
- **WHEN** a property's value is 431,500.00 USD and its index is 400,000 for November 2026 and 388,000 for November 2025
- **THEN** its value at 30 November 2025 is 418,555.00 USD

#### Scenario: Bought within the period
- **WHEN** a property was bought in March 2026
- **THEN** it counts at the month ends from 31 March 2026 on, and at none before

#### Scenario: No index
- **WHEN** a property's ZIP code and metro area have no index held
- **THEN** its value at every past month end is its value today

### Requirement: 13.15 A property's growth range comes from its 10-year stretches
The app SHALL take a property's slowest, typical and fastest yearly growth as the lowest, median and highest compound yearly growth over each 120-month stretch of its index, to 0.1 percent, given 121 months or more.

**Rationale:** Home prices are regional; the area's own history gives the range Projections uses.
**Traces to:** 13, 13.12
**Verified by:** Test: `tests/test_home_values.py::test_growth_stretches`

#### Scenario: Three stretches
- **WHEN** a property's index holds 123 months whose three 120-month stretches grew by 25%, 50% and 100%
- **THEN** its slowest growth is 2.3%, its typical growth 4.1% and its fastest 7.2% a year

#### Scenario: Too little history
- **WHEN** a property's index holds 100 months
- **THEN** its growth is shown as not known

### Requirement: 13.16 Zillow is named as the source
Every view that shows figures worked out from Zillow's index SHALL show the line "Home values: Zillow".

**Rationale:** Zillow's terms for its research data ask for credit wherever it is used.
**Traces to:** 13, 7
**Verified by:** Test: `ui/src/screens/RealEstateScreen.test.tsx::names Zillow as the source`

#### Scenario: Real estate and Net worth
- **WHEN** a property's ZIP code has an index and the owner opens Real estate, then Net worth
- **THEN** both views show "Home values: Zillow"

#### Scenario: No index
- **WHEN** no property has an index held
- **THEN** neither view shows the line

### Requirement: 13.17 Each RentCast estimate is kept with its date and range
The app SHALL keep each RentCast estimate with its date, the address it was for, and its low and high figures, each in whole cents.

**Traces to:** 13, 4
**Verified by:** Test: `tests/test_real_estate.py::test_estimates_are_kept`

#### Scenario: An estimate is read
- **WHEN** RentCast answers with a price of 431500, a low of 395000 and a high of 468000 on 2026-12-14
- **THEN** the property holds an estimate dated 2026-12-14 for its address, of 431,500.00 USD, ranging from 395,000.00 to 468,000.00 USD
