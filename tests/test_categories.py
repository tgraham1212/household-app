"""The owner's groups and categories, and how a transaction's category is chosen
(requirements 11.1 to 11.8; docs/cash-flow.md)."""

from datetime import date

import pytest
from household import storage
from household.calculations.vendors import vendor_key, vendor_name
from household.cashflow import records
from household.protection import format, locks, saving
from protection_tools import PASSWORD, TEST_COST

DAY = date(2026, 12, 13)

# Requirement 11.3, in order: group, what it counts as, its categories.
STARTING = [
    ("Housing", "spending", ["Mortgage/rent", "Property taxes", "HOA/common charges",
                             "Home insurance", "Maintenance & repairs", "Cleaning services",
                             "Furniture & household"]),
    ("Utilities", "spending", ["Electricity", "Gas/oil", "Water & sewer", "Trash", "Phone",
                               "Internet", "Cable"]),
    ("Food", "spending", ["Groceries", "Dining out", "Fast food & coffee"]),
    ("Transportation", "spending", ["Car payment/lease", "Fuel", "Auto insurance", "Repairs",
                                    "Parking & tolls", "Public transit", "Taxi & rideshare",
                                    "Registration & fees", "Tickets"]),
    ("Health", "spending", ["Health insurance", "Doctor & dentist", "Pharmacy", "Gym",
                            "Life insurance"]),
    ("Personal care", "spending", ["Clothing", "Dry cleaning", "Personal supplies",
                                   "Salon & barber", "Spa & nails"]),
    ("Entertainment", "spending", ["Games", "Movies", "Concerts & shows", "Books", "Hobbies",
                                   "Sports", "Outdoor recreation", "Travel & vacation"]),
    ("Subscriptions", "spending", ["News & magazines", "Streaming TV", "Music",
                                   "Memberships & dues", "Software & storage"]),
    ("Kids & education", "spending", ["Childcare & babysitting", "Tuition & school fees",
                                      "School supplies"]),
    ("Pets", "spending", ["Pet supplies", "Vet"]),
    ("Giving", "spending", ["Gifts", "Charity", "Religious donations", "Holidays"]),
    ("Taxes & advisors", "spending", ["Federal tax", "State & local tax", "Lawyer",
                                      "Accountant & tax prep", "Financial advisor"]),
    ("Debt payments", "spending", ["Student loan", "Personal loan"]),
    ("Fees & other", "spending", ["Bank fees", "Postage", "Other"]),
    ("Income", "income", ["Paycheck", "Interest", "Dividends", "Refunds", "Other income"]),
    ("Transfers", "not_counted", ["To savings", "To investments", "Card payments",
                                  "Between my accounts"]),
]  # fmt: skip


def _groups_and_categories(connection) -> list[tuple[str, str, list[str]]]:
    found = []
    for group in connection.execute("SELECT * FROM category_groups ORDER BY position"):
        names = [
            row["name"]
            for row in connection.execute(
                "SELECT name FROM categories WHERE group_id = ? ORDER BY position", (group["id"],)
            )
        ]
        found.append((group["name"], group["counts_as"], names))
    return found


def _layout_2_file(store, name: str) -> dict:
    """Write a profile file whose database stopped at layout 2, with one transaction of
    every kind of value, and return that transaction's values."""
    older = storage.open_profile()
    for number, script in storage.migrations():
        if number <= 2:
            older.executescript(script.read_text(encoding="utf-8"))
    older.execute("PRAGMA user_version = 2")
    older.execute(
        "INSERT INTO accounts (id, name, kind, currency) VALUES (1, 'Everyday', 'checking', 'USD')"
    )
    values = {
        "id": 7,
        "account_id": 1,
        "posted_on": "2026-11-02",
        "description": "CORNER MARKET #0412",
        "amount_minor": -5830,
        "currency": "USD",
        "source_id": "tx-1",
        "pending": 0,
        "purchased_on": "2026-11-01",
        "merchant": "Corner Market",
        "category": "FOOD_AND_DRINK",
        "subcategory": "FOOD_AND_DRINK_GROCERIES",
        "channel": "in store",
    }
    older.execute(
        f"INSERT INTO transactions ({', '.join(values)})"  # noqa: S608 - fixed names
        f" VALUES ({', '.join('?' for _ in values)})",
        tuple(values.values()),
    )
    older.commit()
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    store.folder.mkdir(parents=True, exist_ok=True)
    saving.save(store.path(name), format.write(header, data_key, older.serialize()))
    older.close()
    return values


def test_starting_categories(store):
    # A profile created in this version.
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        assert _groups_and_categories(connection) == STARTING
    profile.close()
    assert len(STARTING) == 16
    assert sum(len(names) for _, _, names in STARTING) == 77

    # A profile made before this version gains them, and its transactions keep every value.
    values = _layout_2_file(store, "older")
    profile = store.open("older", PASSWORD)
    with profile.read() as connection:
        assert storage.schema_version(connection) == 3
        assert _groups_and_categories(connection) == STARTING
        row = connection.execute("SELECT * FROM transactions WHERE id = 7").fetchone()
        assert {key: row[key] for key in values} == values
        assert row["owner_category_id"] is None
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    profile.close()


def _one_transaction(profile, description: str, merchant: str | None = None) -> int:
    with profile.change() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO accounts (id, name, kind, currency)"
            " VALUES (1, 'Everyday', 'checking', 'USD')"
        )
        cursor = connection.execute(
            "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
            " currency, merchant) VALUES (1, '2026-12-01', ?, -1250, 'USD', ?)",
            (description, merchant),
        )
        return cursor.lastrowid


def _category(connection, name: str) -> int:
    return connection.execute("SELECT id FROM categories WHERE name = ?", (name,)).fetchone()[0]


def test_choices_stay_in_the_profile(store, double):
    profile, _ = store.create("home", PASSWORD)
    transaction = _one_transaction(profile, "CORNER MARKET #0412")
    with profile.read() as connection:
        groceries = _category(connection, "Groceries")
        dining = _category(connection, "Dining out")

    group = records.add_group(profile, "Boat", "spending")
    category = records.add_category(profile, group, "Moorage")
    records.rename_category(profile, category, "Mooring")
    records.change_group(profile, group, name="Boating", counts_as="not_counted", position=1)
    records.set_transaction_category(profile, transaction, groceries, True, DAY)
    other = _one_transaction(profile, "HARBOR GRILL 8841")
    records.set_transaction_category(profile, other, dining, False, DAY)
    records.match_label(profile, "GENERAL_MERCHANDISE_SUPERSTORES", groceries)
    records.match_label(profile, "TRAVEL_FLIGHTS", None)
    records.mark_vendor(profile, "Fit Club", "recurring", DAY)
    assert double.requests == []
    profile.close()

    profile = store.open("home", PASSWORD)
    with profile.read() as connection:
        first = connection.execute("SELECT * FROM category_groups ORDER BY position").fetchone()
        assert (first["name"], first["counts_as"]) == ("Boating", "not_counted")
        assert (
            connection.execute(
                "SELECT name FROM categories WHERE group_id = ?", (first["id"],)
            ).fetchall()[0]["name"]
            == "Mooring"
        )
        rule = connection.execute("SELECT * FROM vendor_rules").fetchone()
        assert (rule["vendor"], rule["category_id"], rule["set_on"]) == (
            "Corner Market",
            groceries,
            "2026-12-13",
        )
        owner = dict(connection.execute("SELECT id, owner_category_id FROM transactions"))
        assert owner == {transaction: None, other: dining}
        labels = dict(connection.execute("SELECT label, category_id FROM label_matches"))
        assert labels["GENERAL_MERCHANDISE_SUPERSTORES"] == groceries
        assert labels["TRAVEL_FLIGHTS"] is None
        repeat = connection.execute("SELECT vendor, decision FROM vendor_repeats").fetchone()
        assert tuple(repeat) == ("Fit Club", "recurring")
    assert double.requests == []

    # Clearing and forgetting.
    records.set_transaction_category(profile, other, None, False, DAY)
    records.remove_vendor_rule(profile, rule["id"])
    records.mark_vendor(profile, "fit club", None, DAY)
    with profile.read() as connection:
        assert (
            connection.execute(
                "SELECT owner_category_id FROM transactions WHERE id = ?", (other,)
            ).fetchone()[0]
            is None
        )
        assert connection.execute("SELECT COUNT(*) FROM vendor_rules").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM vendor_repeats").fetchone()[0] == 0
    profile.close()


def test_names_are_unique_with_case_ignored(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        pets = connection.execute("SELECT id FROM category_groups WHERE name = 'Pets'").fetchone()[
            0
        ]
        vet = _category(connection, "Vet")

    for refused in (
        lambda: records.add_group(profile, "food", "spending"),
        lambda: records.change_group(profile, pets, name="  HOUSING "),
        lambda: records.add_category(profile, pets, "groceries"),
        lambda: records.rename_category(profile, vet, "GYM"),
    ):
        with pytest.raises(records.CashFlowProblem) as problem:
            refused()
        assert problem.value.kind == "exists"

    # Its own name, in other letters, is not a clash.
    records.rename_category(profile, vet, "VET")
    with pytest.raises(records.CashFlowProblem) as problem:
        records.add_group(profile, "Boat", "savings")
    assert problem.value.kind == "invalid"
    with pytest.raises(records.CashFlowProblem) as problem:
        records.change_group(profile, pets, position=17)
    assert problem.value.kind == "invalid"
    with pytest.raises(records.CashFlowProblem) as problem:
        records.add_category(profile, 99, "Grooming")
    assert problem.value.kind == "missing"
    profile.close()


def test_vendor_names():
    # Two store numbers, no merchant name: one vendor.
    first = vendor_name(None, "CORNER MARKET #0412")
    second = vendor_name(None, "Corner Market #0388")
    assert first == "Corner Market"
    assert vendor_key(first) == vendor_key(second) == "corner market"

    # A merchant name is given.
    assert vendor_name("Harbor Grill", "SQ *HARBOR GRILL 8841") == "Harbor Grill"

    # Card processors' tags, reference numbers and trailing punctuation.
    assert vendor_name(None, "SQ *HARBOR GRILL 8841") == "Harbor Grill"
    assert vendor_name(None, "TST* BLUE DOOR CAFE 00123") == "Blue Door Cafe"
    assert vendor_name(None, "PAYPAL *STREAMFLIX") == "Streamflix"
    assert vendor_name(None, "SP * Lantern Books.") == "Lantern Books"
    assert vendor_name(None, "CITY WATER DEPT 4417-2231 -") == "City Water Dept"
    # One or two digits stay; nothing left means the description itself.
    assert vendor_name(None, "7 ELEVEN 30219") == "7 Eleven"
    assert vendor_name(None, "  ") == ""
    assert vendor_name("", "000123") == "000123"
    assert vendor_name("  Fit   Club ", None) == "Fit Club"
