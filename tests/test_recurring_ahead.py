"""Recurring items ahead: due days over the next 12 months, what is due in the next 30 days,
and the bills by month (requirements 11.32 to 11.34, Calc 6). Written by the Recurring piece."""

from datetime import date, timedelta

from household.calculations import recurring
from household.calculations.recurring import Item, Visit
from household.cashflow import recurring_ahead as ahead

TODAY = date(2026, 12, 13)


def _item(
    vendor: str,
    rhythm: str,
    amount: int,
    last: date,
    next_on: date | None,
    direction: str = "out",
    days: tuple[int, int] | None = None,
) -> Item:
    return Item(
        vendor=vendor,
        key=vendor.casefold(),
        direction=direction,
        rhythm=rhythm,
        amount_minor=amount,
        approximate=False,
        last_on=last,
        next_on=next_on,
        visits=6,
        low_minor=amount,
        high_minor=amount,
        days=days,
    )


def _spending(item: Item) -> ahead.Row:
    return ahead.Row(item, "spending" if item.direction == "out" else "income")


def test_window_runs_from_tomorrow_to_the_end_of_the_12th_month():
    assert ahead.window(TODAY) == (date(2026, 12, 14), date(2027, 11, 30))
    assert ahead.window(date(2027, 1, 31)) == (date(2027, 2, 1), date(2027, 12, 31))


def test_monthly_bill_is_due_12_times():
    item = _item("Power", "monthly", 6500, date(2026, 11, 18), date(2026, 12, 18))
    days = ahead.due(item, TODAY)
    assert len(days) == 12
    assert (days[0], days[-1]) == (date(2026, 12, 18), date(2027, 11, 18))
    assert days == sorted(days)


def test_paycheck_twice_a_month_keeps_its_two_days():
    # Last seen 1 Dec, so the next date is the 15th; the 1st and 15th are the usual days.
    pay = _item(
        "Pay", "twice_monthly", 250000, date(2026, 12, 1), date(2026, 12, 15), "in", days=(1, 15)
    )
    days = ahead.due(pay, TODAY)
    assert len(days) == 23
    assert (days[0], days[-1]) == (date(2026, 12, 15), date(2027, 11, 15))
    # Seen last on the 15th, the old guess (last and next days) would be 15 and 1 as well;
    # the days found by the rhythm finder win when they differ.
    odd = _item("Pay", "twice_monthly", 1, date(2026, 12, 15), date(2027, 1, 2), days=(2, 16))
    assert [d.day for d in ahead.due(odd, TODAY)[:3]] == [16, 2, 16]


def test_found_item_keeps_the_two_days_of_a_twice_monthly_rhythm():
    dates = [date(2026, 10, 1), date(2026, 10, 15), date(2026, 11, 1), date(2026, 11, 14)]
    dates += [date(2026, 12, 1)]
    visits = [Visit(n, "Pay", on, 250000) for n, on in enumerate(dates)]
    found = recurring.find(visits, {}, TODAY)
    item = found.recurring[0]
    assert item.rhythm == "twice_monthly"
    assert item.days is not None and item.days[0] == 1
    assert item.days[1] in (14, 15)
    assert ahead.due(item, TODAY)[0] == item.next_on


def test_unknown_next_date_has_no_due_days():
    item = _item("Odd", "monthly", 100, date(2026, 11, 1), None)
    assert ahead.due(item, TODAY) == []


def test_a_weekly_item_is_due_every_7_days():
    item = _item("Market", "weekly", 4000, date(2026, 12, 12), date(2026, 12, 19))
    days = ahead.due(item, TODAY)
    assert days[:3] == [date(2026, 12, 19), date(2026, 12, 26), date(2027, 1, 2)]
    assert all(b - a == timedelta(days=7) for a, b in zip(days, days[1:], strict=False))
    assert days[-1] <= date(2027, 11, 30)


def test_due_soon_adds_the_bills_of_the_next_30_days():
    rows = [
        _spending(_item("Phone", "monthly", 6500, date(2026, 11, 18), date(2026, 12, 18))),
        _spending(_item("Mortgage", "monthly", 161247, date(2026, 12, 2), date(2027, 1, 2))),
        _spending(
            _item("Insurance", "every_three_months", 18600, date(2026, 10, 15), date(2027, 1, 15))
        ),
    ]
    soon = ahead.due_soon(rows, TODAY)
    assert soon == {"amount_minor": 167747, "count": 2, "through": date(2027, 1, 12)}


def test_due_soon_counts_every_payment_of_a_weekly_bill():
    rows = [_spending(_item("Market", "weekly", 1000, date(2026, 12, 12), date(2026, 12, 14)))]
    soon = ahead.due_soon(rows, TODAY)
    # 14 Dec, 21 Dec, 28 Dec, 4 Jan, 11 Jan: through 12 Jan is 5; the 30 days end on the 12th.
    assert (soon["count"], soon["amount_minor"]) == (5, 5000)


def test_money_in_and_transfers_are_left_out_of_the_bills():
    pay = _item("Pay", "monthly", 500000, date(2026, 12, 1), date(2027, 1, 1), "in")
    transfer = _item("To savings", "monthly", 30000, date(2026, 12, 5), date(2027, 1, 5))
    bill = _item("Phone", "monthly", 6500, date(2026, 12, 1), date(2027, 1, 1))
    rows = [
        ahead.Row(pay, "income"),
        ahead.Row(transfer, "not_counted"),
        ahead.Row(bill, "spending"),
    ]
    assert ahead.count_bills(rows) == 1
    assert ahead.due_soon(rows, TODAY)["amount_minor"] == 6500
    assert {m["bills_minor"] for m in ahead.months_ahead(rows, TODAY)} == {0, 6500}


def test_a_refund_counts_against_the_bills():
    refund = _item("Store", "monthly", 2000, date(2026, 12, 1), date(2027, 1, 1), "in")
    bill = _item("Phone", "monthly", 6500, date(2026, 12, 1), date(2027, 1, 1))
    rows = [ahead.Row(refund, "spending"), ahead.Row(bill, "spending")]
    assert ahead.months_ahead(rows, TODAY)[1]["bills_minor"] == 4500


def test_bills_by_month_show_the_quarterly_months():
    rows = [
        _spending(_item("Phone", "monthly", 6500, date(2026, 11, 18), date(2026, 12, 18))),
        _spending(
            _item("Insurance", "every_three_months", 18600, date(2026, 10, 15), date(2027, 1, 15))
        ),
    ]
    months = ahead.months_ahead(rows, TODAY)
    assert [m["month"] for m in months] == [
        "2026-12", "2027-01", "2027-02", "2027-03", "2027-04", "2027-05",
        "2027-06", "2027-07", "2027-08", "2027-09", "2027-10", "2027-11",
    ]  # fmt: skip
    big = {m["month"] for m in months if m["bills_minor"] == 25100}
    assert big == {"2027-01", "2027-04", "2027-07", "2027-10"}
    assert {m["bills_minor"] for m in months if m["month"] not in big} == {6500}


def test_this_months_bills_are_those_after_today():
    rows = [
        _spending(_item("Early", "monthly", 1000, date(2026, 11, 5), date(2026, 12, 5))),
        _spending(_item("Late", "monthly", 2000, date(2026, 11, 20), date(2026, 12, 20))),
    ]
    months = ahead.months_ahead(rows, TODAY)
    assert months[0] == {"month": "2026-12", "bills_minor": 2000}
    assert months[1]["bills_minor"] == 3000


def test_the_recurring_view_answers_with_due_days_and_bills(app, store, double):
    from conftest import enter
    from household import demo
    from protection_tools import sign_in

    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    answer = client.get("/api/cash-flow/recurring").json()
    items = [i for g in answer["groups"] for i in g["items"]]
    assert items and all(i["due"] == sorted(i["due"]) for i in items)
    assert all(i["due"] and "2026-12-13" < i["due"][0] for i in items if i["next_on"])
    assert answer["bills"] == sum(i["counts_as"] == "spending" for i in items)
    assert answer["due_soon"]["through"] == "2027-01-12"
    assert [m["month"] for m in answer["months_ahead"]][0] == "2026-12"
    assert len(answer["months_ahead"]) == 12
    soon = [
        i["amount"]["minor"] * sum(d <= "2027-01-12" for d in i["due"])
        for i in items
        if i["counts_as"] == "spending" and i["direction"] == "out"
    ]
    assert answer["due_soon"]["amount"]["minor"] == sum(soon)
