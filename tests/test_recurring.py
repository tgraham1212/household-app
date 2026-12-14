"""Recurring items (requirements 11.10 to 11.13; Calc 6 in docs/calculations.md)."""

from datetime import date, timedelta

from household.calculations import recurring
from household.calculations.recurring import Visit

TODAY = date(2026, 12, 13)


def _visits(vendor: str, dates: list[date], amounts: list[int] | int) -> list[Visit]:
    if isinstance(amounts, int):
        amounts = [amounts] * len(dates)
    return [
        Visit(id=hash((vendor, on)) % 100000, vendor=vendor, on=on, amount_minor=-amount)
        for on, amount in zip(dates, amounts, strict=True)
    ]


def _monthly(day: int, months: int, last: date = TODAY) -> list[date]:
    """`months` dates on `day`, the last one in the month of `last`."""
    newest = recurring.add_months(last.replace(day=1), 0).replace(day=day)
    return [recurring.add_months(newest, -back) for back in reversed(range(months))]


def _every(days: int, count: int, last: date) -> list[date]:
    return [last - timedelta(days=days * back) for back in reversed(range(count))]


def _only(found: recurring.Found, vendor: str) -> recurring.Item | None:
    items = [item for item in found.recurring if item.vendor == vendor]
    assert len(items) <= 1
    return items[0] if items else None


def test_steady_vendor_is_recurring():
    # A monthly subscription.
    found = recurring.find(_visits("Streamline TV", _monthly(3, 6), 1799), {}, TODAY)
    item = _only(found, "Streamline TV")
    assert (item.rhythm, item.amount_minor, item.approximate) == ("monthly", 1799, False)
    assert (item.direction, item.visits, item.per_year_minor) == ("out", 6, 1799 * 12)

    # Seen twice.
    found = recurring.find(_visits("Streamline TV", _monthly(3, 2), 1799), {}, TODAY)
    assert found.recurring == [] and found.to_sort == []

    # A yearly bill.
    yearly = [date(2025, 3, 14), date(2026, 3, 14)]
    found = recurring.find(_visits("Ridgeway Home Insurance", yearly, 118400), {}, TODAY)
    item = _only(found, "Ridgeway Home Insurance")
    assert (item.rhythm, item.amount_minor, item.approximate) == ("yearly", 118400, False)
    assert item.next_on == date(2027, 3, 14)

    # The recognised rhythms, one case each, at the edges of their windows.
    cases = {
        "weekly": [date(2026, 11, 1) + timedelta(days=d) for d in (0, 6, 14, 21, 29, 35)],
        "every_two_weeks": [date(2026, 9, 4) + timedelta(days=d) for d in (0, 13, 28, 42, 57)],
        "twice_monthly": [
            date(2026, 10, 1), date(2026, 10, 15), date(2026, 11, 2), date(2026, 11, 14),
            date(2026, 12, 1),
        ],
        "monthly": [date(2026, 8, 30), date(2026, 9, 29), date(2026, 10, 30),
                    date(2026, 11, 26), date(2026, 12, 29)],
        "every_three_months": [date(2026, 3, 10), date(2026, 6, 4), date(2026, 9, 9),
                               date(2026, 12, 10)],
        "yearly": [date(2024, 12, 1), date(2025, 12, 11), date(2026, 12, 1)],
    }  # fmt: skip
    for rhythm, dates in cases.items():
        assert recurring.find_rhythm(dates)[0] == rhythm, rhythm
        found = recurring.find(_visits(rhythm, dates, 5000), {}, dates[-1])
        assert _only(found, rhythm).rhythm == rhythm
    # Just outside: 9-day gaps, and 34-day gaps, fit nothing.
    assert recurring.find_rhythm(_every(9, 6, TODAY))[0] is None
    assert recurring.find_rhythm(_every(34, 5, TODAY))[0] is None
    # 1 gap in 5 that does not fit is allowed; 2 are not.
    assert recurring.find_rhythm(_every(7, 5, TODAY) + [TODAY + timedelta(days=20)])[0] == (
        "weekly"
    )
    odd = [date(2026, 11, 1), date(2026, 11, 8), date(2026, 11, 20), date(2026, 11, 27),
           date(2026, 12, 9), date(2026, 12, 13)]  # fmt: skip
    assert recurring.find_rhythm(odd)[0] is None

    # Every two weeks is tried before twice a month: 1 and 15 February and 1 and 15 March
    # 2026 are 14 days apart, and fit both.
    both = [date(2026, 2, 1), date(2026, 2, 15), date(2026, 3, 1), date(2026, 3, 15)]
    assert recurring.find_rhythm(both) == ("every_two_weeks", None)
    # The 1st and 15th of months with 30 or 31 days fit twice a month only.
    paydays = [date(2026, m, d) for m in (9, 10, 11) for d in (1, 15)] + [date(2026, 12, 1)]
    assert recurring.find_rhythm(paydays) == ("twice_monthly", (1, 15))

    # Money in is looked at apart from money out.
    pay = [Visit(i, "Acme Payroll", on, 285000) for i, on in enumerate(paydays)]
    item = _only(recurring.find(pay, {}, TODAY), "Acme Payroll")
    assert (item.direction, item.rhythm, item.next_on) == (
        "in",
        "twice_monthly",
        TODAY.replace(day=15),
    )


def test_varying_bill_is_recurring():
    # The power bill.
    amounts = [11000, 12000, 13000, 15000, 15500, 16000, 16000, 16500, 17000, 18000, 18500, 19000]
    found = recurring.find(_visits("City Power & Light", _monthly(12, 12), amounts), {}, TODAY)
    item = _only(found, "City Power & Light")
    assert (item.rhythm, item.amount_minor, item.approximate) == ("monthly", 16000, True)
    assert (item.low_minor, item.high_minor) == (11000, 19000)

    # More than 35% away from the median is too much, even monthly.
    amounts[0] = 10000
    found = recurring.find(_visits("City Power & Light", _monthly(12, 12), amounts), {}, TODAY)
    assert found.recurring == []
    assert [item.vendor for item in found.to_sort] == ["City Power & Light"]

    # Faster than monthly, only a steady amount is recurring.
    weekly = _visits("Corner Bakery", _every(7, 6, TODAY), [800, 900, 1000, 1000, 1100, 1200])
    found = recurring.find(weekly, {}, TODAY)
    assert found.recurring == [] and [item.rhythm for item in found.to_sort] == ["weekly"]


def test_unsure_vendors_wait_for_the_owner():
    grocer = _visits(
        "Greenfield Grocery",
        _every(7, 8, TODAY),
        [6000, 14000, 9500, 7200, 12000, 8800, 6400, 13100],
    )
    tempo = _visits("Tempo Music", _monthly(5, 6), 1099)

    # A regular grocer.
    found = recurring.find(grocer + tempo, {}, TODAY)
    assert [item.vendor for item in found.to_sort] == ["Greenfield Grocery"]
    assert _only(found, "Greenfield Grocery") is None
    assert _only(found, "Tempo Music").approximate is False

    # The owner marks it Recurring.
    found = recurring.find(grocer + tempo, {"greenfield grocery": "recurring"}, TODAY)
    assert found.to_sort == []
    item = _only(found, "Greenfield Grocery")
    assert (item.rhythm, item.approximate, item.decided_by_owner) == ("weekly", True, True)
    assert item.amount_minor == 9150  # the median of the 8 amounts

    # The owner marks a steady vendor One-time.
    found = recurring.find(grocer + tempo, {"tempo music": "one_time"}, TODAY)
    assert _only(found, "Tempo Music") is None
    assert "Tempo Music" not in [item.vendor for item in found.to_sort]

    # A vendor marked Recurring that fits no rhythm takes the nearest one.
    odd = _visits("Lantern Books", [date(2026, 9, 1), date(2026, 10, 20), date(2026, 12, 2)], 2500)
    found = recurring.find(odd, {"lantern books": "recurring"}, TODAY)
    assert _only(found, "Lantern Books").rhythm == "monthly"


def test_next_date_and_ended_items():
    # A monthly item.
    news = _visits("Daily Ledger News", _monthly(21, 4, date(2026, 11, 21)), 1500)
    item = _only(recurring.find(news, {}, TODAY), "Daily Ledger News")
    assert (item.last_on, item.next_on) == (date(2026, 11, 21), date(2026, 12, 21))

    # A cancelled subscription: last visit 64 days before today.
    last = TODAY - timedelta(days=64)
    tempo = _visits("Tempo Music", _monthly(last.day, 6, last), 1099)
    assert recurring.find(tempo, {}, TODAY).recurring == []
    # 59 days is within two months, so it is still listed.
    last = TODAY - timedelta(days=59)
    tempo = _visits("Tempo Music", _monthly(last.day, 6, last), 1099)
    assert _only(recurring.find(tempo, {}, TODAY), "Tempo Music").next_on == date(2026, 11, 15)

    # The end of a month goes to the last day of a shorter one.
    assert recurring.add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert recurring.next_date(date(2027, 1, 31), "monthly") == date(2027, 2, 28)
    assert recurring.next_date(date(2026, 11, 30), "every_three_months") == date(2027, 2, 28)
    assert recurring.next_date(date(2026, 12, 6), "weekly") == date(2026, 12, 13)
    assert recurring.next_date(date(2026, 12, 15), "twice_monthly", (1, 15)) == date(2027, 1, 1)
