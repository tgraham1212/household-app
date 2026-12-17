"""Calc 19: the long term (docs/calculations.md, requirements 14.11 to 14.17).

Every part of net worth carried forward month by month for 20 years, in a low, an expected
and a high run, with each figure's value in today's dollars.

The steps work on plain figures (today's parts, a usual month, each loan's payments, each
home's growth, the assumptions), so they can be tried without a profile. Amounts are whole
minor units; rates are exact decimals in percent a year; each balance is rounded half to
even to the cent after each step, as in Calc 1.

Step `k` ends on the last day of the month `k` months after today's month. A "year" is 12
steps, so the answered points are today and every 12th step after it.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction
from typing import TYPE_CHECKING

from household.calculations import loans

if TYPE_CHECKING:
    from household.projections.settings import Assumptions

YEARS = 20
STEPS = YEARS * 12
RUNS = ("expected", "low", "high")
PARTS = ("cash", "investments", "retirement", "homes", "debts", "other")
_CENT = Decimal(1)
_PRECISION = 50


# -- the inputs ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Start:
    """Today's parts, in minor units: what is held (cash is checking and savings, other is
    every other account) and what the cards owe, as a positive figure."""

    cash: int
    brokerage: int
    retirement: int
    other: int
    cards: int


@dataclass(frozen=True)
class Usual:
    """A usual month, in minor units: income, spending other than loan payments, and the
    money put into Brokerage and into Retirement accounts."""

    income_minor: int
    other_spending_minor: int
    to_investments_minor: int
    to_retirement_minor: int


@dataclass(frozen=True)
class Home:
    """A property's value today and its area's slowest, typical and fastest growth, in percent
    a year; None when its area has no growth figures."""

    name: str
    value_minor: int
    growth: tuple[Decimal, Decimal, Decimal] | None


@dataclass(frozen=True)
class LoanRun:
    """A loan carried forward: what it owes at the end of each step (index 0 is today), what
    is paid in principal and interest in each step, and its escrow a month, which goes on
    after payoff. A loan without a schedule is held: `scheduled` is False."""

    name: str
    owed_by_step: tuple[int, ...]
    paid_by_step: tuple[int, ...]
    escrow_minor: int
    scheduled: bool


@dataclass(frozen=True)
class Inputs:
    start: Start
    usual: Usual | None  # None when no whole month of history gives a usual month
    homes: tuple[Home, ...]
    loans: tuple[LoanRun, ...]


# -- small figures -------------------------------------------------------------------------


def cents(value: Decimal) -> int:
    """Whole minor units, rounded half to even."""
    return int(value.quantize(_CENT, rounding=ROUND_HALF_EVEN))


def monthly_share(total_minor: int, months: int) -> int:
    """A total over some months, divided by their number, to the cent."""
    return round(Fraction(total_minor, months))


def month_end(today: date, steps: int) -> date:
    """The last day of the month `steps` months after the month of today."""
    month = today.year * 12 + today.month - 1 + steps
    year, number = month // 12, month % 12 + 1
    return date(year, number, calendar.monthrange(year, number)[1])


def _power(base: Decimal, exponent: Decimal | int) -> Decimal:
    with localcontext() as context:
        context.prec = _PRECISION
        return base**exponent


def monthly_return(yearly_percent: Decimal) -> Decimal:
    """m = (1 + R)^(1/12) − 1, for a yearly return of R percent."""
    with localcontext() as context:
        context.prec = _PRECISION
        return (1 + yearly_percent / 100) ** (Decimal(1) / 12) - 1


def _raised(amount_minor: int, yearly_percent: Decimal, years: int) -> int:
    """An amount raised by a yearly percent for each whole year passed, to the cent."""
    if years == 0 or yearly_percent == 0:
        return amount_minor
    return cents(Decimal(amount_minor) * _power(1 + yearly_percent / 100, years))


def home_value(today_minor: int, growth_percent: Decimal, steps: int) -> int:
    """today × (1 + g)^(steps ÷ 12), to the cent (requirement 14.12). The value is never
    compounded on a rounded one."""
    if steps % 12 == 0:
        factor = _power(1 + growth_percent / 100, steps // 12)
    else:
        factor = _power(1 + growth_percent / 100, Decimal(steps) / 12)
    return cents(Decimal(today_minor) * factor)


def todays_dollars(minor: int, inflation_percent: Decimal, steps: int) -> int:
    """figure ÷ (1 + inflation)^(steps ÷ 12), to the cent (requirement 14.16)."""
    if steps == 0:
        return minor
    factor = _power(1 + inflation_percent / 100, Decimal(steps) / 12)
    with localcontext() as context:
        context.prec = _PRECISION
        return cents(Decimal(minor) / factor)


# -- loans -----------------------------------------------------------------------------------


def _step_of(today: date, day: date) -> int:
    """The step a payment day falls in: months after today's month, the first step taking
    whatever is left of this month."""
    return max(1, (day.year - today.year) * 12 + day.month - today.month)


def loan_run(
    name: str, loan: loans.Loan, owed_minor: int, today: date, steps: int = STEPS
) -> LoanRun:
    """A loan on its schedule (Calc 15): each payment's interest is the balance times the
    monthly rate, to the cent, and the last payment clears the balance. With no schedule
    known the loan is held at what it owes and nothing is paid (requirements 14.13, 14.17)."""
    payment = loans.principal_and_interest(loan, owed_minor)
    rate = loans.monthly_rate(loan.rate)
    days = loans.payment_days(loan, owed_minor)
    if payment is None or rate is None or not days:
        return LoanRun(name, (owed_minor,) * (steps + 1), (0,) * (steps + 1), 0, False)
    owed, paid = [owed_minor] * (steps + 1), [0] * (steps + 1)
    balance = owed_minor
    for number, day in enumerate(days):
        step = _step_of(today, day)
        if step > steps:
            break
        interest = cents(Decimal(balance) * rate)
        principal = balance if number == len(days) - 1 else min(balance, payment - interest)
        balance -= principal
        paid[step] += principal + interest
        for later in range(step, steps + 1):
            owed[later] = balance
    escrow = loans.escrow(loan, payment) or 0
    return LoanRun(name, tuple(owed), tuple(paid), escrow, True)


# -- cash --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Flow:
    """One step's cash: the month's income and spending, the escrow and principal and interest
    taken, what goes to investments, the growth (what is left of the month) and the cash
    at the step's end."""

    income: int
    spending: int
    escrow: int
    loan_payments: int
    to_investments: int
    growth: int
    moved: int  # of the growth, sent to Brokerage rather than kept (the left-over choice)
    cash: int


def cash_flows(inputs: Inputs, chosen: Assumptions, steps: int = STEPS) -> list[Flow]:
    """Cash carried forward month by month (requirement 14.14), index 0 being today. Income is
    raised by the raise, and other spending and each loan's escrow by inflation, for each whole
    year passed; principal and interest are fixed until payoff. With no usual month, cash is
    held."""
    flows = [Flow(0, 0, 0, 0, 0, 0, 0, inputs.start.cash)]
    usual = inputs.usual
    cash = inputs.start.cash
    for step in range(1, steps + 1):
        if usual is None:
            flows.append(Flow(0, 0, 0, 0, 0, 0, 0, cash))
            continue
        years = (step - 1) // 12
        income = _raised(usual.income_minor, chosen.raise_, years)
        spending = _raised(usual.other_spending_minor, chosen.inflation, years)
        escrow = sum(_raised(loan.escrow_minor, chosen.inflation, years) for loan in inputs.loans)
        payments = sum(loan.paid_by_step[step] for loan in inputs.loans)
        invested = usual.to_investments_minor
        growth = income - spending - escrow - payments - invested
        moved = max(growth, 0) if chosen.left_over == "investments" else 0
        cash += growth - moved
        flows.append(Flow(income, spending, escrow, payments, invested, growth, moved, cash))
    return flows


# -- the three runs ------------------------------------------------------------------------


@dataclass(frozen=True)
class Point:
    years: int
    on: str  # the month end the point stands for, YYYY-MM-DD
    net_worth: dict  # run -> minor units, and "today_dollars"
    parts: dict  # part -> {run -> minor units, "today_dollars"}


@dataclass(frozen=True)
class Projection:
    points: list[Point]
    cash_below_zero: int | None  # the first year with cash below 0, counted from today


_RETURN = {"expected": "return_expected", "low": "return_low", "high": "return_high"}
_GROWTH = {"expected": 1, "low": 0, "high": 2}  # typical, slowest, fastest


def _invested(
    today_minor: int, yearly_percent: Decimal, each_month: list[int], steps: int
) -> list[int]:
    """A total grown each month at (1 + R)^(1/12) − 1, with `each_month[k]` added at step k."""
    m = monthly_return(yearly_percent)
    held, found = today_minor, [today_minor]
    for step in range(1, steps + 1):
        held = cents(Decimal(held) * (1 + m)) + each_month[step]
        found.append(held)
    return found


def _run(inputs: Inputs, chosen: Assumptions, flows: list[Flow], run: str, steps: int) -> dict:
    """Each part's figure at every step of one run."""
    usual = inputs.usual
    start = inputs.start
    to_retirement = [0] + [usual.to_retirement_minor if usual else 0] * steps
    to_brokerage = [0] + [flow.to_investments + flow.moved for flow in flows[1:]]
    rate = getattr(chosen, _RETURN[run])
    homes = [0] * (steps + 1)
    for home in inputs.homes:
        for step in range(steps + 1):
            if home.growth is None:
                homes[step] += home.value_minor
            else:
                homes[step] += home_value(home.value_minor, home.growth[_GROWTH[run]], step)
    cards = start.cards
    return {
        "cash": [flow.cash for flow in flows],
        "investments": _invested(start.brokerage, rate, to_brokerage, steps),
        "retirement": _invested(start.retirement, rate, to_retirement, steps),
        "homes": homes,
        "debts": [
            -(cards + sum(loan.owed_by_step[step] for loan in inputs.loans))
            for step in range(steps + 1)
        ],  # fmt: skip
        "other": [start.other] * (steps + 1),
    }


def project(inputs: Inputs, chosen: Assumptions, today: date, steps: int = STEPS) -> Projection:
    """Net worth and each of its parts today and at every year after, expected, low and high,
    each with its value in today's dollars (requirements 14.11 to 14.16). Income and spending
    are the same in all three runs."""
    flows = cash_flows(inputs, chosen, steps)
    runs = {run: _run(inputs, chosen, flows, run, steps) for run in RUNS}
    points = []
    for years in range(steps // 12 + 1):
        step = 12 * years

        def projected(figures: dict[str, int], step=step) -> dict:
            return {
                **figures,
                "today_dollars": todays_dollars(figures["expected"], chosen.inflation, step),
            }

        parts = {part: projected({run: runs[run][part][step] for run in RUNS}) for part in PARTS}
        net = projected({run: sum(runs[run][part][step] for part in PARTS) for run in RUNS})
        points.append(Point(years, month_end(today, step).isoformat(), net, parts))
    below = next((p.years for p in points if p.parts["cash"]["expected"] < 0), None)
    return Projection(points, below)


def held_parts(homes: list[Home], loan_runs: list[LoanRun]) -> list[dict]:
    """The properties without growth figures and the loans without a schedule, which are held
    at their latest value and named (requirement 14.17)."""
    found = [{"name": home.name, "why": "no_growth"} for home in homes if home.growth is None]
    found += [{"name": loan.name, "why": "no_schedule"} for loan in loan_runs if not loan.scheduled]
    return found
