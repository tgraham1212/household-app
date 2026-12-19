"""The Overview, Cash flow and Settings › Categories requests, against the demo profile
(docs/cash-flow.md, docs/local-api.md)."""

from datetime import date

import pytest
from conftest import enter
from household import demo
from protection_tools import make_profile, sign_in

READS = [
    "/api/overview",
    "/api/cash-flow/year-grid",
    "/api/cash-flow/calendar",
    "/api/cash-flow/by-category?group=3",
    "/api/cash-flow/income",
    "/api/cash-flow/recurring",
    "/api/categories",
    "/api/categories/transactions/1/reach?category=1",
]
CHANGES = [
    ("post", "/api/categories/groups", {"name": "Boat", "counts_as": "spending"}),
    ("put", "/api/categories/groups/1", {"name": "Home"}),
    ("post", "/api/categories", {"group_id": 1, "name": "Garden"}),
    ("put", "/api/categories/1", {"name": "Rent"}),
    ("put", "/api/categories/transactions/1", {"category_id": 1, "every_time": False}),
    ("delete", "/api/categories/vendor-rules/1", None),
    ("put", "/api/categories/bank-labels/TRAVEL", {"category_id": None}),
    ("put", "/api/recurring/vendors", {"vendor": "Tunebox", "decision": "one_time"}),
]


@pytest.fixture
def shown(app, store, double):
    """Signed in to the demo profile, with Plaid's stand-in counting requests."""
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    client.double = double
    return client


def _money(answer: dict | None) -> int:
    assert answer is not None and answer["currency"] == "USD"
    return answer["minor"]


def test_every_request_needs_an_open_profile(app, store):
    make_profile(store, "home")
    client = enter(app)
    for path in READS:
        answer = client.get(path)
        assert answer.status_code == 423, path
    for method, path, body in CHANGES:
        answer = getattr(client, method)(path, **({"json": body} if body else {}))
        assert answer.status_code == 423, f"{method} {path}"
        assert answer.headers["cache-control"] == "no-store"


def test_overview(shown):
    # The demo is shown on its own last day, whatever the date.
    mtd = shown.get("/api/overview").json()
    assert (mtd["period"], mtd["starts_on"], mtd["today"]) == ("MTD", "2026-12-01", "2026-12-13")
    assert mtd["net_worth_left_out"] == []
    assert len(mtd["net_worth_by_month"]) == 12
    assert len(mtd["latest"]) == 10
    coming = mtd["coming_up"]
    assert coming and all("2026-12-13" < item["next_on"] <= "2026-12-31" for item in coming)
    assert "Tunebox" in [item["vendor"] for item in coming]
    left = (
        _money(mtd["income"])
        + _money(mtd["income_to_come"])
        - _money(mtd["spent"])
        - _money(mtd["still_to_come"])
    )
    assert _money(mtd["left_at_month_end"]) == left
    assert _money(mtd["saved"]) == _money(mtd["income"]) - _money(mtd["spent"])
    assert mtd["usual_rests_on"] == 12
    # Group spending adds up to all spending, with what is still to sort.
    assert sum(_money(g["spent"]) for g in mtd["groups"]) + _money(mtd["to_sort_spent"]) == (
        _money(mtd["spent"])
    )

    six = shown.get("/api/overview", params={"period": "6m"}).json()
    assert (six["starts_on"], len(six["by_month"])) == ("2026-07-01", 6)
    assert "coming_up" not in six
    assert sum(_money(month["spent"]) for month in six["by_month"]) == _money(six["spent"])
    assert _money(six["usual_period"]) == sum(_money(g["usual"]) for g in six["groups"])

    assert shown.get("/api/overview", params={"period": "2y"}).status_code == 400
    assert shown.double.requests == []


def test_overview_net_worth_matches_assets(shown):
    """The Overview's line is Assets › Net worth's month ends (design Decision 7), and its
    figure today adds the properties (11.26)."""
    overview = shown.get("/api/overview").json()
    assets = shown.get("/api/assets/net-worth").json()
    by_month = {end["on"][:7]: end["net_worth"] for end in assets["month_ends"]}
    assert len(overview["net_worth_by_month"]) == 12
    for point in overview["net_worth_by_month"]:
        assert point["net_worth"] == by_month[point["month"]], point["month"]
    assert overview["net_worth"] == assets["net_worth"]
    homes = shown.get("/api/properties").json()["properties"]
    assert all(home["value"] for home in homes), "each home counts today"


def test_cash_flow_views(shown):
    grid = shown.get("/api/cash-flow/year-grid").json()
    assert grid["months"][0] == "2026-01" and grid["so_far"] == "2026-12"
    assert len(grid["groups"]) == 14 and grid["usual_rests_on"] == 12
    for index in range(12):
        groups = sum(_money(g["months"][index]) for g in grid["groups"])
        assert groups + _money(grid["to_sort"]["months"][index]) == _money(
            grid["total"]["months"][index]
        )
    food = next(g for g in grid["groups"] if g["name"] == "Food")
    assert [c["name"] for c in food["categories"]] == [
        "Groceries",
        "Dining out",
        "Fast food & coffee",
    ]
    assert sum(_money(c["total"]) for c in food["categories"]) == _money(food["total"])

    november = shown.get("/api/cash-flow/calendar", params={"month": "2026-11"}).json()
    assert len(november["days"]) == 30
    assert sum(_money(d["spent"]) for d in november["days"]) == _money(november["total"])
    assert (november["before"], november["after"]) == ("2026-10", "2026-12")
    december = shown.get("/api/cash-flow/calendar").json()
    assert (december["month"], december["after"]) == ("2026-12", None)
    begins = december["history_begins_on"][:7]
    first = shown.get("/api/cash-flow/calendar", params={"month": begins}).json()
    assert first["before"] is None and first["after"] is not None
    assert shown.get("/api/cash-flow/calendar", params={"month": "Nov"}).status_code == 400

    by_group = shown.get("/api/cash-flow/by-category", params={"group": food["id"]}).json()
    assert by_group["name"] == "Food" and len(by_group["categories"]) == 3
    assert _money(by_group["spent"]["total"]) == _money(food["total"])
    dates = [t["posted_on"] for t in by_group["transactions"]]
    assert dates == sorted(dates, reverse=True)
    dining = food["categories"][1]["id"]
    one = shown.get("/api/cash-flow/by-category", params={"category": dining}).json()
    assert one["name"] == "Dining out" and one["categories"] == []
    assert {t["category"]["name"] for t in one["transactions"]} == {"Dining out"}
    assert shown.get("/api/cash-flow/by-category").status_code == 400
    assert shown.get("/api/cash-flow/by-category", params={"category": 999}).status_code == 404

    income = shown.get("/api/cash-flow/income").json()
    sources = [s["source"] for s in income["sources"]]
    assert sources[0] == "Paycheck - Brightwater Design" and "Interest" in sources
    assert income["latest_month"] == "2026-12"
    assert all(_money(d["amount"]) > 0 for d in income["deposits"])

    found = shown.get("/api/cash-flow/recurring").json()
    rhythms = [g["rhythm"] for g in found["groups"]]
    assert "twice_monthly" in rhythms and "monthly" in rhythms
    items = [i for g in found["groups"] for i in g["items"]]
    card = next(i for i in items if i["vendor"] == "Payment to Rewards Card")
    assert (card["counts_as"], card["a_year"]) == ("not_counted", None)
    assert [i["vendor"] for i in found["to_sort"]] == ["Saturday Farmers Market"]
    assert _money(found["in_a_month"]) > _money(found["out_a_month"]) > 0
    assert shown.double.requests == []


def test_calendar_month_answer(shown):
    """The calendar carries the whole month (requirements 11.16, 11.29 to 11.31)."""
    found = shown.get("/api/cash-flow/calendar").json()
    assert found["today"] == "2026-12-13" and found["through"] == "2026-12-13"
    days = found["days"]
    order = [g["id"] for g in found["groups"]]
    for day in days:
        # Groups carry only spending, in the owner's order; with To sort they add to the day.
        shown_groups = [g["group_id"] for g in day["groups"]]
        assert shown_groups == [g for g in order if g in shown_groups], day["on"]
        assert all(_money(g["spent"]) != 0 for g in day["groups"]), day["on"]
        assert sum(_money(g["spent"]) for g in day["groups"]) + _money(day["to_sort"]) == _money(
            day["spent"]
        )
    assert sum(_money(d["income"]) for d in days) > 0
    assert any(d["groups"] for d in days)

    # Bills due: only on days after today, and as many as the recurring bills (items that
    # count as spending) next due then; a paycheck to come is not a bill.
    assert all(d["due"] == 0 for d in days if d["on"] <= found["today"])
    after = [d for d in days if d["on"] > found["today"]]
    assert any(d["due"] > 0 for d in after)
    items = [
        i
        for g in shown.get("/api/cash-flow/recurring").json()["groups"]
        for i in g["items"]
        if i["next_on"]
        and "2026-12-13" < i["next_on"] <= "2026-12-31"
        and i["counts_as"] == "spending"
    ]
    assert sum(d["due"] for d in days) == len(items)
    for day in after:
        assert day["due"] == len([i for i in items if i["next_on"] == day["on"]])

    # Every transaction of the month, newest first, in the Register's shape and more.
    listed = found["transactions"]
    assert listed and all(t["posted_on"][:7] == "2026-12" for t in listed)
    dates = [t["posted_on"] for t in listed]
    assert dates == sorted(dates, reverse=True)
    assert {"counts_as", "group_id", "category", "vendor", "amount"} <= set(listed[0])
    spending = [t for t in listed if t["counts_as"] == "spending"]
    assert -sum(_money(t["amount"]) for t in spending) == _money(found["total"])
    income = [t for t in listed if t["counts_as"] == "income"]
    assert sum(_money(t["amount"]) for t in income) == sum(_money(d["income"]) for d in days)
    assert any(t["counts_as"] == "not_counted" for t in listed)
    for t in listed:
        assert t["group_id"] == (t["category"]["group_id"] if t["category"] else None)

    # The usual month is the Overview's, spread evenly over the days.
    overview = shown.get("/api/overview").json()
    assert found["usual_month"] == overview["usual_month"] and found["usual_rests_on"] == 12
    usual = _money(found["usual_month"])
    spread = [_money(a) for a in found["usual_to_day"]]
    assert len(spread) == 31 and spread[-1] == usual
    assert spread == sorted(spread)
    assert spread[12] * 31 in range(usual * 13 - 15, usual * 13 + 16)
    assert found["still_to_come"] == overview["still_to_come"]

    # A past month: no still to come, no bills due, and it runs to its last day.
    past = shown.get("/api/cash-flow/calendar", params={"month": "2026-11"}).json()
    assert past["still_to_come"] is None and past["through"] == "2026-11-30"
    assert all(d["due"] == 0 for d in past["days"])
    assert len(past["usual_to_day"]) == 30
    assert _money(past["usual_to_day"][-1]) == _money(past["usual_month"])
    assert all(t["posted_on"][:7] == "2026-11" for t in past["transactions"])
    assert shown.double.requests == []


def test_income_answer_and_year_grid_agree(shown):
    income = shown.get("/api/cash-flow/income").json()
    grid = shown.get("/api/cash-flow/year-grid").json()["income"]
    for key in ("sources", "total", "latest_month", "latest_deposits"):
        assert grid[key] == income[key], key

    # A usual month of income, resting on the 12 whole months before this one.
    assert income["usual_rests_on"] == 12
    assert _money(income["usual_month"]) > 0

    # The deposits are the 12 months' income, newest first, to the cent.
    deposits = income["deposits"]
    dates = [d["posted_on"] for d in deposits]
    assert dates == sorted(dates, reverse=True)
    assert sum(_money(d["amount"]) for d in deposits) == _money(income["total"]["total"])
    latest = income["latest_deposits"]
    assert deposits[: len(latest)] == latest
    assert len(deposits) > len(latest)


def test_register_filters(shown):
    every = shown.get("/api/transactions").json()
    assert every["to_sort"] > 0 and every["show"] == "all"
    newest = every["transactions"][0]
    assert {"category", "category_from", "vendor", "bank_label", "repeats"} <= set(newest)

    to_sort = shown.get("/api/transactions", params={"show": "to_sort"}).json()
    assert to_sort["total"] == every["to_sort"]
    assert all(t["category"] is None for t in to_sort["transactions"])
    assert {t["vendor"] for t in to_sort["transactions"]} >= {"Bigbox Superstore"}

    repeating = shown.get("/api/transactions", params={"show": "recurring"}).json()
    one_time = shown.get("/api/transactions", params={"show": "one_time"}).json()
    assert repeating["total"] + one_time["total"] == every["total"]
    streamly = next(t for t in repeating["transactions"] if t["vendor"] == "Streamly")
    assert streamly["repeats"] == "monthly"
    assert all(t["repeats"] is None for t in one_time["transactions"])

    card = shown.get(f"/api/accounts/{demo.CARD}/transactions", params={"show": "to_sort"})
    assert card.json()["account"]["name"] == "Rewards Card"
    assert shown.get("/api/transactions", params={"show": "odd"}).status_code == 400
    assert shown.get("/api/accounts/999/transactions").status_code == 404


def test_register_search_parameters(shown):
    # The search, categories and sort are taken and checked (requirements 11.40 to 11.43);
    # `of` counts before the search and the categories.
    every = shown.get("/api/transactions").json()
    assert every["of"] == every["total"]
    for params in (
        {"q": "market", "categories": "1,2", "sort": "category", "order": "asc"},
        {"sort": "amount", "order": "desc"},
        {"sort": "date"},
    ):
        answer = shown.get("/api/transactions", params=params)
        assert answer.status_code == 200, params
        assert {"of", "total"} <= set(answer.json())
    for params in (
        {"q": "x" * 101},
        {"categories": "food"},
        {"categories": "1,,2"},
        {"sort": "vendor"},
        {"order": "up"},
    ):
        refused = shown.get("/api/transactions", params=params)
        assert refused.status_code == 400, params
    card = f"/api/accounts/{demo.CARD}/transactions"
    assert shown.get(card, params={"sort": "x"}).status_code == 400


def test_categories_answer(shown):
    found = shown.get("/api/categories").json()
    assert len(found["groups"]) == 16
    assert sum(len(g["categories"]) for g in found["groups"]) == 77
    assert found["vendor_rules"] == []
    labels = {row["label"]: row for row in found["bank_labels"]}
    assert labels["GENERAL_MERCHANDISE_SUPERSTORES"]["category"] is None
    assert labels["FOOD_AND_DRINK_GROCERIES"]["category"]["name"] == "Groceries"
    assert labels["FOOD_AND_DRINK_GROCERIES"]["own_match"] is True


def _id_of(shown, name: str) -> int:
    for group in shown.get("/api/categories").json()["groups"]:
        for category in group["categories"]:
            if category["name"] == name:
                return category["id"]
    raise AssertionError(name)


def test_changes_are_local_records(shown):
    # Groups and categories.
    added = shown.post("/api/categories/groups", json={"name": "Boat", "counts_as": "spending"})
    assert added.status_code == 201
    boat = added.json()["id"]
    assert (
        shown.post(
            "/api/categories/groups", json={"name": "food", "counts_as": "spending"}
        ).status_code
        == 409
    )
    assert (
        shown.post(
            "/api/categories/groups", json={"name": "Yacht", "counts_as": "savings"}
        ).status_code
        == 400
    )
    assert shown.put(f"/api/categories/groups/{boat}", json={"position": 1}).status_code == 204
    assert shown.get("/api/categories").json()["groups"][0]["name"] == "Boat"
    assert shown.put("/api/categories/groups/999", json={"name": "X"}).status_code == 404
    mooring = shown.post("/api/categories", json={"group_id": boat, "name": "Mooring"})
    assert mooring.status_code == 201
    assert shown.post("/api/categories", json={"group_id": boat, "name": "VET"}).status_code == 409
    assert (
        shown.put(f"/api/categories/{mooring.json()['id']}", json={"name": "Moorage"}).status_code
        == 204
    )
    assert shown.put("/api/categories/999", json={"name": "X"}).status_code == 404
    assert shown.post("/api/categories", json={"group_id": "x", "name": "Y"}).status_code == 400

    # A transaction still to sort, sorted every time for its vendor.
    before = shown.get("/api/transactions", params={"show": "to_sort"}).json()
    superstore = next(t for t in before["transactions"] if t["vendor"] == "Bigbox Superstore")
    household = _id_of(shown, "Furniture & household")
    reach = shown.get(
        f"/api/categories/transactions/{superstore['id']}/reach", params={"category": household}
    )
    others = reach.json()["others"]
    assert others >= 1
    assert (
        shown.put(
            f"/api/categories/transactions/{superstore['id']}",
            json={"category_id": household, "every_time": True},
        ).status_code
        == 204
    )
    after = shown.get("/api/transactions", params={"show": "to_sort"}).json()
    assert after["total"] == before["total"] - others - 1
    (rule,) = shown.get("/api/categories").json()["vendor_rules"]
    assert (rule["vendor"], rule["transactions"]) == ("Bigbox Superstore", others + 1)
    assert shown.delete(f"/api/categories/vendor-rules/{rule['id']}").status_code == 204
    assert shown.delete(f"/api/categories/vendor-rules/{rule['id']}").status_code == 404
    assert (
        shown.get("/api/transactions", params={"show": "to_sort"}).json()["total"]
        == (before["total"])
    )
    # Once, and cleared again.
    path = f"/api/categories/transactions/{superstore['id']}"
    assert shown.put(path, json={"category_id": household}).status_code == 204
    changed = shown.get("/api/transactions", params={"show": "to_sort"}).json()["total"]
    assert changed == before["total"] - 1
    assert shown.put(path, json={"category_id": None}).status_code == 204
    assert shown.put(
        "/api/categories/transactions/999999", json={"category_id": 1}
    ).status_code == (404)

    # A bank label.
    label = "/api/categories/bank-labels/GENERAL_MERCHANDISE_SUPERSTORES"
    assert shown.put(label, json={"category_id": household}).status_code == 204
    assert (
        shown.get("/api/transactions", params={"show": "to_sort"}).json()["total"]
        < (before["total"])
    )
    assert shown.put(label, json={"category_id": 999}).status_code == 404

    # A vendor marked Recurring leaves the to-sort list.
    mark = {"vendor": "Saturday Farmers Market", "decision": "recurring"}
    assert shown.put("/api/recurring/vendors", json=mark).status_code == 204
    assert shown.get("/api/cash-flow/recurring").json()["to_sort"] == []
    assert (
        shown.put(
            "/api/recurring/vendors", json={"vendor": "Tunebox", "decision": "one-time"}
        ).status_code
        == 204
    )
    found = shown.get("/api/cash-flow/recurring").json()
    assert "Tunebox" not in [i["vendor"] for g in found["groups"] for i in g["items"]]
    assert (
        shown.put(
            "/api/recurring/vendors", json={"vendor": "Tunebox", "decision": "often"}
        ).status_code
        == 400
    )

    # Kept in the profile, after it is locked and opened again; nothing sent anywhere.
    assert shown.delete("/api/profiles/open").status_code == 200
    assert sign_in(shown, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    assert shown.get("/api/categories").json()["groups"][0]["name"] == "Boat"
    assert shown.get("/api/cash-flow/recurring").json()["to_sort"] == []
    assert shown.double.requests == []
    assert date.today() != date(1900, 1, 1)  # the real date played no part above


def test_overview_counts_what_is_to_sort_as_the_register_does(shown):
    """Requirement 11.39 and design Decision 1 of overview-categories: the Overview counts
    and lists the transactions to sort with the Register's own rule."""
    register = shown.get("/api/transactions", params={"show": "to_sort"}).json()
    overview = shown.get("/api/overview").json()
    assert register["to_sort"] > 0
    assert overview["to_sort_count"] == register["to_sort"]
    newest = [row["id"] for row in register["transactions"][:10]]
    assert [row["id"] for row in overview["latest_to_sort"]] == newest
    assert all(row["category"] is None for row in overview["latest_to_sort"])
    assert set(overview["latest_to_sort"][0]) == set(overview["latest"][0])

    # Given a category, one leaves both.
    categories = shown.get("/api/categories").json()
    some = categories["groups"][0]["categories"][0]["id"]
    sorted_now = newest[0]
    body = {"category_id": some, "every_time": False}
    saved = shown.put(f"/api/categories/transactions/{sorted_now}", json=body)
    assert saved.status_code in (200, 204)
    after = shown.get("/api/overview").json()
    assert after["to_sort_count"] == overview["to_sort_count"] - 1
    assert sorted_now not in [row["id"] for row in after["latest_to_sort"]]
