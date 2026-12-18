## ADDED Requirements

### Requirement: 14.21 The cash chart marks the months with bills beyond the usual by their total
The Monthly cash chart SHALL mark each month with bills beyond the usual month by a dot sized by their total, and name those bills, with their amounts and total, only in the box that follows the pointer.

**Rationale:** Names beside the line ran into each other (#67; round 9, option C).
**Traces to:** 14, 14.10, 7.23
**Verified by:** Test: `ui/src/charts/charts.test.tsx::marks the months with bills beyond the usual by their total`

#### Scenario: Two bills in one month
- **WHEN** August 2027 holds a tuition payment of 3,200.00 USD and a cabin booking of 950.00 USD, and the cash at the end of August is 77,066.00 USD
- **THEN** the chart writes neither name, and pointing at August shows the month, cash 77,066.00 USD, both bills with their amounts, and "Beyond the usual month -4,150.00 USD"

#### Scenario: Dots sized by the month's total
- **WHEN** January, April, July and October each hold a water bill of 186.00 USD and August holds bills of 4,150.00 USD
- **THEN** August's dot is the largest, the four water months' dots are the same size, and no dot is smaller than the smallest dot of the style guide

#### Scenario: Many long names close together
- **WHEN** 5 bills with names of over 20 characters fall in 3 months next to each other
- **THEN** no text on the chart overlaps other text
