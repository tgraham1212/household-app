"""The answers for Projections › Monthly and Long term (docs/projections.md).

Each is worked out on request from what the open profile holds, and nothing is stored
(requirement 14.20). The answer shapes are design Decision 7 of change projections, the
same as `Monthly` and `LongTerm` in ui/src/api/client.ts.
"""

from __future__ import annotations

from datetime import date, timedelta

from household.calculations import categories, periods, recurring, returns
from household.calculations import usual_month as um
from household.calculations.vendors import vendor_key
from household.cashflow import views as cash_views
from household.connections.views import money
from household.investments import accounts as investment_accounts
from household.investments import views as investment_views
from household.projections import ProjectionProblem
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
            "SELECT accounts.name, next_payment_minor, next_payment_on FROM accounts"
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
        found.append(um.LoanPayment(row["name"], row["next_payment_minor"], on))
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


def _put_into_brokerage(profile: OpenProfile, today: date, months: list[date]) -> int:
    """Money put into Brokerage accounts less taken out (Calc 11) over the months used."""
    with profile.read() as connection:
        rows = connection.execute(
            "SELECT id, reported_subtype, investment_type FROM accounts WHERE kind = 'investment'"
        ).fetchall()
    brokerage = [
        row["id"]
        for row in rows
        if investment_accounts.type_of(row["reported_subtype"], row["investment_type"])
        == investment_accounts.BROKERAGE
    ]
    if not brokerage:
        return 0
    start = (months[0] - timedelta(days=1)).isoformat()
    end = um.month_end(months[-1]).isoformat()
    histories = investment_views.histories(profile, today)
    return sum(
        returns.money_put_in(returns.series(histories[account_id]), start, end)
        for account_id in brokerage
        if account_id in histories
    )


def monthly(profile: OpenProfile, today: date) -> dict:
    """GET /api/projections/monthly (Calc 18, requirements 14.1 to 14.9)."""
    held = cash_views._read(profile)
    flags = projection_settings.category_flags(profile)
    visits = cash_views._visits(held)
    # Calc 6: the recurring items going on now are projected; ended ones still make an old
    # payment Scheduled, so a cancelled subscription is not a one-time cost.
    now = recurring.find(visits, held.decisions, today)
    ever = recurring.find(visits, held.decisions, today, keep_ended=True)
    scheduled_keys = {i.key for i in ever.recurring if i.direction == "out"}
    bills_out, bills_in = _bills(held, now, flags)
    added = um.unmatched_loans(_loan_payments(profile, today), bills_out)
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
        invested = um.to_investments(_put_into_brokerage(profile, today, months), len(months))
        worked = um.usual_month(
            income, um.monthly_total(bills_out), everyday, aside, invested
        )
        usual = worked
        set_aside = aside[0]
        parts_flow = um.Flow(everyday[0], aside[0], invested)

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


def long_term(profile: OpenProfile, today: date) -> dict:
    """GET /api/projections/long-term (Calc 19). Built by piece C."""
    raise ProjectionProblem("not_built", "Projections › Long term is not built yet.")
