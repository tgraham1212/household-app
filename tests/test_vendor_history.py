"""A vendor's history beside the Register, and the Register narrowed to one vendor
(requirements 11.35 and 11.36, Calc 4). Written by the Register piece."""

from datetime import date, timedelta

import pytest
from household.cashflow import views
from household.cashflow.records import CashFlowProblem
from protection_tools import PASSWORD

TODAY = date(2026, 12, 12)


@pytest.fixture
def profile(store):
    opened, _ = store.create("home", PASSWORD)
    with opened.change() as connection:
        connection.execute(
            "INSERT INTO accounts (id, name, kind, currency)"
            " VALUES (1, 'Rewards Card', 'credit_card', 'USD')"
        )
        connection.execute(
            "INSERT INTO accounts (id, name, kind, currency)"
            " VALUES (2, 'Everyday', 'checking', 'USD')"
        )
    yield opened
    opened.close()


def _add(profile, vendor, on, minor, account=1) -> int:
    with profile.change() as connection:
        return connection.execute(
            "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
            " currency, pending) VALUES (?, ?, ?, ?, 'USD', 0)",
            (account, on.isoformat(), vendor, minor),
        ).lastrowid


def _weekly(profile) -> list[tuple[int, date, int]]:
    """76 Saturday visits ending on the 12th, each 0.10 dearer than the last."""
    found = []
    for i in range(76):
        on = TODAY - timedelta(days=7 * (75 - i))
        minor = 3000 + 10 * i
        found.append((_add(profile, "Saturday Farmers Market", on, -minor), on, minor))
    return found


def test_a_weekly_vendors_history(profile):
    visits = _weekly(profile)
    chosen = visits[-1][0]
    found = views.vendor_history(profile, chosen, TODAY)

    assert (found["vendor"], found["key"], found["direction"]) == (
        "Saturday Farmers Market",
        "saturday farmers market",
        "out",
    )
    assert found["count"] == 76
    assert found["first_on"] == visits[0][1].isoformat()
    # Middle of 3375 and 3385 ... the 38th and 39th of 76 evenly spaced amounts.
    assert found["usual"] == {"minor": 3375, "currency": "USD"}
    assert found["rhythm"] == "weekly"
    assert [m["month"] for m in found["months"]][0] == "2026-01"
    assert [m["month"] for m in found["months"]][-1] == "2026-12"
    assert len(found["months"]) == 12
    by_month = {}
    for _, on, minor in visits:
        by_month[on.strftime("%Y-%m")] = by_month.get(on.strftime("%Y-%m"), 0) + minor
    for entry in found["months"]:
        assert entry["total"]["minor"] == by_month.get(entry["month"], 0)
    assert found["total"]["minor"] == sum(e["total"]["minor"] for e in found["months"])
    assert found["total"]["minor"] > 0
    # The 8 latest other visits, newest first, without the chosen one.
    assert [t["id"] for t in found["latest"]] == [v[0] for v in reversed(visits[-9:-1])]
    assert all(t["amount"]["minor"] < 0 for t in found["latest"])


def test_a_vendor_seen_once(profile):
    only = _add(profile, "Lone Cafe", date(2026, 11, 3), -1250)
    found = views.vendor_history(profile, only, TODAY)
    assert found["count"] == 1
    assert found["first_on"] == "2026-11-03"
    assert found["usual"]["minor"] == 1250
    assert found["rhythm"] is None
    assert found["latest"] == []
    assert found["total"]["minor"] == 1250


def test_a_refund_is_not_one_of_the_shops_visits(profile):
    visits = [_add(profile, "Pine Hardware", date(2026, 11, d), -2000 - d) for d in (1, 8, 15)]
    refund = _add(profile, "Pine Hardware", date(2026, 11, 20), 2008)
    found = views.vendor_history(profile, visits[0], TODAY)
    assert found["count"] == 3 and found["direction"] == "out"
    assert refund not in [t["id"] for t in found["latest"]]
    back = views.vendor_history(profile, refund, TODAY)
    assert (back["direction"], back["count"], back["latest"]) == ("in", 1, [])
    assert back["usual"]["minor"] == 2008


def test_an_unknown_transaction_is_missing(profile):
    with pytest.raises(CashFlowProblem) as raised:
        views.vendor_history(profile, 999, TODAY)
    assert raised.value.kind == "missing"


def test_the_list_narrows_to_one_vendor(profile):
    mine = [_add(profile, "Saturday Farmers Market", date(2026, 11, d), -4000) for d in (7, 14)]
    mine.append(_add(profile, "SATURDAY FARMERS MARKET #12", date(2026, 11, 21), -4100, account=2))
    _add(profile, "Blue Door Cafe", date(2026, 11, 22), -900)
    everything = views.transactions(profile, None, 1, "all", TODAY)
    assert everything["vendor"] is None and everything["total"] == 4

    narrowed = views.transactions(profile, None, 1, "all", TODAY, "saturday farmers market")
    assert sorted(t["id"] for t in narrowed["transactions"]) == sorted(mine)
    assert narrowed["total"] == 3
    assert narrowed["vendor"] == "Saturday Farmers Market"

    one_account = views.transactions(profile, 1, 1, "all", TODAY, "saturday farmers market")
    assert one_account["total"] == 2

    nobody = views.transactions(profile, None, 1, "all", TODAY, "no such place")
    assert (nobody["total"], nobody["vendor"]) == (0, "no such place")


def test_show_all_lists_the_visits_the_panel_counts(profile):
    """With a direction, the list holds exactly the visits the vendor panel counts: a refund
    at the shop is left out of its purchases (requirements 11.35 and 11.36)."""
    bought = [_add(profile, "Lantern Books", date(2026, 11, d), -2500) for d in (3, 10, 17)]
    _add(profile, "Lantern Books", date(2026, 11, 20), 1800)  # a refund
    panel = views.vendor_history(profile, bought[0], TODAY)
    listed = views.transactions(profile, None, 1, "all", TODAY, panel["key"], panel["direction"])
    assert (panel["count"], listed["total"]) == (3, 3)
    assert sorted(t["id"] for t in listed["transactions"]) == sorted(bought)

    refunds = views.transactions(profile, None, 1, "all", TODAY, panel["key"], "in")
    assert refunds["total"] == 1

    with pytest.raises(CashFlowProblem):
        views.transactions(profile, None, 1, "all", TODAY, panel["key"], "sideways")
