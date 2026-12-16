"""The answers for Projections › Monthly and Long term (docs/projections.md).

Each is worked out on request from what the open profile holds, and nothing is stored
(requirement 14.20). The answer shapes are design Decision 7 of change projections, the
same as `Monthly` and `LongTerm` in ui/src/api/client.ts.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from household.calculations import (
    categories,
    home_values,
    loans,
    periods,
    recurring,
    returns,
)
from household.calculations import long_term as long_term_calc
from household.calculations import net_worth_history as nw
from household.calculations import usual_month as um
from household.calculations.vendors import vendor_key
from household.cashflow import views as cash_views
from household.connections.views import money
from household.investments import accounts as investment_accounts
from household.investments import views as investment_views
from household.projections import settings as projection_settings
from household.protection.opened import OpenProfile

CURRENCY = "USD"


def _money(minor: int | None) -> dict | None:
    return money(minor, CURRENCY)


def _bills(held, found: recurring.Found, flags) -> tuple[list[um.Bill], list[um.Bill]]:
    """The recurring money out counted as spending and the recurring money in counted as
    income, each as a bill with the Essential setting of its newest transaction's category."""
    out, income = [], []
    for item in found.recurring:
        newest = held.sorted_by_id[item.transaction_ids[-1]]
        counts = categories.counts_as(newest, -1 if item.direction == "out" else 1)
        if item.next_on is None or item.rhythm is None:
            continue
        essential = bool(newest.category and flags[newest.category.id].essential)
        made = um.Bill(
            item.vendor, item.rhythm, item.amount_minor, item.last_on, item.next_on, essential
        )
        if item.direction == "out" and counts == "spending":
            out.append(made)
        elif item.direction == "in" and counts == "income":
            income.append(made)
    return out, income


def _loan_payments(profile: OpenProfile, today: date) -> list[um.LoanPayment]:
    """Each loan whose next payment is known (14.5). With no day given, the 1st of next month."""
    with profile.read() as connection:
        rows = connection.execute(
            "SELECT accounts.id, accounts.name, next_payment_minor, next_payment_on FROM accounts"
            " JOIN loan_details ON loan_details.account_id = accounts.id"
            " WHERE accounts.kind = 'loan' AND accounts.currency = ?"
            " AND next_payment_minor IS NOT NULL AND next_payment_minor > 0 ORDER BY accounts.id",
            (CURRENCY,),
        ).fetchall()
    found = []
    for row in rows:
        if row["next_payment_on"]:
            on = date.fromisoformat(row["next_payment_on"])
        else:
            on = periods.month_start(today, -1)
        found.append(um.LoanPayment(row["name"], row["next_payment_minor"], on, row["id"]))
    return found


def _cash(profile: OpenProfile) -> int:
    """The latest balances of the checking and savings accounts, added."""
    with profile.read() as connection:
        rows = connection.execute(
            "SELECT current_minor FROM balances JOIN accounts ON accounts.id = balances.account_id"
            " WHERE accounts.kind IN ('checking', 'savings') AND accounts.currency = ?"
            " AND current_minor IS NOT NULL AND on_date = ("
            "   SELECT MAX(on_date) FROM balances AS later"
            "   WHERE later.account_id = balances.account_id AND later.current_minor IS NOT NULL)",
            (CURRENCY,),
        ).fetchall()
    return sum(row["current_minor"] for row in rows)


def _put_into(
    profile: OpenProfile, today: date, months: list[date], kind: str, histories: dict | None
) -> int:
    """Money put into the investment accounts of one type, Brokerage or Retirement, less taken
    out (Calc 11), over the months used."""
    with profile.read() as connection:
        rows = connection.execute(
            "SELECT id, reported_subtype, investment_type FROM accounts WHERE kind = 'investment'"
        ).fetchall()
    chosen = [
        row["id"]
        for row in rows
        if investment_accounts.type_of(row["reported_subtype"], row["investment_type"]) == kind
    ]
    if not chosen:
        return 0
    start = (months[0] - timedelta(days=1)).isoformat()
    end = um.month_end(months[-1]).isoformat()
    if histories is None:
        histories = investment_views.histories(profile, today)
    return sum(
        returns.money_put_in(returns.series(histories[account_id]), start, end)
        for account_id in chosen
        if account_id in histories
    )


@dataclass(frozen=True)
class _Worked:
    """What Calc 18 works out from the profile, for Monthly and for Long term."""

    months: list[date]
    usual: um.Usual | None
    set_aside: int | None
    flow: um.Flow
    bills_out: list[um.Bill]
    bills_in: list[um.Bill]
    added: list[um.Bill]
    loans: list[tuple[um.LoanPayment, um.Bill | None]]
    spending: list[um.Spent]
    one_time: list[um.Spent]
    earned: list[tuple[date, int]]
    cash: int


def _worked(profile: OpenProfile, today: date, histories: dict | None = None) -> _Worked:
    """A usual month and what it rests on (Calc 18, requirements 14.1 to 14.7)."""
    held = cash_views._read(profile)
    flags = projection_settings.category_flags(profile)
    visits = cash_views._visits(held)
    # Calc 6: the recurring items going on now are projected; ended ones still make an old
    # payment Scheduled, so a cancelled subscription is not a one-time cost.
    now = recurring.find(visits, held.decisions, today)
    ever = recurring.find(visits, held.decisions, today, keep_ended=True)
    scheduled_keys = {i.key for i in ever.recurring if i.direction == "out"}
    bills_out, bills_in = _bills(held, now, flags)
    matched = um.match_loans(_loan_payments(profile, today), bills_out)
    added = [um.loan_bill(loan) for loan, bill in matched if bill is None]
    bills_out = bills_out + added

    months = periods.whole_months(held.history_from, today)
    wanted = set(months)
    spending: list[um.Spent] = []
    for entry in held.entries:
        if entry.counts_as != "spending":
            continue
        flag = flags.get(entry.category.id) if entry.category else None
        spending.append(
            um.Spent(
                entry.on,
                um.kind_of(vendor_key(entry.vendor), bool(flag and flag.everyday), scheduled_keys),
                bool(flag and flag.essential),
                entry.spent_minor,
                entry.vendor,
                entry.category.name if entry.category else None,
            )
        )
    used = [s for s in spending if periods.month_start(s.on) in wanted]
    one_time = [s for s in used if s.kind == um.ONE_TIME]
    earned = [(e.on, e.earned_minor) for e in held.entries if e.counts_as == "income"]
    cash = _cash(profile)

    usual = None
    parts_flow = um.Flow(0, 0, 0)
    set_aside = None
    if months:
        income, _ = um.monthly_total(bills_in)
        everyday = um.usual_everyday(um.everyday_rows(used, months))
        aside = um.set_aside(one_time, len(months))
        put_in = _put_into(profile, today, months, investment_accounts.BROKERAGE, histories)
        invested = um.to_investments(put_in, len(months))
        usual = um.usual_month(income, um.monthly_total(bills_out), everyday, aside, invested)
        set_aside = aside[0]
        parts_flow = um.Flow(everyday[0], aside[0], invested)
    return _Worked(
        months, usual, set_aside, parts_flow, bills_out, bills_in, added, matched,
        spending, one_time, earned, cash,
    )  # fmt: skip


def monthly(profile: OpenProfile, today: date) -> dict:
    """GET /api/projections/monthly (Calc 18, requirements 14.1 to 14.9)."""
    worked = _worked(profile, today)
    months, usual, set_aside = worked.months, worked.usual, worked.set_aside
    parts_flow = worked.flow
    bills_out, bills_in, added, cash = worked.bills_out, worked.bills_in, worked.added, worked.cash
    spending, one_time, earned = worked.spending, worked.one_time, worked.earned

    shown = None
    if usual is not None:
        shown = {
            "income": _money(usual.income),
            "spending": _money(usual.spending),
            "essential": _money(usual.essential),
            "left_over": _money(usual.left_over),
            "left_over_percent": usual.left_over_percent,
            "to_investments": _money(usual.to_investments),
            "cash_growth": _money(usual.cash_growth),
            "parts": [
                {"kind": kind, "essential": essential, "amount": _money(amount)}
                for kind, essential, amount in usual.parts
            ],
        }
    line = 3 * usual.essential if usual is not None else None
    rows, points, costs = [], [], []
    if usual is not None:
        rows = um.months_by_kind(spending, earned, months, today, bills_out, bills_in, parts_flow)
        points = um.cash_ahead(today, cash, bills_out, bills_in, parts_flow)
        costs = um.one_time_costs(one_time)
    return {
        "today": today.isoformat(),
        "months_used": len(months),
        "usual": shown,
        "set_aside": _money(set_aside),
        "cushion": {
            "cash": _money(cash),
            "months": um.cushion(cash, usual.essential) if usual is not None else None,
            "line": _money(line),
        },
        "months": [
            {
                "month": row.month.strftime("%Y-%m"),
                "ahead": row.ahead,
                "income": _money(row.income),
                "scheduled": _money(row.scheduled),
                "everyday": _money(row.everyday),
                "one_time": _money(row.one_time),
            }
            for row in rows
        ],
        "cash_ahead": [
            {
                "on": point.on.isoformat(),
                "cash": _money(point.cash_minor),
                "bills": [
                    {"name": name, "amount": _money(amount)} for name, amount in point.bills
                ],
            }
            for point in points
        ],
        "one_time": {
            "rows": [
                {
                    "on": row.on.isoformat() if row.on else None,
                    "name": row.name,
                    "category": row.category,
                    "essential": row.essential,
                    "count": row.count,
                    "amount": _money(row.amount_minor),
                }
                for row in costs
            ],
            "total": _money(sum(row.amount_minor for row in costs)),
        },
        "added_loans": [bill.name for bill in added],
    }


def _long_term_usual(
    profile: OpenProfile,
    today: date,
    loan_runs: dict[int, long_term_calc.LoanRun],
    histories: dict,
) -> tuple[long_term_calc.Usual | None, int, int]:
    """The usual month of Calc 18 as Calc 19 needs it: its income, its spending less the loan
    payments it holds for each loan carried on its schedule (the matched recurring item at its
    usual amount, or the payment added as a bill), which Calc 19 takes back as principal and
    interest plus escrow, and the money put into Brokerage and Retirement accounts a month.

    Returns the usual month (None with no whole month), its income and its spending.
    """
    worked = _worked(profile, today, histories)
    usual = worked.usual
    if usual is None:
        return None, 0, 0
    taken_back = 0
    for loan, bill in worked.loans:
        run = loan_runs.get(loan.account_id) if loan.account_id is not None else None
        if run is not None and run.scheduled:
            taken_back += bill.a_month_minor if bill is not None else loan.payment_minor
    put_in = _put_into(profile, today, worked.months, investment_accounts.RETIREMENT, histories)
    return (
        long_term_calc.Usual(
            income_minor=usual.income,
            other_spending_minor=max(0, usual.spending - taken_back),
            to_investments_minor=usual.to_investments,
            to_retirement_minor=um.to_investments(put_in, len(worked.months)),
        ),
        usual.income,
        usual.spending,
    )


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

    usual, income, spending = _long_term_usual(profile, today, loan_runs, histories)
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
