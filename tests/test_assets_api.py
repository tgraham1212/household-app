"""The Assets tab's and Settings › Real estate's reads, against the demo profile (design
Decision 8; docs/assets.md, docs/local-api.md)."""

import pytest
from conftest import enter
from household import demo
from household.calculations import loans
from protection_tools import make_profile, sign_in

READS = ["/api/assets/net-worth", "/api/assets/debts", "/api/properties"]


@pytest.fixture
def shown(app, store):
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    return client


def _minor(answer: dict | None) -> int:
    assert answer is not None and answer["currency"] == "USD"
    return answer["minor"]


def test_every_read_needs_an_open_profile(app, store):
    make_profile(store, "home")
    client = enter(app)
    for path in READS:
        assert client.get(path).status_code == 423, path


def test_net_worth(shown):
    answer = shown.get("/api/assets/net-worth").json()
    assert (answer["period"], answer["today"]) == ("2Y", "2026-12-13")

    # The line runs from January 2025 to today, after the month end the change is from.
    days = [end["on"] for end in answer["month_ends"]]
    assert answer["start"]["on"] == "2024-12-31"
    assert (days[0], days[-2], days[-1], len(days)) == (
        "2025-01-31",
        "2026-11-30",
        "2026-12-13",
        24,
    )
    totals = [_minor(end["net_worth"]) for end in answer["month_ends"]]
    assert _minor(answer["net_worth"]) == totals[-1]
    start = _minor(answer["start"]["net_worth"])
    assert _minor(answer["change"]) == totals[-1] - start

    # Each month's parts add up to its change, and the months to the period's.
    for month in answer["months"]:
        parts = sum(_minor(month[part]) for part in ("saved", "markets", "home_values"))
        assert parts == _minor(month["change"]), month["on"]
    assert len(answer["months"]) == 24
    period = sum(_minor(answer[part]) for part in ("saved", "markets", "home_values"))
    assert period == _minor(answer["change"])

    # The table: each kind at 5 month ends, adding up to net worth at each.
    table = answer["table"]
    assert table["on"] == ["2024-12-31", "2025-06-30", "2025-12-31", "2026-06-30", "2026-12-13"]
    assert [row["label"] for row in table["rows"]] == [
        "Bank accounts", "Investments", "Home", "Cabin", "Credit cards", "Home Loan"
    ]  # fmt: skip
    by_day = {end["on"]: _minor(end["net_worth"]) for end in answer["month_ends"]}
    by_day[answer["start"]["on"]] = start
    for column, day in enumerate(table["on"]):
        values = [row["values"][column] for row in table["rows"]]
        assert sum(_minor(value) for value in values if value is not None) == by_day[day], day
    cabin = next(row for row in table["rows"] if row["label"] == "Cabin")
    assert cabin["values"][:3] == [None, None, None] and cabin["change"] is None, "bought 2026-03"

    # The parts held at an earliest balance are named, and Zillow is credited.
    assert {held["kind"] for held in answer["held"]} <= {"account", "loan", "investment"}
    assert all(held["worked_out_from"] for held in answer["held"] if held["kind"] == "account")
    assert answer["zillow"] is True

    # One year, and All.
    year = shown.get("/api/assets/net-worth?period=1Y").json()
    assert [end["on"] for end in year["month_ends"]][0] == "2026-01-31"
    assert year["net_worth"] == answer["net_worth"]
    everything = shown.get("/api/assets/net-worth?period=all").json()
    assert everything["period"] == "All"
    assert everything["month_ends"][0]["on"] <= "2025-07-31"

    refused = shown.get("/api/assets/net-worth?period=5Y")
    assert refused.status_code == 400
    assert refused.json()["detail"] == "A period is one of 1Y, 2Y or All."


def test_debts(shown):
    answer = shown.get("/api/assets/debts").json()
    (loan,) = answer["loans"]
    assert (loan["name"], loan["property"]) == ("Home Loan", "Home"), "the home's loan first"
    assert loan["rate"] == "3.625" and loan["next_due_on"] == "2027-01-02"
    assert loan["paid_off"] == "2050-06"
    assert _minor(loan["principal_and_interest"]) + (
        _minor(loan["escrow"]) if loan["escrow"] else 0
    ) == _minor(loan["payment"])
    years = [year["year"] for year in loan["years"]]
    assert years == list(range(2027, 2051))
    principal = sum(_minor(year["principal"]) for year in loan["years"])
    assert principal == _minor(loan["owed"]), "the payments clear what is owed"

    assert [card["name"] for card in answer["cards"]] == ["Rewards Card", "Store Card"]
    assert {card["due_on"] for card in answer["cards"]} == {"2026-12-25", "2027-01-08"}
    assert _minor(answer["cards_owed"]) == sum(_minor(card["owed"]) for card in answer["cards"])
    store_card = answer["cards"][1]
    assert (_minor(store_card["owed"]), _minor(store_card["minimum"]), store_card["rate"]) == (
        18640,
        2500,
        "26.99",
    )


def test_debts_with_no_maturity_date(app, store):
    # A lender that gives no maturity date, but the original amount and term (13.20).
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.change() as connection:
        connection.execute(
            "UPDATE loan_details SET maturity_on = NULL, original_minor = 40000000,"
            " term_months = 360"
        )
        rate = connection.execute("SELECT interest_rate FROM loan_details").fetchone()[0]
    profile.close()
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200

    (loan,) = client.get("/api/assets/debts").json()["loans"]
    lender = loans.lender_payment(loans.Loan(rate, None, None, None, 40000000, 360))
    assert _minor(loan["principal_and_interest"]) == lender
    assert loan["paid_off"] is not None and loan["paid_off"] < "2056-12"
    principal = sum(_minor(year["principal"]) for year in loan["years"])
    assert principal == _minor(loan["owed"]), "the payments clear what is owed"
    assert loan["years"][-1]["year"] == int(loan["paid_off"][:4])

    # The loan is worked back on Net worth, not held at its earliest balance.
    held = client.get("/api/assets/net-worth?period=all").json()["held"]
    assert "loan" not in {part["kind"] for part in held}


def test_properties(shown):
    answer = shown.get("/api/properties").json()
    home, cabin = answer["properties"]
    assert (home["name"], home["use"], home["value_source"]) == ("Home", "primary", "rentcast")
    assert _minor(home["value"]) == _minor(home["estimate"]["value"]) == 43150000
    assert home["estimate"]["on"] == "2026-12-01"
    assert _minor(home["equity"]) == 43150000 - _minor(home["owed"])
    growth = home["growth"]
    assert growth["slowest"] <= growth["typical"] <= growth["fastest"]

    # The cabin: its own value, its latest estimate beside it, no loan.
    assert (cabin["use"], cabin["bought_in"], cabin["loan_account_id"]) == (
        "second",
        "2026-03",
        None,
    )
    assert _minor(cabin["value"]) == 24500000 and _minor(cabin["estimate"]["value"]) == 23800000
    assert cabin["owed"] is None and _minor(cabin["equity"]) == 24500000
    assert answer["loans"] == [{"id": demo.LOAN, "name": "Home Loan"}]
    assert answer["zillow"] is True
