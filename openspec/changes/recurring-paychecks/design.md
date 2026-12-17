# Design

## Context

Calc 6 (`engine/household/calculations/recurring.py`, documented in `docs/calculations.md`)
groups posted transactions by vendor key and direction, then:

- finds a rhythm from the gaps between visits: at least 80% of gaps in one window, tried
  in order (weekly 6–8, every two weeks 13–15, twice a month by days of the month, monthly
  27–33, quarterly 85–97, yearly 355–375);
- calls the amounts steady when every one is within 10% of the median, and "about" when
  every one is within 35%, for monthly or slower;
- drops an item once no visit has come for two rhythm lengths.

Everything built on recurring items calls `recurring.find`: Cash flow › Recurring, the
Register's "Repeats", the Overview's "Coming up", and Projections. See proposal.md for why
the rules change.

## Goals / Non-Goals

**Goals:**

- The three events in the proposal stop hiding a paycheck: a same-day bonus, a holiday
  shift, and one partial week.
- Every vendor that is recurring today stays recurring, with the same rhythm.

**Non-Goals:**

- Joining two vendor names into one source, for example after a payroll provider changes.
  This wasn't needed for the owner's paychecks; it would be its own change.
- Changing how a usual month counts income (requirement 14.2). A bonus stays out of the
  usual income: the item's amount is the median, as before.
- Any change to ending, next dates or the owner's Recurring and One-time marks.

## Decisions

### 1. The rhythm is found from the distinct days

`find` takes the sorted set of visit days for the rhythm, the visit count ("seen on at
least 3 days") and the ended check. The amounts, the median, the low and high amounts, and
the transaction ids still use every visit.

- *Alternative: add same-day amounts together.* A bonus would then look like a 158%
  paycheck and break the steady amount. Keeping each deposit as an amount and dropping
  only the 0-day gap keeps both rules simple.

### 2. Steady and "about" take the same 80% share as the rhythm

`_within` becomes "at least 80% of the amounts are within the band" (the existing
`_FIT_SHARE`), for both the 10% and the 35% bands.

- With 3 or 4 visits, 80% still means every one. One odd amount is allowed from 5 visits
  on, which keeps a short, uneven history in To sort.
- *Alternative: drop the highest and lowest amount.* That ignores outliers even on a
  vendor seen 3 times, which is too loose for spending.

### 3. A holiday shift: a gap outside the window that its neighbour makes up, for every week and every two weeks only

A gap outside the window still counts as fitting when, together with the gap just before or
just after it, the two come to 2 rhythm lengths within 1 day. The neighbour may itself be in
the window or not:

- every two weeks: 12 then 15 (the owner's November payday), 12 then 16, 17 then 11, any
  pair coming to 27 to 29 days;
- every week: 5 then 9, 6 then 9, any pair coming to 13 to 15 days.

Once Decision 1 drops the bonus's 0-day gap, the owner's history fits without this rule:
5 of its 6 gaps are in the window. The rule matters for a short history, such as a new
job's first paydays (14, 12 and 15 days: 2 of 3 without it), or two shifts close together.

- *Alternative: widen the windows* (12 to 16 days for every two weeks, as first described to
  the owner). A twice-a-month paycheck on the 1st and 15th has gaps of 14, 16 and 17 days.
  With only a few months of history, 4 of 5 gaps would fall in 12 to 16, and it would be
  misread as every two weeks. Under the pair rule its 16 or 17 next to a 14 makes 30 or 31,
  not 27 to 29, so those gaps still miss.
- *Monthly and slower* already have wide windows (±3 days or more), and twice a month
  allows 3 days either side, so the pair rule isn't applied to them.

### 4. Order and everything after the rhythm stay as they are

The order of rhythms, the next date, the ended check and the owner's marks don't change.
A steady item's amount is still the median of all its amounts.

## Risks / Trade-offs

- [More spending becomes recurring] A shop visited weekly with mostly the same amount could
  now be recurring, and Projections would count it as scheduled rather than everyday.
  → The 10% band and 5 or more visits for any exception make that rare. The full tests
  are run, and any demo figure that changes is looked into, not just updated.
- [A same-day duplicate is hidden] Two different charges from one vendor on the same day
  used to break the rhythm and now don't. → That is the wanted outcome for paydays, and
  their amounts still count, so an uneven pair still fails the 80% amount rule.
- [Few visits] A new job's first 3 or 4 paychecks must all be within 10%. → It becomes
  recurring once one more steady paycheck comes, as before.

## Migration Plan

Nothing is stored: recurring items are worked out each time they're needed. The new rules
apply the moment the engine starts. To go back, revert the commit.
