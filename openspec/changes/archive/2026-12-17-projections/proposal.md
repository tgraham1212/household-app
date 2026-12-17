# Proposal

## Why

The app shows where the money went and what the household owns today. It cannot yet answer
the owner's planning questions:

- **Each month:** what does a usual month leave over? How much of the spending is essential
  and how much discretionary? What do large one-time costs (a medical bill, a car or house
  repair) add up to?
- **Over the years:** where is net worth heading, from the house, the investments, retirement
  savings, spending and income?

This is change 2b-2 of the whole frame (GitHub issue #15). It comes after change 2b-1,
Assets and real estate (#14), whose home values, growth range, net worth and loan schedules
it carries forward. The decisions were made on 2026-12-14, 2026-12-15 and 2026-12-16, and
are recorded on issue #15. The views were chosen in the frame mock-ups
(https://claude.ai/artifact/VFXvoACL9rKNpVuYQ1u4pa):

- Projections › Monthly: round 5 B;
- Projections › Long term: round 5 B;
- Settings › Categories: round 4, the two new settings;
- Settings › Assumptions: round 6, beside the tax rates.

Retirement planning is out of scope (decided 2026-12-14).

This is also the project's first epic. The plan is written together; the build is then split
into five pieces, each a sub-issue of #15, which helper agents build in parallel and which are
joined into one pull request.

## What Changes

- **Two settings on each spending category** (Settings › Categories):
  - **Essential or Discretionary**, for example Groceries essential, Dining out discretionary;
  - **Everyday, yes or no:** spending that happens all through the month, such as groceries
    and fuel.

  Every starting category gets a sensible first value; the owner can change any of them.
- **Each spending transaction has a kind:**
  - **Scheduled:** its vendor recurs (as the Recurring view already decides);
  - **Everyday:** otherwise, when its category is an everyday one;
  - **One-time:** everything else.

  Crossed with Essential or Discretionary, this gives six kinds of spending. A co-pay is
  essential one-time; furniture is discretionary one-time.
- **Projections › Monthly** (new):
  - the usual month: income, spending (with its essential part), what is left over, what
    goes to investments and how much cash grows;
  - one-time costs as a monthly set-aside, the last 12 months' total ÷ 12;
  - the cash cushion: how many months of essential spending the cash covers, against the
    usual 3 to 6;
  - each of the last 12 months by kind against income, and 6 months ahead;
  - a usual month as steps from income down to what is left, with a switch to a table;
  - cash over the next 12 months, with bills that come less often than monthly marked;
  - the list of one-time costs of the last 12 months.
- **Projections › Long term** (new):
  - net worth today and in 5, 10 and 20 years, expected with a low-to-high range;
  - one chart per part (cash, investments, retirement, homes, loans) on one scale, and a
    table of the parts;
  - the year the mortgage is paid off;
  - figures in future dollars, with the today's-dollar equivalent beside them in the tables
    and on hover.
- **Settings › Assumptions** gains the projections' assumptions beside the tax rates:
  - market return a year, low / expected / high: 4.5% / 7.5% / 9.5%;
  - income raises: 3.5% a year;
  - inflation: 2.5% a year, which spending rises with and today's dollars are figured from;
  - money left over: stays in cash, or goes to investments.
- **The menu:** Projections' single "Outlook" view becomes two views, Monthly and Long term.
- **Nothing is stored or sent:** projections are worked out on each request from the data
  the profile already holds, and make no request outside the PC.

Not in this change: retirement modelling, rental properties (#13), and taxes on investment
growth (the figures are before tax, and say so).

## Capabilities

### New Capabilities

- `projections`: where the household is heading:
  - each spending transaction's kind, and the usual month built from them;
  - the set-aside for one-time costs, the cash cushion, and cash over the next 12 months;
  - each part of net worth carried forward 20 years, with a low and a high range;
  - future and today's dollars;
  - the projections' assumptions in Settings › Assumptions;
  - the Monthly and Long term views.

### Modified Capabilities

- `needs`: a new top-level need, 14: where the household is heading.
- `categories`: a new requirement, 11.28: each spending category is Essential or
  Discretionary, and Everyday or not; requirement 11.9 now lists both settings in Settings ›
  Categories.
- `visual-style`: requirement 7.19's example of a view not built yet no longer names
  Projections › Outlook, which this change replaces with two built views.

## Impact

- **Engine:**
  - **Layout step:** `007_projections.sql` adds `essential` and `everyday` to `categories`,
    with the starting values, and the assumptions' defaults to `settings`.
  - **New package** `engine/household/projections/`: the answers for the two views, and the
    reading and keeping of the assumptions and category settings.
  - **Calculations:** new modules `calculations/usual_month.py` (Calc 18: kinds, the usual
    month, the set-aside, the cushion, cash ahead) and `calculations/long_term.py` (Calc 19:
    each part carried forward, the range, today's dollars). They reuse Calc 6 (recurring),
    Calc 7 (the usual), Calc 11 (money put in), Calc 15 (loans) and Calc 16 (home growth).
  - **Requests:** `GET /api/projections/monthly`, `GET /api/projections/long-term`,
    `GET` and `PUT /api/settings/assumptions`; `GET /api/categories` and
    `PUT /api/categories/{id}` gain the two settings. All read or change local records only.
- **Screen:**
  - new `MonthlyScreen` and `LongTermScreen`, with new charts for the steps, the range line
    and the cushion;
  - `CategoriesScreen` and `AssumptionsScreen` gain the new settings;
  - `menu.ts`: Outlook replaced by Monthly and Long term;
  - new colour tokens for the kinds of spending and for the range.
- **Demo profile:** its categories take the starting values; its recurring bills, everyday
  spending, one-time costs, investments, home and mortgage already give every figure
  something to show.
- **Documents:** new `docs/projections.md` (registered); `docs/calculations.md` gains Calc 18
  and 19; `docs/local-api.md`, `docs/cash-flow.md`, `docs/screen-map.md` (with the chosen
  mock-ups) and `docs/style-guide.md` are updated.
- **Cost:** none. No outside service and no new host or POST address.
- **Way of working:** the first epic. Issue #15 is the parent; pieces A to E are its
  sub-issues; one branch and one pull request for the whole change.
