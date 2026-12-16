"""The long term (requirements 14.11 to 14.17; Calc 19 in docs/calculations.md).

The steps are tried on plain figures, so no profile is needed; the last test asks the
request on the demo profile, which holds invented figures only.
"""

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from conftest import enter
from household import demo
from household.calculations import loans
from household.calculations import long_term as lt
from household.projections.settings import DEFAULTS
from protection_tools import sign_in

TODAY = date(2026, 12, 16)
NO_USUAL = lt.Usual(0, 0, 0, 0)


def _start(**parts):
    return lt.Start(**{"cash": 0, "brokerage": 0, "retirement": 0, "other": 0, "cards": 0, **parts})


def _inputs(start=None, usual=NO_USUAL, homes=(), loan_runs=()):
    return lt.Inputs(start or _start(), usual, tuple(homes), tuple(loan_runs))


def _point(projection, years):
    return projection.points[years]


def _expected(projection, years, part):
    return _point(projection, years).parts[part]["expected"]


def test_investments_grow():
    # Growth alone: 100,000.00 at 7.5% a year is 107,500.00 in 12 months, to within 1.00.
    grown = lt.project(_inputs(_start(brokerage=10_000_000)), DEFAULTS, TODAY)
    assert abs(_expected(grown, 1, "investments") - 10_750_000) <= 100

    # With contributions: 7,000.00 put into Retirement over 12 months is 583.33 a month.
    assert lt.monthly_share(700_000, 12) == 58_333
    plain = lt.project(_inputs(), replace(DEFAULTS, return_expected=Decimal(0)), TODAY)
    saved = lt.project(
        _inputs(usual=lt.Usual(0, 0, 0, 58_333)),
        replace(DEFAULTS, return_expected=Decimal(0)),
        TODAY,
    )
    assert _expected(plain, 1, "retirement") == 0
    assert _expected(saved, 1, "retirement") == 12 * 58_333
    assert _expected(saved, 20, "retirement") == 240 * 58_333

    # Left over goes to investments: each month's cash growth above 0 goes to Brokerage.
    usual = lt.Usual(income_minor=600_000, other_spending_minor=400_000, to_investments_minor=0,
                     to_retirement_minor=0)  # fmt: skip
    zero = Decimal(0)
    no_return = replace(DEFAULTS, return_expected=zero, return_low=zero, return_high=zero,
                        raise_=zero, inflation=zero)  # fmt: skip
    kept = lt.project(_inputs(usual=usual), no_return, TODAY)
    sent = lt.project(_inputs(usual=usual), replace(no_return, left_over="investments"), TODAY)
    assert _expected(kept, 1, "cash") == 12 * 200_000
    assert _expected(kept, 1, "investments") == 0
    assert _expected(sent, 1, "cash") == 0
    assert _expected(sent, 1, "investments") == 12 * 200_000


def test_the_example_in_the_calculations_document():
    # docs/calculations.md, Calc 19: 10,000.00 at 7.5% with 100.00 put in each month.
    usual = lt.Usual(0, 0, 10_000, 0)  # taken from cash, which starts with enough
    run = lt.project(_inputs(_start(brokerage=1_000_000, cash=10_000_000), usual), DEFAULTS, TODAY)
    five = _point(run, 5).parts["investments"]
    assert (five["expected"], five["today_dollars"]) == (2_156_282, 1_905_839)


def test_growth_below_zero_stays_in_cash_when_left_over_goes_to_investments():
    usual = lt.Usual(300_000, 400_000, 0, 0)
    no_return = replace(DEFAULTS, return_expected=Decimal(0), raise_=Decimal(0),
                        inflation=Decimal(0), left_over="investments")  # fmt: skip
    run = lt.project(_inputs(_start(cash=2_000_000), usual=usual), no_return, TODAY)
    assert _expected(run, 1, "cash") == 2_000_000 - 12 * 100_000
    assert _expected(run, 1, "investments") == 0


def test_homes_grow():
    # 420,000.00 at 1.0% a year is 441,424.22 in 5 years.
    home = lt.Home("Home", 42_000_000, (Decimal("0.5"), Decimal("1.0"), Decimal("1.5")))
    run = lt.project(_inputs(homes=[home]), DEFAULTS, TODAY)
    assert _expected(run, 5, "homes") == 44_142_422
    assert _expected(run, 0, "homes") == 42_000_000
    # The slowest and fastest growth bound it, and a step is not compounded on a rounded value.
    assert _point(run, 5).parts["homes"]["low"] < 44_142_422 < _point(run, 5).parts["homes"]["high"]
    assert lt.home_value(42_000_000, Decimal("1.0"), 60) == 44_142_422


def test_loans_and_cards():
    # A loan of 1,000.00 at 0% with its payments of 100.00 is on its schedule at each month
    # end until it is paid off, and 0.00 after.
    loan = loans.Loan("0", 10_000, "2027-01-02", "2027-10-02", None, None)
    run = lt.loan_run("Loan", loan, 100_000, TODAY)
    assert run.scheduled and run.escrow_minor == 0
    assert run.owed_by_step[0] == 100_000
    assert run.owed_by_step[1:10] == tuple(100_000 - 10_000 * n for n in range(1, 10))
    assert run.owed_by_step[10] == 0 and run.owed_by_step[11] == 0 and run.owed_by_step[240] == 0
    assert run.paid_by_step[1] == 10_000 and run.paid_by_step[10] == 10_000
    assert run.paid_by_step[11] == 0

    # A card owing 1,864.00 owes it at every point ahead.
    ahead = lt.project(_inputs(_start(cards=186_400), loan_runs=[run]), DEFAULTS, TODAY)
    for years in range(21):
        card_and_loan = -186_400 - (run.owed_by_step[12 * years])
        assert _expected(ahead, years, "debts") == card_and_loan

    # A loan with no schedule is held at what it owes, and named.
    held = lt.loan_run("Odd", loans.Loan(None, None, None, None), 250_000, TODAY)
    assert not held.scheduled and set(held.owed_by_step) == {250_000}
    assert set(held.paid_by_step) == {0}


def test_loan_schedule_matches_calc_15():
    # The month-end balances follow Calc 15's schedule: the principal paid in the schedule's
    # years adds up to what is owed, and the last month is the one it names.
    loan = loans.Loan("3.625", 150_000, "2027-01-02", "2042-11-02", None, None)
    owed = 20_000_000
    run = lt.loan_run("Mortgage", loan, owed, TODAY)
    schedule = loans.schedule(loan, owed)
    paid = run.owed_by_step[0] - run.owed_by_step[-1]
    assert paid == sum(year["principal_minor"] for year in schedule) == owed
    assert loans.paid_off(loan, owed) == "2042-11"
    zero_at = next(step for step, left in enumerate(run.owed_by_step) if left == 0)
    assert lt.month_end(TODAY, zero_at) == date(2042, 11, 30)
    assert run.paid_by_step[zero_at] > 0 and run.paid_by_step[zero_at + 1] == 0


def test_cash_carried_forward():
    # The second year: income 6,000.00 and other spending 4,000.00 a month, raises of 3.5%
    # and inflation of 2.5%. From month 13 to 24 income is 6,210.00 and spending 4,100.00.
    usual = lt.Usual(600_000, 400_000, 0, 0)
    flows = lt.cash_flows(_inputs(usual=usual), DEFAULTS, 24)
    assert (flows[1].income, flows[1].spending) == (600_000, 400_000)
    assert (flows[12].income, flows[12].spending) == (600_000, 400_000)
    assert (flows[13].income, flows[13].spending) == (621_000, 410_000)
    assert (flows[24].income, flows[24].spending) == (621_000, 410_000)

    # The mortgage is paid off: its principal and interest of 1,251.36 stop, and its escrow
    # of 398.64, raised by inflation, goes on.
    mortgage = lt.LoanRun(
        "Mortgage",
        owed_by_step=tuple(max(0, 100_000 - 1_000 * k) for k in range(25)),
        paid_by_step=(0, *([125_136] * 18), *([0] * 6)),
        escrow_minor=39_864,
        scheduled=True,
    )
    flows = lt.cash_flows(_inputs(usual=usual, loan_runs=[mortgage]), DEFAULTS, 24)
    assert flows[18].loan_payments == 125_136
    assert flows[19].loan_payments == 0
    assert flows[12].escrow == 39_864
    assert flows[13].escrow == 40_861  # 398.64 x 1.025, to the cent
    assert flows[24].escrow == 40_861
    # Cash is the sum of every month's income less spending, escrow, payments and to investments.
    cash = [flow.cash for flow in flows[1:]]
    first = 600_000 - 400_000 - 39_864 - 125_136
    assert cash[0] == first
    assert flows[19].growth == 621_000 - 410_000 - 40_861

    # Cash runs out: it is shown below 0.00, and the first year it does is named.
    drain = lt.Usual(300_000, 400_000, 0, 0)
    flat = replace(DEFAULTS, raise_=Decimal(0), inflation=Decimal(0))
    run = lt.project(_inputs(_start(cash=1_500_000), usual=drain), flat, TODAY)
    assert _expected(run, 1, "cash") == 1_500_000 - 1_200_000
    assert _expected(run, 2, "cash") < 0
    assert run.cash_below_zero == 2
    healthy = lt.project(_inputs(_start(cash=1_500_000), usual=NO_USUAL), flat, TODAY)
    assert healthy.cash_below_zero is None


def test_money_to_investments_comes_out_of_cash_but_retirement_does_not():
    usual = lt.Usual(600_000, 400_000, to_investments_minor=50_000, to_retirement_minor=60_000)
    flat = replace(DEFAULTS, raise_=Decimal(0), inflation=Decimal(0), return_expected=Decimal(0))
    run = lt.project(_inputs(usual=usual), flat, TODAY)
    assert _expected(run, 1, "cash") == 12 * (200_000 - 50_000)
    assert _expected(run, 1, "investments") == 12 * 50_000
    assert _expected(run, 1, "retirement") == 12 * 60_000


def test_low_and_high():
    start = _start(brokerage=10_000_000, retirement=20_000_000, cash=1_000_000)
    home = lt.Home("Home", 42_000_000, (Decimal("0.5"), Decimal("1.0"), Decimal("1.5")))
    usual = lt.Usual(600_000, 400_000, 50_000, 60_000)
    run = lt.project(_inputs(start, usual, [home]), DEFAULTS, TODAY)
    for years in range(21):
        net = _point(run, years).net_worth
        assert net["low"] <= net["expected"] <= net["high"], years
    last = _point(run, 20)
    assert last.net_worth["low"] < last.net_worth["expected"] < last.net_worth["high"]
    # Income and spending are the same in all three: cash, debts and other do not differ.
    for part in ("cash", "debts", "other"):
        values = last.parts[part]
        assert values["low"] == values["expected"] == values["high"]
    # Today is the same in every run.
    first = _point(run, 0).net_worth
    assert first["low"] == first["expected"] == first["high"]
    # The low run uses the low return and the slowest growth.
    low_only = lt.project(
        _inputs(_start(brokerage=10_000_000)), replace(DEFAULTS, return_low=Decimal("4.5")), TODAY
    )
    assert abs(_point(low_only, 1).parts["investments"]["low"] - 10_450_000) <= 100


def test_todays_dollars():
    # 1,000,000.00 in 10 years with inflation of 2.5% is 781,198.40 in today's dollars.
    assert lt.todays_dollars(100_000_000, Decimal("2.5"), 120) == 78_119_840
    assert lt.todays_dollars(100_000_000, Decimal("2.5"), 0) == 100_000_000
    run = lt.project(_inputs(_start(other=100_000_000)), DEFAULTS, TODAY)
    ten = _point(run, 10)
    assert ten.net_worth["expected"] == 100_000_000
    assert ten.net_worth["today_dollars"] == 78_119_840
    assert ten.parts["other"]["today_dollars"] == 78_119_840
    assert _point(run, 0).net_worth["today_dollars"] == 100_000_000


def test_parts_held_level():
    # A home without growth figures is held at today's value, in all three runs.
    cabin = lt.Home("Cabin", 25_000_000, None)
    run = lt.project(_inputs(homes=[cabin]), DEFAULTS, TODAY)
    for years in range(21):
        assert _point(run, years).parts["homes"] == {
            "expected": 25_000_000,
            "low": 25_000_000,
            "high": 25_000_000,
            "today_dollars": lt.todays_dollars(25_000_000, Decimal("2.5"), 12 * years),
        }
    assert lt.held_parts([cabin], []) == [{"name": "Cabin", "why": "no_growth"}]
    odd = lt.loan_run("Odd Loan", loans.Loan(None, None, None, None), 1_000, TODAY)
    assert lt.held_parts([cabin], [odd]) == [
        {"name": "Cabin", "why": "no_growth"},
        {"name": "Odd Loan", "why": "no_schedule"},
    ]


def test_points_are_today_and_every_year():
    run = lt.project(_inputs(), DEFAULTS, TODAY)
    assert [point.years for point in run.points] == list(range(21))
    assert [point.on for point in run.points][:3] == ["2026-12-31", "2027-12-31", "2028-12-31"]
    assert lt.month_end(TODAY, 1) == date(2027, 1, 31)
    assert lt.month_end(date(2026, 12, 16), 2) == date(2027, 2, 28)


def test_the_request_answers_the_long_term_shape(app, store):
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    answer = client.get("/api/projections/long-term").json()

    assert answer["today"] == "2026-12-13"
    assert answer["assumptions"] == {
        "return_low": "4.5",
        "return_expected": "7.5",
        "return_high": "9.5",
        "raise": "3.5",
        "inflation": "2.5",
        "left_over": "cash",
    }
    assert len(answer["points"]) == 21
    assert [point["years"] for point in answer["points"]] == list(range(21))
    assert answer["points"][0]["on"] == "2026-12-31"
    parts = {"cash", "investments", "retirement", "homes", "debts", "other"}
    for point in answer["points"]:
        assert set(point["parts"]) == parts
        for projected in [point["net_worth"], *point["parts"].values()]:
            assert set(projected) == {"expected", "low", "high", "today_dollars"}
            assert all(value["currency"] == "USD" for value in projected.values())
        net = point["net_worth"]
        assert net["low"]["minor"] <= net["expected"]["minor"] <= net["high"]["minor"]
        assert point["net_worth"]["expected"]["minor"] == sum(
            projected["expected"]["minor"] for projected in point["parts"].values()
        )
    assert answer["points"][0]["net_worth"]["expected"] == answer["points"][0]["net_worth"]["low"]

    # Today's net worth is the figure the Assets view gives, less nothing and plus nothing.
    worth = client.get("/api/assets/net-worth").json()["net_worth"]
    assert answer["points"][0]["net_worth"]["expected"] == worth

    assert answer["usual"] is not None and answer["usual"]["income"]["minor"] > 0
    assert set(answer["contributions"]) == {"investments", "retirement"}
    assert answer["mortgage_paid_off"] == "2050-06"
    assert answer["cash_below_zero"] is None or 0 <= answer["cash_below_zero"] <= 20
    assert isinstance(answer["held"], list) and isinstance(answer["zillow"], bool)
    for held in answer["held"]:
        assert held["why"] in ("no_schedule", "no_growth")


@pytest.mark.parametrize("years", [0, 5, 20])
def test_nothing_is_stored(app, store, years):
    # Asking twice gives the same answer: nothing is kept between requests.
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    first = client.get("/api/projections/long-term").json()
    second = client.get("/api/projections/long-term").json()
    assert first["points"][years] == second["points"][years]
