# Design

## Context

See proposal.md for why. The decisions behind every figure are on issue #15 (its body, and
the comment of 2026-12-16); the requirements are in `specs/`.

What the app already has, and this change reuses:

- **Recurring items** (Calc 6, `calculations/recurring.py`): each vendor's rhythm, usual
  amount, amount over a year and next date, for money in and money out.
- **The usual month** (Calc 7, `calculations/periods.py`): the median of each category's
  spending over up to 12 whole months, with the whole months worked out from the day
  history begins.
- **Cash flow entries** (Calc 8, `calculations/cash_flow.py`): each transaction with its
  category and whether it counts as spending, income or not counted.
- **Money put in** (Calc 11, `calculations/holdings_history.py`): each investment account's
  money put in less taken out, by day; Retirement or Brokerage by account
  (`investments/accounts.py`).
- **Loans** (Calc 15, `calculations/loans.py`): principal and interest, escrow, the schedule
  and the payoff.
- **Home values** (Calc 16, `calculations/home_values.py`): today's value and the area's
  slowest, typical and fastest yearly growth.
- **Settings** (`settings` table, layout 4): the tax rates, kept as exact percent text by
  `investments/views.py` (`tax_rates`, `set_tax_rates`).

Constraints that shape the approach: amounts are whole minor units (`money.py`); every
calculation gets a "Calc N" section; screens take every colour from tokens; the engine writes
files only through the protected profile; nothing new may contact anything outside the PC.

This is the first epic: five pieces are built at the same time by helper agents, each in its
own copy of the project. The design therefore fixes, before any of them starts, every file and
answer that more than one piece touches.

## Goals / Non-Goals

**Goals:**

- Figures that agree with the views the owner already reads: the usual month reuses Calc 7,
  the recurring items reuse Calc 6, the loans reuse Calc 15, the homes reuse Calc 16.
- Projections worked out on request and never stored, so every refresh and every change the
  owner makes shows at once (14.20).
- Pieces that can be built in parallel without editing the same lines.

**Non-Goals:**

- Retirement modelling (withdrawals, ages, Social Security).
- Tax on investment growth, contribution limits, employer matches as a separate figure.
- Scenarios beyond low / expected / high (for example "what if I buy a car").
- Monte Carlo or any random simulation.
- The "Last 12 months" column of the round 4 Categories mock-up: it is not needed to set
  the two settings, and is left for a later change (see Open Questions).

## Decisions

### 1. The epic's three waves

```
 WAVE 1 (Claude, on the change branch, before any helper starts)
   the shared files: answer types, sample answers, request routes,
   seam functions, menu entries, tokens, empty screens, doc skeletons
        |
 WAVE 2 (helper agents, each on its own branch from wave 1's commit)
   A  stored settings + Settings screens        \
   B  Calc 18: kinds, usual month, cash ahead     > first three at once
   C  Calc 19: long term, range, today's dollars /
   D  Monthly screen                            \  then these two
   E  Long term screen                          /
        |
 WAVE 3 (Claude): merge A to E into the change branch, swap the sample
   answers for the real ones, run every check, demo, one pull request
```

Alternatives considered: building the pieces one after another on one branch (slower, no
test of the new way of working); letting each helper add its own shared pieces (five copies
of the menu, the client and the routes would conflict on the same lines).

**What wave 1 lays down**, so that no two pieces edit the same lines:

| Shared file | Wave 1 puts in | Filled in by |
|---|---|---|
| `engine/household/projections/settings.py` | `assumptions(profile)` and `category_flags(profile)`, answering the defaults | A, which reads them from the profile |
| `engine/household/projections/views.py` | `monthly(profile, today)`, `long_term(profile, today)`, refusing with 501 ("not built") until their piece is merged | B (monthly), C (long_term) |
| `engine/household/calculations/usual_month.py`, `long_term.py` | module docstrings only | B, C |
| `engine/household/api/__init__.py` | the four new routes and the wider category body | (no piece edits routes) |
| `docs/local-api.md` | the four new rows, the categories rows updated | (none) |
| `docs/calculations.md` | headings and Module lines of Calc 18 and Calc 19 | B, C |
| `docs/projections.md` | the skeleton, registered in `docs/feature-docs.toml` | each piece its own section |
| `ui/src/api/client.ts` | every new type and request function (section 7) | (none) |
| `ui/src/fixtures/projections.ts` | sample `Monthly`, `LongTerm` and `Assumptions` answers | (none) |
| `ui/src/tokens/tokens.ts` | the new colour tokens (section 9) | (none) |
| `ui/src/menu.ts` | Monthly and Long term in place of Outlook, `built: false` | D and E set their own to `true` |
| `ui/src/SignedIn.tsx` | both screens wired to their requests | (none) |
| `ui/src/screens/MonthlyScreen.tsx`, `LongTermScreen.tsx` | a component taking its answer, showing its title only | D, E |

A helper may not edit a shared file outside its own column. If it finds that it must, it
says so in its report and the change is made in wave 3.

### 2. Layout 7: `007_projections.sql`

```sql
ALTER TABLE categories ADD COLUMN essential INTEGER NOT NULL DEFAULT 0 CHECK (essential IN (0, 1));
ALTER TABLE categories ADD COLUMN everyday  INTEGER NOT NULL DEFAULT 0 CHECK (everyday IN (0, 1));
UPDATE categories SET essential = 1 WHERE name IN (...);   -- the 38 below
UPDATE categories SET everyday  = 1 WHERE name IN (...);   -- the 10 below
INSERT INTO settings (key, value) VALUES
  ('projection.return_low', '4.5'), ('projection.return_expected', '7.5'),
  ('projection.return_high', '9.5'), ('projection.raise', '3.5'),
  ('projection.inflation', '2.5'), ('projection.left_over', 'cash');
```

Matching by name sets the starting categories in a profile made before this change, as in a
new one; a category the owner renamed or added keeps 0 and 0 (Discretionary, not Everyday).

**The written list** (requirement 11.28), 68 spending categories:

| Group | Essential | Discretionary | Everyday |
|---|---|---|---|
| Housing | Mortgage/rent, Property taxes, HOA/common charges, Home insurance, Maintenance & repairs | Cleaning services, Furniture & household | |
| Utilities | Electricity, Gas/oil, Water & sewer, Trash, Phone, Internet | Cable | |
| Food | Groceries | Dining out, Fast food & coffee | Groceries, Dining out, Fast food & coffee |
| Transportation | Car payment/lease, Fuel, Auto insurance, Repairs, Parking & tolls, Public transit, Registration & fees, Tickets | Taxi & rideshare | Fuel, Parking & tolls, Public transit, Taxi & rideshare |
| Health | Health insurance, Doctor & dentist, Pharmacy, Life insurance | Gym | Pharmacy |
| Personal care | Personal supplies | Clothing, Dry cleaning, Salon & barber, Spa & nails | Personal supplies |
| Entertainment | | all 8 | |
| Subscriptions | | all 5 | |
| Kids & education | Childcare & babysitting, Tuition & school fees, School supplies | | |
| Pets | Pet supplies, Vet | | Pet supplies |
| Giving | | all 4 | |
| Taxes & advisors | Federal tax, State & local tax, Lawyer, Accountant & tax prep | Financial advisor | |
| Debt payments | Student loan, Personal loan | | |
| Fees & other | Bank fees, Postage | Other | |

38 Essential, 30 Discretionary, 10 Everyday. The categories of Income and Transfers hold
the columns too, but they are not shown and mean nothing.

Assumptions are kept as exact percent text, as the tax rates are, and read into `Decimal`.

### 3. Kinds and the usual month (Calc 18, requirements 14.1 to 14.7)

`calculations/usual_month.py`. All figures are minor units; every division is rounded half
to even to the cent (Calc 1).

- **Kind** of a spending entry (Calc 8 entries that count as spending): Scheduled when its
  vendor key's money out is recurring (Calc 6, the owner's marks included); otherwise
  Everyday when its category is Everyday; otherwise One-time. "To sort" spending (no
  category) is Discretionary.
- **Months used:** `periods.whole_months(history_from, today)`, up to 12. With none, the
  usual month, set-aside and cushion are not known and the view says so.
- **Income** = Σ recurring money in, each `a year ÷ 12`. **Scheduled** = Σ recurring money
  out, each `a year ÷ 12`, split by its category's Essential flag (its newest transaction's
  category).
- **Loan payments not found** (14.5): for each loan whose next payment is known, look for a
  recurring money-out item with `|usual − payment| ≤ 1% × payment`. None found: add a
  Scheduled Essential item of the payment, monthly, named after the loan, due on the loan's
  next payment day and monthly after.
- **Everyday** = Σ over Everyday categories of `periods.usual_month` of that category's
  Everyday entries by month (Scheduled entries left out).
- **Set-aside** = Σ One-time spending in the months used ÷ their number; split by Essential.
- **Left over** = income − (scheduled + everyday + set-aside); percent of income to 0.1,
  none when income is 0.
- **To investments** = Σ money put into Brokerage accounts (Calc 11, put in less taken out)
  in the months used ÷ their number, never below 0.
- **Cash growth** = left over − to investments.
- **Cash** = Σ latest balances of checking and savings accounts.
- **Cushion** = cash ÷ Essential spending (the Essential parts of scheduled, everyday and
  set-aside), to 0.1 months.

### 4. Months by kind and cash ahead (Calc 18, requirements 14.8 and 14.9)

- **Past months:** the 12 whole months before this one (fewer when history is shorter),
  each with its Scheduled, Everyday and One-time spending and its income, as posted.
- **Months ahead:** this month and the 5 after it. Each: the bills due in the month (every
  recurring money-out item's next dates, stepped on by its rhythm with
  `recurring.next_date`), the usual everyday spending, the set-aside, and the income due.
  This month counts whole, so the bar compares with the past months; this is the one place
  "ahead" includes days already gone.
- **Cash ahead:** a point for today, then each of the next 12 month ends. Each point is the
  one before, plus income due and less bills due in between (after today only), less
  everyday + set-aside + to investments, for the first point × `days left ÷ days in month`
  (days left = days after today), whole for the rest.
- **Bills named on the cash line:** items whose rhythm is every three months or every year,
  at the month they are due.
- **One-time costs list:** each One-time entry of 250.00 USD or more in the months used,
  largest first; the rest grouped by category, each group one row with its count and total,
  after them. The total of all rows equals the set-aside × months used.

### 5. The long term (Calc 19, requirements 14.11 to 14.17)

`calculations/long_term.py`. The model steps one month at a time for 240 months from today's
month end; a "year" is 12 steps. Rates are exact `Decimal`; balances are rounded to the cent
after each step.

| Part | Today | Each month |
|---|---|---|
| Cash | checking + savings balances | + income × (1 + raise)^y − other spending × (1 + inflation)^y − Σ escrow × (1 + inflation)^y − Σ P&I while the loan runs − to investments; with "goes to investments", a step's gain above 0 goes to Brokerage instead |
| Investments (Brokerage) | Brokerage accounts' balances | × (1 + m) + to investments (+ the cash gain, see above) |
| Retirement | Retirement accounts' balances | × (1 + m) + Retirement money put in ÷ months used |
| Homes | each property's today value (Calc 16) | today × (1 + g)^(k ÷ 12), not compounded on rounded values |
| Debts | loans (negative) and cards (negative) | a loan follows `loans.schedule` to 0 at payoff; cards and loans without a schedule hold |
| Other | other accounts | held |

- `y` = whole years passed (0 for steps 1 to 12); `m` = `(1 + R)^(1/12) − 1`; `k` = steps.
- **Other spending** = the usual month's spending less the loan payments it holds (the
  matched recurring items of 14.5, at their usual amount, and the added items). Each loan's
  monthly payment is then taken back as P&I (Calc 15, fixed, until the payoff month) plus
  escrow (Calc 15, rising with inflation, for as long as the projection runs). A loan whose
  P&I is not known keeps its whole payment inside other spending.
- **Range:** expected = expected return, typical growth; low = low return, slowest growth;
  high = high return, fastest growth. Cash, debts and other are the same in all three
  (14.15). A property without growth figures is held in all three (14.17).
- **Today's dollars:** `figure ÷ (1 + inflation)^(k ÷ 12)`, to the cent (14.16).
- **Answered points:** today and every 12 steps after (21 points), each with every part's
  expected, low, high and expected-in-today's-dollars. The year label is today's year + n.
- **Mortgage paid off:** the payoff month of the loan linked to the primary residence, else
  of the largest loan with a schedule, else none.
- **Cash below zero:** the first year whose point has cash below 0, or none.

Alternatives considered: yearly steps (simpler, but the mortgage would stop mid-year in the
wrong place); inflating loan payments with everything else (wrong for fixed-rate loans,
decided on 2026-12-16).

### 6. Requests

| Method | Path | Answer |
|---|---|---|
| GET | `/api/projections/monthly` | `Monthly` |
| GET | `/api/projections/long-term` | `LongTerm` (all 20 years; the screen cuts it to 5 or 10) |
| GET | `/api/settings/assumptions` | `Assumptions` |
| PUT | `/api/settings/assumptions` | the fields of `Assumptions` without `defaults`, or `{defaults: true}`; answers `Assumptions`. Refuses with 400 and a plain message when a value is out of range, has more than 2 decimal places, or low > expected or expected > high |
| GET | `/api/categories` | each category gains `essential` and `everyday` |
| PUT | `/api/categories/{id}` | the body may carry `name`, `essential`, `everyday`, each optional |

Every request reads or changes local records only (5.3); none contacts anything outside the
PC. `day_for(profile)` gives today, as for the other views, so the demo profile's figures are
fixed.

### 7. Answer shapes (written into `ui/src/api/client.ts` by wave 1)

`Amount` is the existing `{ minor, currency }`. Percents are numbers (one decimal) or null,
as `NetWorth.change_percent` is; assumptions are exact text, as `TaxRates` are.

```ts
export type SpendingKind = "scheduled" | "everyday" | "one_time";

export interface UsualPart { kind: SpendingKind; essential: boolean; amount: Amount }

export interface Monthly {
  today: string;                    // YYYY-MM-DD
  months_used: number;              // whole months the usual rests on, 0 to 12
  usual: null | {                   // null when months_used is 0
    income: Amount;
    spending: Amount;
    essential: Amount;
    left_over: Amount;
    left_over_percent: number | null;
    to_investments: Amount;
    cash_growth: Amount;
    parts: UsualPart[];             // 6: scheduled, everyday, one_time essential, then the same discretionary
  };
  set_aside: Amount | null;
  cushion: { cash: Amount; months: number | null; line: Amount | null };  // line = 3 months of essentials
  months: { month: string; ahead: boolean; income: Amount;
            scheduled: Amount; everyday: Amount; one_time: Amount }[];     // oldest first, up to 18
  cash_ahead: { on: string; cash: Amount; bills: { name: string; amount: Amount }[] }[];  // today + 12
  one_time: {
    rows: { on: string | null; name: string; category: string | null;
            essential: boolean; count: number; amount: Amount }[];         // on/name of a group row: null/category name
    total: Amount;
  };
  added_loans: string[];            // loans whose payment was added as a bill (14.5)
}

export type LongTermPart = "cash" | "investments" | "retirement" | "homes" | "debts" | "other";

export interface Projected { expected: Amount; low: Amount; high: Amount; today_dollars: Amount }

export interface LongTerm {
  today: string;
  assumptions: AssumptionValues;    // the values used
  usual: { income: Amount; spending: Amount } | null;   // a month, today
  contributions: { investments: Amount; retirement: Amount };   // a year
  points: { years: number; on: string; net_worth: Projected;
            parts: Record<LongTermPart, Projected> }[];    // 21: years 0 to 20
  mortgage_paid_off: string | null; // YYYY-MM
  cash_below_zero: number | null;   // the first year, counted from today
  held: { name: string; why: "no_schedule" | "no_growth" }[];
  zillow: boolean;                  // a home's growth comes from Zillow's index, so it is named
}

export interface AssumptionValues {
  return_low: string; return_expected: string; return_high: string;
  raise: string; inflation: string; left_over: "cash" | "investments";
}

export interface Assumptions extends AssumptionValues { defaults: AssumptionValues }
```

`CategoryGroup.categories` becomes `{ id; name; essential: boolean; everyday: boolean }[]`.

The sample answers in `ui/src/fixtures/projections.ts` use the round 5 B mock-ups' invented
figures (a usual month of 6,240.00 in, 4,531.00 out; net worth of 520k today), so the
screens can be built and drawn before the engine answers.

### 8. Screens and charts

- **`MonthlyScreen`** (piece D), round 5 B from the top: the five figures (income, spending
  with its essential part, left over with its percent, set-aside, cushion); "Each month" as
  stacked columns by kind with income as a line, months ahead marked (`StackedColumns`
  gains what it needs, or a new chart if it cannot); "A usual month" as steps (a new
  `UsualSteps` chart: income, the three essential kinds, "Essentials covered", the three
  discretionary kinds, "Left over", "Moved to investments", "Cash grows by") with a
  Steps / Table switch; "Cash, the next 12 months" as a line with the 3-month line and the
  named bills; "Cushion" as a bar against the usual 3 to 6 (`CushionBar`); "One-time costs"
  as a table with its total. With `usual` null, one line says there is not yet a whole
  month of history.
- **`LongTermScreen`** (piece E), round 5 B: 5Y / 10Y / 20Y beside the view's title; the
  figures (today, in 5, 10 and 20 years with their range, mortgage paid off); net worth as
  a line with low and high lines (a new `RangeLine` chart), hover giving the year, the three
  figures and today's dollars; the assumptions used in one line with a link to Settings ›
  Assumptions; each part as a small `RangeLine` on one shared scale; "By part" as a table of
  today, 5, 10 and 20 years with today's dollars under each figure. "Before tax" is said
  once, beside the investments and retirement charts. Parts held level are named under the
  table; cash below zero is named in the figures.
- **`CategoriesScreen`** (piece A): two controls on each category row of a spending group,
  Essential / Discretionary and Everyday, saving at once as the rest of the view does.
- **`AssumptionsScreen`** (piece A): round 6's "Market return" and "Income and savings"
  sections above the tax rates, plus Inflation; the existing Save and "Put back the
  defaults" serve both sets.

**Colour tokens (wave 1):** one per kind of spending (Scheduled, Everyday, One-time), each
with a lighter Discretionary step; the range band and the low and high lines; derived in
OKLCH from existing hues and listed in the tokens' pairings, so the token tests check them.

### 9. Demo profile

No new data is needed: the demo already has paychecks and bills that recur, everyday
grocery, dining and fuel spending, one-time costs, monthly money put into Brokerage and
Retirement funds, a primary home with a mortgage and a second home with the owner's value.
It takes the starting flags from layout 7. If a figure on either view has nothing to show
(for example no bill every three months or every year), wave 3 adds one invented recurring
bill to `demo.py`.

### 10. Documents

- `docs/projections.md` (new, registered with the projections package, the two calculation
  modules and the two screens): what each view answers, where each figure comes from, and
  that nothing is stored.
- `docs/calculations.md`: Calc 18 (a usual month and cash ahead) and Calc 19 (the long term).
- `docs/cash-flow.md`: the two category settings (piece A).
- `docs/local-api.md`: the requests of section 6 (wave 1).
- `docs/screen-map.md`: Projections' two views, the chosen mock-ups and their state; the
  Assumptions row (wave 3).
- `docs/style-guide.md`: the new charts and tokens (D and E for charts, wave 1 for tokens).

### 11. The pieces as sub-issues

Each piece becomes a sub-issue of #15 written to the card rule: the goal, the requirements
it meets, the files it owns (section 1), the files it reads, the project rules that apply,
how to run the checks on this PC, and what "done" means (its tests named in the
requirements pass, with every check, in its own copy). Helpers branch from wave 1's commit
and never push; Claude merges each finished branch into `projections` in wave 3.

## Risks / Trade-offs

- [Two helpers still touch one file] → Section 1's table gives each shared file one owner;
  a helper that needs more reports it instead of editing; Claude resolves in wave 3.
- [B and C are built before A stores the settings] → They read the settings only through
  `projections/settings.py`, whose wave 1 answers are the defaults; when A is merged the
  same calls read the profile.
- [A loan payment matched to the wrong recurring item, or not matched] → The 1% match is
  narrow; the loans whose payment was added are named in the Monthly view
  (`added_loans`), so a double count can be seen and the payment's category corrected.
- [A usual month on little history] → `months_used` is shown; with no whole month nothing
  is projected.
- [Projections read as promises] → Every long-term figure is shown with its range, the
  assumptions used are on the view, and figures are before tax.
- [The screen built against sample answers that differ from the engine's] → Both come from
  section 7's types; `ui/src/api/client.test.ts` and the engine's API tests check the same
  field names; wave 3 opens both views on the demo profile before the pull request.
- [More work per request] → 240 steps × 3 runs is small; investments history (Calc 11) is
  the slow part and is already read by other views.

## Migration Plan

- Layout 7 runs once on each profile when it is opened, as earlier layout steps do; the
  safety copy before a layout step is made as usual.
- Rolling back: the columns and settings rows are left unused by an older app; nothing else
  is stored.

## Open Questions

- The round 4 Categories mock-up also shows each category's last 12 months of spending.
  It is left out of this change; a backlog issue can add it if the owner wants it while
  setting the flags.
- Whether the demo profile needs an extra yearly bill (section 9) is only known once the
  views are drawn on it.
