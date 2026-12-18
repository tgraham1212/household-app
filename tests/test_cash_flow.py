"""Cash flow sums and the usual month (requirements 11.14 to 11.19; Calcs 7 and 8)."""

from datetime import date

import pytest
from household.calculations import cash_flow, periods
from household.cashflow import records
from protection_tools import PASSWORD

TODAY = date(2026, 12, 13)


@pytest.fixture
def choices(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        found = records.read_choices(connection)
    profile.close()
    return found


def _id(choices, name: str) -> int:
    (found,) = [c.id for c in choices.categories.values() if c.name == name]
    return found


def _row(id_, on, amount, category=None, description="SOME SHOP", account=1) -> dict:
    return {
        "id": id_,
        "posted_on": on,
        "amount_minor": amount,
        "description": description,
        "merchant": None,
        "category": None,
        "subcategory": None,
        "owner_category_id": category,
        "account_id": account,
        "import_id": None,
    }


def _monthly_spending(choices, name: str, amounts: list[int], first_month: date) -> list[dict]:
    """One transaction a month in a category, oldest month first."""
    rows = []
    for back, amount in enumerate(amounts):
        month = periods.month_start(first_month, -back)
        rows.append(_row(len(rows), month.replace(day=10).isoformat(), -amount, _id(choices, name)))
    return rows


def test_usual_month(choices):
    # Twelve months of history: December 2025 to November 2026.
    first = date(2025, 12, 1)
    dining = [42100, 39000, 51000, 42100, 30000, 45000, 42100, 38000, 60000, 41000, 44000, 40000]
    groceries = [63000] * 12
    coffee = [9500, 9000, 10000, 9500, 9500, 9200, 9800, 9500, 9400, 9600, 9500, 9300]
    rows = (
        _monthly_spending(choices, "Dining out", dining, first)
        + _monthly_spending(choices, "Groceries", groceries, first)
        + _monthly_spending(choices, "Fast food & coffee", coffee, first)
        # This month and 13 months ago are not in it.
        + [_row(900, "2026-12-02", -999999, _id(choices, "Dining out"))]
        + [_row(901, "2025-11-20", -999999, _id(choices, "Dining out"))]
    )
    for number, row in enumerate(rows):
        row["id"] = number
    items = cash_flow.entries(rows, choices)
    usual, months = cash_flow.usual_months(items, date(2025, 11, 20), TODAY)
    assert months == 12
    assert usual[_id(choices, "Dining out")] == 42100
    assert usual[_id(choices, "Groceries")] == 63000
    assert usual[_id(choices, "Fast food & coffee")] == 9500
    food = choices.categories[_id(choices, "Groceries")].group_id
    by_group = {}
    for category_id, amount in usual.items():
        group = choices.categories[category_id].group_id
        by_group[group] = by_group.get(group, 0) + amount
    assert by_group[food] == 114600

    # Short history: from 1 October 2026, two whole months, a median of two.
    short = _monthly_spending(choices, "Dining out", [40000, 43001], date(2026, 10, 1))
    usual, months = cash_flow.usual_months(
        cash_flow.entries(short, choices), date(2026, 10, 1), TODAY
    )
    assert (usual, months) == ({_id(choices, "Dining out"): 41500}, 2)  # 415.005 -> 415.00
    # History that begins part-way through October: October is not a whole month.
    usual, months = cash_flow.usual_months(
        cash_flow.entries(short, choices), date(2026, 10, 10), TODAY
    )
    assert (usual, months) == ({_id(choices, "Dining out"): 43001}, 1)
    # A month with no spending counts as 0.
    gap = _monthly_spending(choices, "Vet", [12000], date(2026, 11, 1))
    usual, _ = cash_flow.usual_months(cash_flow.entries(gap, choices), date(2026, 9, 1), TODAY)
    assert usual == {_id(choices, "Vet"): 0}  # median of 0, 0, 120.00

    # No whole month yet.
    assert cash_flow.usual_months([], date(2026, 12, 1), TODAY) == ({}, 0)
    assert cash_flow.usual_months([], None, TODAY) == ({}, 0)


def test_spending_by_day_and_group(choices):
    groceries, dining = _id(choices, "Groceries"), _id(choices, "Dining out")
    food = choices.categories[groceries].group_id
    assert choices.categories[dining].group_id == food
    rows = [
        _row(1, "2026-11-02", -4210, groceries),
        _row(2, "2026-11-02", -1500, dining),
        _row(3, "2026-11-02", 300, dining),  # a refund lowers the group's day
        _row(4, "2026-11-02", -700, None),  # to sort
        _row(5, "2026-11-03", -200000, _id(choices, "Card payments")),  # a transfer
        _row(6, "2026-11-03", 285000, _id(choices, "Paycheck")),
        _row(7, "2026-11-03", 412, _id(choices, "Interest")),
        _row(8, "2026-12-01", -999, groceries),  # another month
        _row(9, "2026-11-04", None, groceries),  # no amount
    ]
    items = cash_flow.entries(rows, choices)
    november = date(2026, 11, 1)
    by_day = cash_flow.spending_by_day_and_group(items, november)
    assert by_day[date(2026, 11, 2)] == {food: 5410, None: 700}
    assert by_day[date(2026, 11, 3)] == {}
    assert len(by_day) == 30
    assert sum(sum(day.values()) for day in by_day.values()) == sum(
        cash_flow.spending_by_day(items, november).values()
    )
    income = cash_flow.income_by_day(items, november)
    assert len(income) == 30
    assert income[date(2026, 11, 3)] == 285412
    assert income[date(2026, 11, 2)] == 0


def test_usual_to_day_is_even_and_ends_on_the_usual_month():
    found = cash_flow.usual_to_day(310000, 31)
    assert len(found) == 31
    assert found[12] == 130000  # day 13: 3,100.00 x 13 / 31
    assert found[-1] == 310000
    assert found[0] == 10000
    # Half a cent rounds away from zero, not to even: 1 x 1 / 2 and 1 x 3 / 2.
    assert cash_flow.usual_to_day(1, 2) == [1, 1]
    assert cash_flow.usual_to_day(3, 2) == [2, 3]
    assert cash_flow.usual_to_day(-3, 2) == [-2, -3]
    assert cash_flow.usual_to_day(0, 30) == [0] * 30


def _income_in(choices, amounts: list[int], first_month: date) -> list[dict]:
    rows = []
    for back, amount in enumerate(amounts):
        month = periods.month_start(first_month, -back)
        rows.append(_row(back, month.replace(day=1).isoformat(), amount, _id(choices, "Paycheck")))
    return rows


def test_usual_income_month(choices):
    # Twelve whole months, Dec 2025 to Nov 2026; the median is of the monthly totals.
    amounts = [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200]
    rows = _income_in(choices, [a * 100 for a in amounts], date(2025, 12, 1))
    rows.append(_row(50, "2026-12-02", 999999, _id(choices, "Paycheck")))  # this month: not in
    rows.append(_row(51, "2026-12-03", -5000, _id(choices, "Groceries")))  # spending: not in
    items = cash_flow.entries(rows, choices)
    assert cash_flow.usual_income_month(items, date(2025, 11, 1), TODAY) == (65000, 12)
    # Short history: two whole months, a median of two, to the cent (415.005 -> 415.00).
    short = _income_in(choices, [40000, 43001], date(2026, 10, 1))
    items = cash_flow.entries(short, choices)
    assert cash_flow.usual_income_month(items, date(2026, 10, 1), TODAY) == (41500, 2)
    # Two sources in one month are one figure; a month with none counts as 0.
    two = [
        _row(1, "2026-11-01", 5000, _id(choices, "Paycheck")),
        _row(2, "2026-11-05", 700, _id(choices, "Interest")),
    ]
    items = cash_flow.entries(two, choices)
    assert cash_flow.usual_income_month(items, date(2026, 9, 1), TODAY) == (0, 3)
    assert cash_flow.usual_income_month(items, date(2026, 10, 1), TODAY) == (2850, 2)
    # No whole month yet.
    assert cash_flow.usual_income_month(items, date(2026, 12, 1), TODAY) == (None, 0)
    assert cash_flow.usual_income_month([], None, TODAY) == (None, 0)


def test_sums_by_category_group_day_and_source(choices):
    card = _id(choices, "Card payments")
    rows = [
        _row(1, "2026-11-02", -4210, _id(choices, "Groceries")),
        _row(2, "2026-11-02", -1500, _id(choices, "Dining out")),
        _row(3, "2026-11-20", 500, _id(choices, "Dining out")),  # a refund
        _row(4, "2026-11-21", -200000, card),  # a transfer
        _row(5, "2026-11-01", 285000, _id(choices, "Paycheck"), "BRIGHTWATER DESIGN PAYROLL"),
        _row(6, "2026-11-30", 412, _id(choices, "Interest"), "RAINY DAY SAVINGS INTEREST"),
        _row(7, "2026-12-01", 285000, _id(choices, "Paycheck"), "BRIGHTWATER DESIGN PAYROLL"),
        _row(8, "2026-12-03", -999, None),  # to sort, money out
        _row(9, "2026-12-04", None, None),  # no amount
    ]
    items = cash_flow.entries(rows, choices)
    assert len(items) == 8
    months = [date(2026, 11, 1), date(2026, 12, 1)]

    by_category = cash_flow.spending_by_category_and_month(items, months)
    assert by_category[_id(choices, "Groceries")] == {months[0]: 4210, months[1]: 0}
    assert by_category[_id(choices, "Dining out")][months[0]] == 1000
    assert by_category[None] == {months[0]: 0, months[1]: 999}
    assert card not in by_category

    groups = cash_flow.by_group(by_category, choices)
    food = choices.categories[_id(choices, "Groceries")].group_id
    assert groups[food] == {months[0]: 5210, months[1]: 0}
    assert sum(groups[food].values()) == sum(
        sum(by_category[c].values())
        for c in by_category
        if c and choices.categories[c].group_id == food
    )

    assert cash_flow.spent(items, months[0], date(2026, 11, 30)) == 5210
    assert cash_flow.earned(items, months[0], date(2026, 11, 30)) == 285412

    days = cash_flow.spending_by_day(items, months[0])
    assert len(days) == 30
    assert (days[date(2026, 11, 2)], days[date(2026, 11, 21)]) == (5710, 0)
    assert sum(days.values()) == 5210

    income = cash_flow.income_by_source(items, months)
    assert income == {
        "Brightwater Design Payroll": {months[0]: 285000, months[1]: 285000},
        "Rainy Day Savings Interest": {months[0]: 412, months[1]: 0},
    }
