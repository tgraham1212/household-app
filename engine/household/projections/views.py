"""The answers for Projections › Monthly and Long term (docs/projections.md).

Each is worked out on request from what the open profile holds, and nothing is stored
(requirement 14.20). The answer shapes are design Decision 7 of change projections, the
same as `Monthly` and `LongTerm` in ui/src/api/client.ts.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from household.calculations import (
    cash_flow,
    categories,
    home_values,
    loans,
    periods,
    recurring,
)
from household.calculations import long_term as long_term_calc
from household.calculations import net_worth_history as nw
from household.cashflow import views as cash_views
from household.connections.views import money
from household.investments import accounts as investment_accounts
from household.investments import views as investment_views
from household.projections import ProjectionProblem
from household.projections import settings as projection_settings
from household.protection.opened import OpenProfile

CURRENCY = "USD"


def monthly(profile: OpenProfile, today: date) -> dict:
    """GET /api/projections/monthly (Calc 18). Built by piece B."""
    raise ProjectionProblem("not_built", "Projections › Monthly is not built yet.")


def _usual_month_read(
    profile: OpenProfile,
    today: date,
    loan_runs: dict[int, long_term_calc.LoanRun],
    loan_rows: dict[int, loans.Loan],
    histories: dict,
    types: dict[int, str],
) -> tuple[long_term_calc.Usual | None, int, int]:
    """STANDS IN until piece B's usual month (Calc 18, `calculations/usual_month.py`) is
    merged; the lead switches this to B's functions. It reads from the profile:

    - income: the recurring money in that counts as income, each a year ÷ 12 (Calc 6);
    - spending: the sum of every spending category's usual month (Calc 7), plus the next
      payment of each loan whose payment matches no recurring money out within 1% (14.5);
    - other spending: that spending less the payment of each loan carried on its schedule,
      which Calc 19 takes back as principal and interest plus escrow;
    - months used: the whole months of history, up to 12 (Calc 7);
    - money to investments and to Retirement: the money put into the accounts of each type
      over those months (Calc 11), ÷ their number, never below 0.

    Returns the usual month (None with no whole month), its income and its spending.
    """
    held = cash_views._read(profile)
    months = periods.whole_months(held.history_from, today)
    if not months:
        return None, 0, 0
    items = recurring.find(cash_views._visits(held), held.decisions, today).recurring
    a_month = Fraction(0)
    bills = []
    for item in items:
        newest = held.sorted_by_id[item.transaction_ids[-1]]
        counts = categories.counts_as(newest, -1 if item.direction == "out" else 1)
        if item.direction == "in" and counts == "income":
            a_month += Fraction(item.per_year_minor, 12)
        elif item.direction == "out":
            bills.append(item)
    income = round(a_month)
    usual, _ = cash_flow.usual_months(held.entries, held.history_from, today)
    spending = sum(usual.values())
    taken_back = 0
    for account_id, loan in loan_rows.items():
        payment = loan.next_payment_minor
        if not payment or payment <= 0:
            continue
        match = next((b for b in bills if 100 * abs(b.amount_minor - payment) <= payment), None)
        if match is not None:
            bills.remove(match)
            amount = match.amount_minor  # already inside the usual month
        else:
            amount = payment  # added to it
            spending += payment
        if loan_runs[account_id].scheduled:
            taken_back += amount
    first, end = months[0].isoformat(), periods.month_start(today).isoformat()
    put_in = {investment_accounts.BROKERAGE: 0, investment_accounts.RETIREMENT: 0}
    for account_id, history in histories.items():
        if account_id in types:
            put_in[types[account_id]] += sum(
                amount for on, amount in history.put_in.items() if first <= on < end
            )
    usual_month = long_term_calc.Usual(
        income_minor=income,
        other_spending_minor=max(0, spending - taken_back),
        to_investments_minor=max(
            0, long_term_calc.monthly_share(put_in[investment_accounts.BROKERAGE], len(months))
        ),
        to_retirement_minor=max(
            0, long_term_calc.monthly_share(put_in[investment_accounts.RETIREMENT], len(months))
        ),
    )
    return usual_month, income, spending


def long_term(profile: OpenProfile, today: date) -> dict:
    """GET /api/projections/long-term (Calc 19): net worth and each of its parts today and at
    the end of each of the next 20 years, expected, low and high, with today's dollars."""
    chosen = projection_settings.assumptions(profile)
    histories = investment_views.histories(profile, today)
    day = today.isoformat()
    with profile.read() as connection:
        accounts, properties = nw.load(connection, histories)
        types = {
            row["id"]: investment_accounts.type_of(row["reported_subtype"], row["investment_type"])
            for row in connection.execute(
                "SELECT id, reported_subtype, investment_type FROM accounts"
                " WHERE kind = 'investment'"
            )
        }
        primary = [
            row["loan_account_id"]
            for row in connection.execute(
                "SELECT loan_account_id FROM properties"
                " WHERE use = 'primary' AND loan_account_id IS NOT NULL ORDER BY id"
            )
        ]

    held = {"cash": 0, "brokerage": 0, "retirement": 0, "other": 0, "cards": 0}
    loan_runs: dict[int, long_term_calc.LoanRun] = {}
    loan_rows: dict[int, loans.Loan] = {}
    owed: dict[int, int] = {}
    for account in accounts:
        found = nw.part_of(account, day).minor
        if found is None:
            continue
        if account.kind == "loan":
            loan = account.loan or loans.Loan(None, None, None, None)
            loan_rows[account.id], owed[account.id] = loan, found
            loan_runs[account.id] = long_term_calc.loan_run(account.name, loan, found, today)
        elif account.kind == "credit_card":
            held["cards"] += found
        elif account.kind == "investment":
            held[types.get(account.id, investment_accounts.BROKERAGE)] += found
        elif account.kind in ("checking", "savings"):
            held["cash"] += found
        else:
            held["other"] += found
    homes = []
    for prop in properties:
        if prop.today_minor is None:
            continue
        growth = home_values.growth(prop.index)
        rates = None
        if growth is not None:
            rates = (growth["slowest"], growth["typical"], growth["fastest"])
        homes.append(long_term_calc.Home(prop.name, prop.today_minor, rates))

    usual, income, spending = _usual_month_read(
        profile, today, loan_runs, loan_rows, histories, types
    )
    inputs = long_term_calc.Inputs(
        long_term_calc.Start(
            held["cash"], held["brokerage"], held["retirement"], held["other"], held["cards"]
        ),
        usual,
        tuple(homes),
        tuple(loan_runs.values()),
    )
    projection = long_term_calc.project(inputs, chosen, today)

    def amount(minor: int) -> dict:
        return money(minor, CURRENCY)

    def shown(figures: dict) -> dict:
        return {name: amount(minor) for name, minor in figures.items()}

    # The mortgage: the loan of the primary residence, else the largest loan with a schedule.
    scheduled = [account_id for account_id, run in loan_runs.items() if run.scheduled]
    linked = next((account_id for account_id in primary if account_id in scheduled), None)
    if linked is None and scheduled:
        linked = max(scheduled, key=lambda account_id: owed[account_id])
    paid_off = None if linked is None else loans.paid_off(loan_rows[linked], owed[linked])
    return {
        "today": day,
        "assumptions": projection_settings.shown(chosen),
        "usual": None
        if usual is None
        else {"income": amount(income), "spending": amount(spending)},
        "contributions": {
            "investments": amount(12 * (usual.to_investments_minor if usual else 0)),
            "retirement": amount(12 * (usual.to_retirement_minor if usual else 0)),
        },
        "points": [
            {
                "years": point.years,
                "on": point.on,
                "net_worth": shown(point.net_worth),
                "parts": {name: shown(figures) for name, figures in point.parts.items()},
            }
            for point in projection.points
        ],
        "mortgage_paid_off": paid_off,
        "cash_below_zero": projection.cash_below_zero,
        "held": long_term_calc.held_parts(homes, list(loan_runs.values())),
        "zillow": any(home.growth is not None for home in homes),
    }
