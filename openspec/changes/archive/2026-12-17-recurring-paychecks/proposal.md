# Proposal

## Why

Projections › Monthly takes a usual month's income from the recurring money in only
(requirement 14.2). On the owner's real profile it came to about a quarter of a typical
month's actual income. Two of the owner's three paychecks were not recognized as
recurring. A counts-only check of the real profile on 2026-12-17 showed why: no names or
amounts were read, only days, gaps and amounts as a share of usual.

- **The job that began in September 2026** (every two weeks) has steady amounts, but no
  rhythm was found:
  - A bonus is paid as a second deposit on payday, so one gap is 0 days.
  - A payday moved by a holiday gives 12 days and then 15.
  - Only 5 of its 7 gaps fit "13 to 15 days" (71%), and 80% is needed (requirement 11.10).
- **The weekly job that ended in August 2026** had a clear rhythm. Its first deposit was a
  partial week at 83% of usual, and requirement 11.10 wants every amount within 10%, so
  the whole source waited in To sort.

So a paycheck is lost to one ordinary event: a bonus, a holiday, or a first or last partial
week. The rules were decided with the owner on 2026-12-17 (GitHub issue #62).

## What Changes

- **Same-day deposits:** a vendor's rhythm is judged on the days it was seen. A second
  deposit, or a second payment, from the same vendor on the same day doesn't break the
  rhythm. Its amount still counts among the vendor's amounts.
- **Steady amounts allow an odd one out:** a vendor is steady when at least 80% of its
  amounts are within 10% of the usual (middle) amount, rather than every amount. The same
  80% share applies to the 35% band for bills that vary (requirement 11.11). This is the
  share the rhythm rule already allows to miss.
- **Holiday shifts:** a payday moved early or late keeps its rhythm. A gap outside the
  rhythm's window fits when it and the gap next to it come to two rhythm lengths within
  1 day. Examples: 12 then 15 days for every two weeks, or 5 then 9 days for every week.
- **Ending, next dates and the owner's marks are unchanged.** An ended job still drops out
  of the usual month.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `recurring`:
  - 11.10 changes its rhythm (distinct days, holiday shifts) and its steadiness (80% of
    amounts).
  - 11.11 changes its 35% band to 80% of amounts.

## Impact

- `engine/household/calculations/recurring.py` (Calc 6) and `tests/test_recurring.py`.
- Calc 6 in `docs/calculations.md`.
- Every view built on recurring items sees the new rules: Cash flow › Recurring, the
  Register's "Repeats", the Overview's "Coming up", and Projections (usual income,
  scheduled bills, and which spending counts as scheduled). A vendor that is recurring
  today stays recurring: each rule only lets more patterns fit.
- No new data, no change to the profile's layout, no outside service, nothing written.
- One pull request on branch `recurring-paychecks`; not an epic.
