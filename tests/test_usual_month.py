"""A usual month and cash ahead (Calc 18; docs/calculations.md, requirements 14.1 to 14.9).

The figures are worked on plain inputs, as the scenarios of each requirement give them; the
last test asks for the whole answer from the demo profile.
"""

from datetime import date

import pytest
from conftest import enter
from household import demo
from household.calculations import periods, recurring
from household.calculations import usual_month as um
from household.calculations.usual_month import (
    Bill,
    Flow,
    LoanPayment,
    Spent,
)
from protection_tools import sign_in

D = 100  # a dollar, in minor units


def bill(name, rhythm, amount, last, nxt, essential=False) -> Bill:
    last, nxt = date.fromisoformat(last), date.fromisoformat(nxt)
    return Bill(name, rhythm, amount * D, last, nxt, essential)


def spent(on, kind, amount, essential=False, name="", category=None) -> Spent:
    return Spent(date.fromisoformat(on), kind, essential, amount, name, category)


# -- 14.1 ---------------------------------------------------------------------------------


def test_spending_kinds():
    scheduled = {"streamline tv"}
    # A recurring bill is Scheduled, even in a category that is not Everyday.
    assert um.kind_of("streamline tv", False, scheduled) == um.SCHEDULED
    # Not recurring, in an Everyday category: Everyday.
    assert um.kind_of("maple street market", True, scheduled) == um.EVERYDAY
    # Not recurring, in a category that is not Everyday: One-time.
    assert um.kind_of("tall pines plumbing", False, scheduled) == um.ONE_TIME
    # No category and not recurring: One-time (and Discretionary, as nothing marks it).
    assert um.kind_of("corner stall", False, scheduled) == um.ONE_TIME
    # A recurring vendor is Scheduled even when its category is Everyday.
    assert um.kind_of("streamline tv", True, scheduled) == um.SCHEDULED


# -- 14.2 ---------------------------------------------------------------------------------


def test_usual_income_and_scheduled():
    pay = bill("Kestrel Works", recurring.BIWEEKLY, 2400, "2026-12-04", "2026-12-18")
    interest = bill("Bank A interest", recurring.MONTHLY, 40, "2026-12-01", "2027-01-01")
    income, _ = um.monthly_total([pay, interest])
    assert income == 524000  # 2,400.00 x 26 / 12 = 5,200.00, plus 40.00

    insurance = bill("Harbor Mutual", recurring.YEARLY, 1188, "2026-03-05", "2027-03-05", True)
    cable = bill("Streamline TV", recurring.MONTHLY, 70, "2026-12-02", "2027-01-02")
    total, essential = um.monthly_total([insurance, cable])
    assert (total, essential) == (9900 + 7000, 9900)  # the yearly bill adds 99.00, Essential


def test_paycheck_with_bonus_and_holiday_counts():
    # A new job's first 4 paydays, 14, 12 and 15 days apart, with a 1,400.00 bonus paid the
    # same day as the third (Calc 6, requirement 11.10): the paycheck counts at 2,400.00 x 26
    # / 12, and the bonus not at all.
    paydays = [date(2026, 11, 4), date(2026, 11, 18), date(2026, 11, 30), date(2026, 12, 15)]
    deposits = [
        recurring.Visit(n + 1, "Brightwater Design", on, amount * D)
        for n, (on, amount) in enumerate(
            [(day, 2400) for day in paydays] + [(paydays[2], 1400)]
        )
    ]
    found = recurring.find(deposits, {}, date(2026, 12, 17))
    (item,) = found.recurring
    pay = Bill(item.vendor, item.rhythm, item.amount_minor, item.last_on, item.next_on)
    assert (pay.rhythm, pay.amount_minor) == (recurring.BIWEEKLY, 2400 * D)
    income, _ = um.monthly_total([pay])
    assert income == 520000  # 2,400.00 x 26 / 12 = 5,200.00


# -- 14.3 ---------------------------------------------------------------------------------


def test_usual_everyday():
    months = [periods.month_start(date(2026, 12, 13), back) for back in range(12, 0, -1)]
    middle = [500, 520, 540, 560, 580, 610, 630, 650, 670, 690, 710, 730]
    groceries = [
        spent(m.isoformat(), um.EVERYDAY, amount * D, True, "Maple Street Market", "Groceries")
        for m, amount in zip(months, middle, strict=True)
    ]
    # A weekly grocery delivery is recurring, so Scheduled: left out of the median.
    delivery = [
        spent(m.isoformat(), um.SCHEDULED, 9000, True, "Fresh Crate", "Groceries") for m in months
    ]
    rows = um.everyday_rows(groceries + delivery, months)
    assert len(rows) == 1
    assert um.usual_everyday(rows) == (62000, 62000)  # 610.00 and 630.00 are the middle two

    dining = [spent(months[0].isoformat(), um.EVERYDAY, 5000, False, "Blue Door Cafe", "Dining")]
    total, essential = um.usual_everyday(um.everyday_rows(groceries + dining, months))
    assert (total, essential) == (62000 + 0, 62000)  # one month of eleven empty: median 0


# -- 14.4 ---------------------------------------------------------------------------------


def test_one_time_set_aside():
    year = [spent("2026-06-10", um.ONE_TIME, 1022000, False)]
    assert um.set_aside(year, 12) == (85167, 0)  # 10,220.00 / 12 = 851.67

    three = [spent("2026-10-10", um.ONE_TIME, 120000, True)]
    assert um.set_aside(three, 3) == (40000, 40000)

    # Scheduled and Everyday spending is not set aside for.
    mixed = three + [spent("2026-10-11", um.EVERYDAY, 99900), spent("2026-10-12", um.SCHEDULED, 5)]
    assert um.set_aside(mixed, 3) == (40000, 40000)
    assert um.set_aside(mixed, 0) == (0, 0)


# -- 14.5 ---------------------------------------------------------------------------------


def test_unmatched_loan_payment():
    mortgage = LoanPayment("Home Loan", 165000, date(2027, 1, 1))

    # Paid from checking as spending: the recurring payment is the mortgage's.
    paid = bill("Bank A mortgage", recurring.MONTHLY, 1650, "2026-12-01", "2027-01-01", True)
    assert um.unmatched_loans([mortgage], [paid]) == []
    # Within 1%: 1,650.00 against 1,666.00 still matches; against 1,700.00 it does not.
    near = bill("Bank A mortgage", recurring.MONTHLY, 1666, "2026-12-01", "2027-01-01", True)
    assert um.unmatched_loans([mortgage], [near]) == []
    far = bill("Bank A mortgage", recurring.MONTHLY, 1700, "2026-12-01", "2027-01-01", True)
    assert len(um.unmatched_loans([mortgage], [far])) == 1

    # Counted as a transfer: nothing recurs near it, so a Scheduled Essential bill is added.
    added = um.unmatched_loans([mortgage], [])
    assert added == [
        Bill("Home Loan", recurring.MONTHLY, 165000, date(2027, 1, 1), date(2027, 1, 1), True)
    ]
    assert um.monthly_total(added) == (165000, 165000)

    # One recurring payment settles one loan only.
    other = LoanPayment("Car Loan", 165000, date(2027, 1, 9))
    assert [b.name for b in um.unmatched_loans([mortgage, other], [paid])] == ["Car Loan"]


# -- 14.6 ---------------------------------------------------------------------------------


def test_left_over():
    # Income 6,240.00 and spending 4,531.00 (scheduled 2,121.00, everyday 1,355.00,
    # one-time 1,055.00), with 6,000.00 put into Brokerage accounts over 12 months.
    put_in = um.to_investments(600000, 12)
    assert put_in == 50000
    usual = um.usual_month(
        624000, (212100, 150000), (135500, 100000), (105500, 0), put_in
    )
    assert usual.spending == 453100
    assert usual.left_over == 170900  # 1,709.00
    assert usual.left_over_percent == 27.4
    assert usual.to_investments == 50000
    assert usual.cash_growth == 120900  # 1,209.00
    assert usual.essential == 250000
    assert [(kind, ess) for kind, ess, _ in usual.parts] == [
        ("scheduled", True), ("everyday", True), ("one_time", True),
        ("scheduled", False), ("everyday", False), ("one_time", False),
    ]  # fmt: skip
    assert sum(amount for *_, amount in usual.parts) == usual.spending

    # Money taken out of Brokerage accounts is never a negative amount to investments.
    assert um.to_investments(-30000, 12) == 0
    # No income: no percent.
    assert um.usual_month(0, (0, 0), (0, 0), (0, 0), 0).left_over_percent is None


# -- 14.7 ---------------------------------------------------------------------------------


def test_cushion():
    assert um.cushion(2520200, 351100) == 7.2
    assert um.cushion(2520200, 0) is None


# -- 14.8 ---------------------------------------------------------------------------------


def test_cash_ahead():
    flow = Flow(everyday=135500, set_aside=85100, to_investments=50000)
    pay = bill("Kestrel Works", recurring.MONTHLY, 6240, "2026-12-01", "2027-01-01")
    rent = bill("Bank A mortgage", recurring.MONTHLY, 2121, "2026-12-05", "2027-01-05", True)

    # A month ahead: 6,240.00 in, 2,121.00 of bills, 1,355.00 + 851.00 + 500.00 taken.
    points = um.cash_ahead(date(2026, 12, 31), 1000000, [rent], [pay], flow, months=2)
    assert [p.on for p in points] == [date(2026, 12, 31), date(2026, 12, 31), date(2027, 1, 31)]
    assert points[2].cash_minor - points[1].cash_minor == 141300  # grows by 1,413.00

    # The rest of this month: 13 December, 18 of 31 days left; only what is due after today.
    pay_dec = bill("Kestrel Works", recurring.BIWEEKLY, 2400, "2026-12-11", "2026-12-25")
    rent_dec = bill("Bank A mortgage", recurring.MONTHLY, 2121, "2026-12-05", "2027-01-05", True)
    points = um.cash_ahead(date(2026, 12, 13), 1000000, [rent_dec], [pay_dec], flow, months=1)
    left = round(flow.total * 18 / 31)
    assert points[0] == um.Point(date(2026, 12, 13), 1000000)
    # The 25th is the only pay day after the 13th; the rent of the 5th is already gone.
    assert points[1].on == date(2026, 12, 31)
    assert points[1].cash_minor == 1000000 + 240000 - left

    # A bill less often than monthly is named at its month (home insurance, in March).
    insurance = bill("Home insurance", recurring.YEARLY, 1184, "2026-03-04", "2027-03-04", True)
    points = um.cash_ahead(date(2026, 12, 13), 1000000, [insurance, rent], [], flow)
    assert len(points) == 13
    named = [(p.on, p.bills) for p in points if p.bills]
    assert named == [(date(2027, 3, 31), [("Home insurance", 118400)])]
    # Monthly bills are not named on the line.
    assert all(("Bank A mortgage", 212100) not in p.bills for p in points)


# -- 14.9 ---------------------------------------------------------------------------------


def test_months_by_kind():
    today = date(2027, 3, 10)
    spending = [
        spent("2027-02-03", um.SCHEDULED, 212100),
        spent("2027-02-14", um.EVERYDAY, 40000),
        spent("2027-02-15", um.EVERYDAY, 25000),
        spent("2027-02-20", um.ONE_TIME, 90000),
        spent("2027-01-20", um.ONE_TIME, 7000),  # another month: not in February
    ]
    earned = [(date(2027, 2, 1), 624000), (date(2027, 1, 1), 1)]
    rent = bill("Bank A mortgage", recurring.MONTHLY, 2121, "2027-03-05", "2027-04-05", True)
    pay = bill("Kestrel Works", recurring.MONTHLY, 6240, "2027-03-01", "2027-04-01")
    flow = Flow(everyday=135500, set_aside=85100, to_investments=50000)

    rows = um.months_by_kind(
        spending, earned, [date(2027, 2, 1)], today, [rent], [pay], flow
    )
    february, march = rows[0], rows[1]
    assert (february.month, february.ahead) == (date(2027, 2, 1), False)
    assert (february.income, february.scheduled, february.everyday, february.one_time) == (
        624000, 212100, 65000, 90000,
    )  # fmt: skip
    # March is whole: its bill of the 5th, already gone by the 10th, is counted.
    assert (march.month, march.ahead) == (date(2027, 3, 1), True)
    assert (march.income, march.scheduled, march.everyday, march.one_time) == (
        624000, 212100, 135500, 85100,
    )  # fmt: skip
    # This month and the 5 after it.
    assert [r.month for r in rows[1:]][-1] == date(2027, 8, 1)
    assert len(rows) == 1 + 6 and all(r.ahead for r in rows[1:])


def test_one_time_costs_list():
    costs = [
        spent("2026-05-02", um.ONE_TIME, 120000, True, "Tall Pines Plumbing", "Maintenance"),
        spent("2026-06-02", um.ONE_TIME, 30000, False, "Eastgate Furniture", "Furniture"),
        spent("2026-06-09", um.ONE_TIME, 4000, False, "Corner Hardware", "Furniture"),
        spent("2026-07-09", um.ONE_TIME, 6500, False, "Hillside Cafe", None),
        spent("2026-07-11", um.EVERYDAY, 999999),
    ]
    rows = um.one_time_costs(costs)
    assert [(r.name, r.count, r.amount_minor) for r in rows] == [
        ("Tall Pines Plumbing", 1, 120000),
        ("Eastgate Furniture", 1, 30000),
        ("To sort", 1, 6500),
        ("Furniture", 1, 4000),
    ]
    assert rows[0].on == date(2026, 5, 2) and rows[2].on is None
    assert sum(r.amount_minor for r in rows) == 160500


# -- the whole answer from the demo -----------------------------------------------------------


@pytest.fixture
def shown(app, store):
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    return client


def _minor(answer: dict | None) -> int:
    assert answer is not None and answer["currency"] == "USD"
    assert isinstance(answer["minor"], int)
    return answer["minor"]


def test_monthly_answer_on_the_demo(shown):
    answer = shown.get("/api/projections/monthly").json()
    assert answer["today"] == "2026-12-13"
    assert answer["months_used"] == 12
    usual = answer["usual"]

    # Left over and cash growth follow from the figures beside them.
    assert _minor(usual["left_over"]) == _minor(usual["income"]) - _minor(usual["spending"])
    assert _minor(usual["cash_growth"]) == _minor(usual["left_over"]) - _minor(
        usual["to_investments"]
    )
    assert _minor(usual["to_investments"]) >= 0
    assert usual["left_over_percent"] is not None
    assert [(p["kind"], p["essential"]) for p in usual["parts"]] == [
        ("scheduled", True), ("everyday", True), ("one_time", True),
        ("scheduled", False), ("everyday", False), ("one_time", False),
    ]  # fmt: skip
    assert sum(_minor(p["amount"]) for p in usual["parts"]) == _minor(usual["spending"])
    assert sum(_minor(p["amount"]) for p in usual["parts"] if p["essential"]) == _minor(
        usual["essential"]
    )
    assert _minor(usual["income"]) > 0 and _minor(usual["spending"]) > 0

    # The set-aside is the one-time part of a usual month, and its list adds up to a year of it.
    one_time = sum(
        _minor(p["amount"]) for p in usual["parts"] if p["kind"] == "one_time"
    )
    assert _minor(answer["set_aside"]) == one_time
    twelve = _minor(answer["set_aside"]) * 12
    assert abs(_minor(answer["one_time"]["total"]) - twelve) <= 6
    assert _minor(answer["one_time"]["total"]) == sum(
        _minor(row["amount"]) for row in answer["one_time"]["rows"]
    )
    for row in answer["one_time"]["rows"]:
        assert set(row) == {"on", "name", "category", "essential", "count", "amount"}

    # The cushion is cash over the Essential part, in months.
    cushion = answer["cushion"]
    assert _minor(cushion["line"]) == 3 * _minor(usual["essential"])
    assert cushion["months"] == round(_minor(cushion["cash"]) / _minor(usual["essential"]), 1)

    # 12 whole months, then this one and 5 more.
    months = answer["months"]
    assert len(months) == 18
    assert [m["ahead"] for m in months] == [False] * 12 + [True] * 6
    assert months[0]["month"] == "2025-12" and months[12]["month"] == "2026-12"
    for month in months:
        for field in ("income", "scheduled", "everyday", "one_time"):
            _minor(month[field])

    # Cash today and 12 month ends, the first being this month's end.
    ahead = answer["cash_ahead"]
    assert len(ahead) == 13
    assert (ahead[0]["on"], ahead[1]["on"], ahead[12]["on"]) == (
        "2026-12-13", "2026-12-31", "2027-11-30"
    )  # fmt: skip
    assert _minor(ahead[0]["cash"]) == _minor(cushion["cash"])
    assert isinstance(answer["added_loans"], list)


def test_monthly_to_investments_leaves_out_retirement(store):
    """Only Brokerage accounts' money put in counts toward the usual month (14.6): the
    answer equals the Brokerage accounts' money put in over the 12 whole months, a month's
    share, and the demo also puts money into Retirement accounts."""
    from household.calculations import returns
    from household.investments import accounts as investment_accounts
    from household.investments import views as investment_views
    from household.projections import views as projection_views

    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    today = date(2026, 12, 13)
    with profile.read() as connection:
        rows = connection.execute(
            "SELECT id, reported_subtype, investment_type FROM accounts WHERE kind = 'investment'"
        ).fetchall()
    histories = investment_views.histories(profile, today)
    put_in = {investment_accounts.BROKERAGE: 0, investment_accounts.RETIREMENT: 0}
    for row in rows:
        kind = investment_accounts.type_of(row["reported_subtype"], row["investment_type"])
        series = returns.series(histories[row["id"]])
        put_in[kind] += returns.money_put_in(series, "2025-11-30", "2026-11-30")
    assert put_in[investment_accounts.RETIREMENT] > 0
    answer = projection_views.monthly(profile, today)
    expected = max(0, round(put_in[investment_accounts.BROKERAGE] / 12))
    assert answer["usual"]["to_investments"]["minor"] == expected