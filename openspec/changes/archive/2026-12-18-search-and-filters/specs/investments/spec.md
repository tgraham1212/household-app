## ADDED Requirements

### Requirement: 12.55 Trades searches symbols, names and accounts
The Trades view SHALL offer a search box in its views row that narrows the figures, the dots, By group and the list to the trades whose symbol, security name or account holds the typed words, case ignored.

**Rationale:** The owner looks at one stock's sales on their own (#29, round 10, option C, 2026-12-18).
**Traces to:** 12, 12.37
**Verified by:** Test: `tests/test_trades_search.py::test_search_narrows_the_view`, `ui/src/screens/TradesScreen.test.tsx::searches symbols, names and accounts`

#### Scenario: One symbol
- **WHEN** 10 trades are shown and the owner types "intc", which matches 3 INTC trades
- **THEN** the figures, the chart and By group cover those 3, and the list holds those 3 rows

#### Scenario: An account
- **WHEN** the owner types "rollover" and one account is named Rollover IRA
- **THEN** only that account's trades are shown

#### Scenario: Taxes and lots stay whole
- **WHEN** the owner types "intc"
- **THEN** Taxes on trades and Long term soon still cover every Brokerage trade and lot, as they do for the account, term and year choices

### Requirement: 12.56 Trades' Gain heading filters gains or losses
The Gain heading of Trades sold SHALL open a menu that shows Gains, Losses or Any, and narrows the figures, the dots, By group and the list to match.

**Traces to:** 12, 12.25
**Verified by:** Test: `tests/test_trades_search.py::test_gain_choice`, `ui/src/screens/TradesScreen.test.tsx::filters gains or losses`

#### Scenario: Losses
- **WHEN** the owner chooses Losses and 4 of the 10 trades lost money or broke even
- **THEN** the figures, the chart, By group and the list cover those 4, and "Sold with a gain" reads 0 of 4

#### Scenario: A trade with no cost
- **WHEN** one trade has no known cost
- **THEN** it is shown under Any and left out under Gains and under Losses

#### Scenario: The heading shows the filter is on
- **WHEN** Losses is chosen
- **THEN** the Gain heading is drawn brighter and underlined, with its funnel shown

### Requirement: 12.57 Trades' headings sort the list
Each heading of Trades sold SHALL sort the list by that column, a second choice of the same heading turning the order around, with an arrow on the heading in use, the Gain menu also offering largest gain first and largest loss first, and newest sold first within equal values.

**Traces to:** 12, 12.40
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::sorts by any heading`

#### Scenario: Largest loss first
- **WHEN** the owner chooses "Largest loss first" in the Gain menu
- **THEN** the list starts with the trade that lost the most, and the Gain heading shows an arrow

#### Scenario: By symbol
- **WHEN** the owner chooses the Symbol heading
- **THEN** the list runs from A to Z by symbol, newest sold first within a symbol

#### Scenario: The figures do not move
- **WHEN** the owner sorts by any heading
- **THEN** the figures, the chart and By group are unchanged

### Requirement: 12.58 Trades shows how many match and clears them at once
While a search, a gain choice other than Any or a sort other than newest sold first is set, Trades sold SHALL show beside its title how many trades match out of how many the account, term and year choices hold, and offer "Clear all", which clears the three.

**Traces to:** 12, 12.55
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::shows how many match and clears them`

#### Scenario: A search and a filter on
- **WHEN** the owner has typed "brokerage" and chosen Losses, and 2 of the 10 trades match
- **THEN** the title reads "Trades sold 2 of 10" with "Clear all"

#### Scenario: Cleared
- **WHEN** the owner chooses Clear all
- **THEN** the search box is empty, Any is chosen, the list is newest sold first, and the count and Clear all are gone

### Requirement: 12.59 Trades keeps its search, filter and sort until the app locks
The Trades view SHALL keep its search, gain choice and sort while the owner moves to other views and back, start with none of them set each time the app is opened or unlocked, and write none of them to disk.

**Rationale:** As for the Register (11.44).
**Traces to:** 12, 8.13
**Verified by:** Test: `ui/src/SignedIn.test.tsx::keeps the trades search until the app locks`

#### Scenario: Away and back
- **WHEN** the owner chooses Losses, opens Holdings, then comes back to Trades
- **THEN** Losses is still chosen

#### Scenario: After a lock
- **WHEN** the app locks and the owner signs in again
- **THEN** the Trades search box is empty and Any is chosen

## MODIFIED Requirements

### Requirement: 12.40 Trades lists each trade sold
The Trades view SHALL list each trade sold, newest first until the owner sorts by a heading (12.57), with its symbol, account, buy and sale dates, time held, shares, amount paid, amount sold for, gain, return and term, a Retirement trade's term reading "no tax", and a total row.

**Traces to:** 12, 12.19, 12.25
**Verified by:** Test: `ui/src/screens/TradesScreen.test.tsx::lists each trade sold`

#### Scenario: A sale that used two lots
- **WHEN** one sale used shares from 2 lots
- **THEN** the list has 2 rows for it, one for each lot, each with its own buy date and term
