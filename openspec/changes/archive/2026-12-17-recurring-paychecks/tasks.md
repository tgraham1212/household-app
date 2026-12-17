# Tasks

One branch, `recurring-paychecks`, and one pull request, closing #62. Claude does every task; there are no helper pieces. Tests come first in each group, with the failing run seen before the code changes.

## 1. Branch and plan

- [x] 1.1 Commit this change's planning files on `recurring-paychecks`, started from an up-to-date `main`; verify `openspec validate recurring-paychecks --strict` passes, `git status` is clean, and #62 is In progress on the board with a status comment pointing at the plan

## 2. Same-day deposits and steady amounts (design Decisions 1 and 2)

- [x] 2.1 Write `tests/test_recurring.py::test_paycheck_events_keep_it_recurring`, with invented vendors, covering 11.10's "A bonus paid on payday" and "A partial first week" (and the holiday case, which group 3 makes pass), plus cases that must not change: "Seen twice" still fails, a vendor seen 3 times on only 2 distinct days isn't recurring, and 4 visits with one odd amount still wait in To sort. Add 11.11's "One unusual bill" to `test_varying_bill_is_recurring`, its amounts chosen so fewer than 80% are within 10% of the median. Verify both tests fail for the new cases on today's code, and record the failing run.
- [x] 2.2 In `engine/household/calculations/recurring.py`, find the rhythm, the visit count and the ended check from the distinct days, and make `_within` take the 80% share for both bands. Keep the median, the low and high amounts, and the transaction ids over every visit. Verify the bonus, partial-week and unusual-bill cases pass, and `uv run pytest tests/test_recurring.py` passes apart from the holiday case.
- [x] 2.3 Update Calc 6 in `docs/calculations.md` (the distinct days; steady and "about" at 80% of amounts; an assumption on bonuses, which stay out of an item's amount) and the rules list in `docs/cash-flow.md`. Verify `uv run pytest tests/test_calculations_doc.py tests/test_feature_docs.py` passes.

## 3. Holiday shifts (design Decision 3)

- [x] 3.1 Extend `test_paycheck_events_keep_it_recurring` with the cases that must not change: a twice-a-month paycheck on the 1st and 15th over 3 months is still twice a month, not every two weeks; a weekly vendor that misses one week (7, 7, 14, 7) keeps no pairing. Verify the holiday case fails and the others pass on group 2's code.
- [x] 3.2 In `find_rhythm`, for every week and every two weeks only, count a gap outside the window as fitting when it and the gap just before or after it come to 2 rhythm lengths within 1 day. Verify `uv run pytest tests/test_recurring.py` passes.
- [x] 3.3 Describe the holiday rule under Calc 6 in `docs/calculations.md` (the window table's note and an example: 12 then 15 days) and in `docs/cash-flow.md`. Verify `uv run pytest tests/test_calculations_doc.py` passes.

## 4. What the rest of the app sees

- [x] 4.1 Add `tests/test_usual_month.py::test_paycheck_with_bonus_and_holiday_counts` (or the projections request test, whichever builds a usual month from transactions): a biweekly paycheck with a same-day bonus and a holiday shift counts in a usual month's income at its median amount × 26 ÷ 12, without the bonus. Verify it passes.
- [x] 4.2 Run every check: `uv run ruff check`, `uv run pytest` (window tests included), `npm --prefix ui test` and `npm --prefix ui run build`. Verify all pass; for any demo figure a test had to change, say why in the commit, and look at Cash flow › Recurring and Projections › Monthly on the demo.

## 5. The owner's profile and the pull request

- [x] 5.1 The owner runs the counts-only income check (`income_check.py` in the session's scratch folder) on the real profile with the app closed. Verify the paycheck that began in September 2026 is now counted as recurring every two weeks, and that "Income, a usual month" is close to the median month's actual income. Expect some gap, since a bonus and irregular money in aren't counted.
- [x] 5.2 Push `recurring-paychecks` and open one pull request closing #62. Verify Checks, Window and Secret scan are green, and post the status on #62.

## Workflow follow-up

- After the owner merges the pull request, archive the change on its own branch and pull request, syncing 11.10 and 11.11 into `openspec/specs/recurring/spec.md`.
