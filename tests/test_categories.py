"""The owner's groups and categories, and how a transaction's category is chosen
(requirements 11.1 to 11.8; docs/cash-flow.md)."""

from datetime import date

import pytest
from household import storage
from household.calculations import categories
from household.calculations.vendors import vendor_key, vendor_name
from household.cashflow import records
from household.projections import settings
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
        assert storage.schema_version(connection) == storage.latest_version()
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


# Design Decision 2: every starting match, label -> category.
STARTING_MATCHES = {
    "LOAN_PAYMENTS_MORTGAGE_PAYMENT": "Mortgage/rent",
    "RENT_AND_UTILITIES_RENT": "Mortgage/rent",
    "HOME_IMPROVEMENT_REPAIR_AND_MAINTENANCE": "Maintenance & repairs",
    "HOME_IMPROVEMENT_HARDWARE": "Maintenance & repairs",
    "HOME_IMPROVEMENT_FURNITURE": "Furniture & household",
    "RENT_AND_UTILITIES_GAS_AND_ELECTRICITY": "Electricity",
    "RENT_AND_UTILITIES_WATER": "Water & sewer",
    "RENT_AND_UTILITIES_SEWAGE_AND_WASTE_MANAGEMENT": "Water & sewer",
    "RENT_AND_UTILITIES_TELEPHONE": "Phone",
    "RENT_AND_UTILITIES_INTERNET_AND_CABLE": "Internet",
    "FOOD_AND_DRINK_GROCERIES": "Groceries",
    "FOOD_AND_DRINK_RESTAURANT": "Dining out",
    "FOOD_AND_DRINK_FAST_FOOD": "Fast food & coffee",
    "FOOD_AND_DRINK_COFFEE": "Fast food & coffee",
    "LOAN_PAYMENTS_CAR_PAYMENT": "Car payment/lease",
    "TRANSPORTATION_GAS": "Fuel",
    "GENERAL_SERVICES_AUTOMOTIVE": "Repairs",
    "TRANSPORTATION_PARKING": "Parking & tolls",
    "TRANSPORTATION_TOLLS": "Parking & tolls",
    "TRANSPORTATION_PUBLIC_TRANSIT": "Public transit",
    "TRANSPORTATION_TAXIS_AND_RIDE_SHARES": "Taxi & rideshare",
    "MEDICAL_PRIMARY_CARE": "Doctor & dentist",
    "MEDICAL_DENTAL_CARE": "Doctor & dentist",
    "MEDICAL_EYE_CARE": "Doctor & dentist",
    "MEDICAL_PHARMACIES_AND_SUPPLEMENTS": "Pharmacy",
    "PERSONAL_CARE_GYMS_AND_FITNESS_CENTERS": "Gym",
    "GENERAL_MERCHANDISE_CLOTHING_AND_ACCESSORIES": "Clothing",
    "PERSONAL_CARE_LAUNDRY_AND_DRY_CLEANING": "Dry cleaning",
    "PERSONAL_CARE_HAIR_AND_BEAUTY": "Salon & barber",
    "ENTERTAINMENT_VIDEO_GAMES": "Games",
    "ENTERTAINMENT_SPORTING_EVENTS_AMUSEMENT_PARKS_AND_MUSEUMS": "Concerts & shows",
    "GENERAL_MERCHANDISE_BOOKSTORES_AND_NEWSSTANDS": "Books",
    "GENERAL_MERCHANDISE_SPORTING_GOODS": "Sports",
    "TRAVEL": "Travel & vacation",
    "ENTERTAINMENT_TV_AND_MOVIES": "Streaming TV",
    "ENTERTAINMENT_MUSIC_AND_AUDIO": "Music",
    "GENERAL_SERVICES_CHILDCARE": "Childcare & babysitting",
    "GENERAL_SERVICES_EDUCATION": "Tuition & school fees",
    "GENERAL_MERCHANDISE_PET_SUPPLIES": "Pet supplies",
    "MEDICAL_VETERINARY_SERVICES": "Vet",
    "GENERAL_MERCHANDISE_GIFTS_AND_NOVELTIES": "Gifts",
    "GOVERNMENT_AND_NON_PROFIT_DONATIONS": "Charity",
    "GOVERNMENT_AND_NON_PROFIT_TAX_PAYMENT": "Federal tax",
    "GENERAL_SERVICES_CONSULTING_AND_LEGAL": "Lawyer",
    "GENERAL_SERVICES_ACCOUNTING_AND_FINANCIAL_PLANNING": "Accountant & tax prep",
    "LOAN_PAYMENTS_STUDENT_LOAN_PAYMENT": "Student loan",
    "LOAN_PAYMENTS_PERSONAL_LOAN_PAYMENT": "Personal loan",
    "BANK_FEES": "Bank fees",
    "GENERAL_SERVICES_POSTAGE_AND_SHIPPING": "Postage",
    "INCOME_WAGES": "Paycheck",
    "INCOME_INTEREST_EARNED": "Interest",
    "INCOME_DIVIDENDS": "Dividends",
    "INCOME_TAX_REFUND": "Refunds",
    "INCOME": "Other income",
    "TRANSFER_IN_SAVINGS": "To savings",
    "TRANSFER_OUT_SAVINGS": "To savings",
    "TRANSFER_IN_INVESTMENT_AND_RETIREMENT_FUNDS": "To investments",
    "TRANSFER_OUT_INVESTMENT_AND_RETIREMENT_FUNDS": "To investments",
    "LOAN_PAYMENTS_CREDIT_CARD_PAYMENT": "Card payments",
    "TRANSFER_IN": "Between my accounts",
    "TRANSFER_OUT": "Between my accounts",
}
STARTING_TO_SORT = {"TRANSFER_IN_DEPOSIT", "TRANSFER_OUT_WITHDRAWAL", "GENERAL_SERVICES_INSURANCE"}


def _choices(profile) -> categories.Choices:
    with profile.read() as connection:
        return records.read_choices(connection)


def _named(choices: categories.Choices, name: str) -> categories.Category:
    (found,) = [c for c in choices.categories.values() if c.name == name]
    return found


def _row(
    description="CORNER MARKET #0412",
    detailed=None,
    primary=None,
    owner=None,
    amount=-1250,
    merchant=None,
    import_id=None,
) -> dict:
    return {
        "description": description,
        "merchant": merchant,
        "subcategory": detailed,
        "category": primary,
        "owner_category_id": owner,
        "amount_minor": amount,
        "import_id": import_id,
    }


def test_starting_label_matches(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        stored = {
            row["label"]: row["name"]
            for row in connection.execute(
                "SELECT label, categories.name FROM label_matches"
                " LEFT JOIN categories ON categories.id = label_matches.category_id"
            )
        }
    assert stored == {**STARTING_MATCHES, **dict.fromkeys(STARTING_TO_SORT)}
    choices = _choices(profile)
    profile.close()

    # A grocery purchase.
    groceries = categories.sort(
        _row(detailed="FOOD_AND_DRINK_GROCERIES", primary="FOOD_AND_DRINK"), choices
    )
    assert (groceries.category.name, groceries.category.group) == ("Groceries", "Food")
    assert groceries.source == categories.BANK_LABEL

    # A label with no starting match.
    store_run = categories.sort(
        _row(detailed="GENERAL_MERCHANDISE_SUPERSTORES", primary="GENERAL_MERCHANDISE"), choices
    )
    assert (store_run.category, store_run.source) == (None, categories.TO_SORT)
    assert store_run.bank_label == "GENERAL_MERCHANDISE_SUPERSTORES"

    # A primary match catches the detailed labels under it that have none of their own,
    # and an explicit "To sort" row stops it.
    flight = categories.sort(_row(detailed="TRAVEL_FLIGHTS", primary="TRAVEL"), choices)
    assert flight.category.name == "Travel & vacation"
    cash = categories.sort(
        _row(detailed="TRANSFER_OUT_WITHDRAWAL", primary="TRANSFER_OUT"), choices
    )
    assert cash.category is None
    # A primary label alone, when no detailed one is given.
    assert categories.sort(_row(primary="BANK_FEES"), choices).category.name == "Bank fees"


def test_first_category_that_applies(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        dining = _category(connection, "Dining out")
        groceries = _category(connection, "Groceries")
        supplies = _category(connection, "Personal supplies")
    records.match_label(profile, "GENERAL_MERCHANDISE_SUPERSTORES", supplies)
    transaction = _one_transaction(profile, "CORNER MARKET #0412")
    records.set_transaction_category(profile, transaction, groceries, True, DAY)
    choices = _choices(profile)
    profile.close()
    superstore = {"detailed": "GENERAL_MERCHANDISE_SUPERSTORES", "primary": "GENERAL_MERCHANDISE"}

    # The owner changed this transaction.
    found = categories.sort(_row(owner=dining, **superstore), choices)
    assert (found.category.name, found.source) == ("Dining out", categories.OWNER)

    # A vendor rule and a bank label.
    found = categories.sort(_row(description="Corner Market #0388", **superstore), choices)
    assert (found.category.name, found.source) == ("Groceries", categories.VENDOR_RULE)
    assert found.vendor == "Corner Market"

    # Only the bank's label.
    found = categories.sort(
        _row("CITY POWER", "RENT_AND_UTILITIES_GAS_AND_ELECTRICITY", "RENT_AND_UTILITIES"), choices
    )
    assert (found.category.name, found.category.group) == ("Electricity", "Utilities")
    assert found.source == categories.BANK_LABEL

    # Nothing applies: no label, or a label matched to no category.
    for row in (
        _row("HARBOR GRILL"),
        _row("HARBOR GRILL", "GENERAL_SERVICES_INSURANCE", "GENERAL_SERVICES"),
    ):
        found = categories.sort(row, choices)
        assert (found.category, found.source) == (None, categories.TO_SORT)


def test_counts_as(store):
    profile, _ = store.create("home", PASSWORD)
    choices = _choices(profile)
    card = _named(choices, "Card payments").id

    # A card payment: 2,000.00 of purchases, then the 2,000.00 payment that settles them.
    month = [
        _row("GREEN GROCER", "FOOD_AND_DRINK_GROCERIES", amount=-120000),
        _row("CITY POWER", "RENT_AND_UTILITIES_GAS_AND_ELECTRICITY", amount=-80000),
        _row("CARD PAYMENT", owner=card, amount=-200000),
        _row("PAYROLL", "INCOME_WAGES", amount=285000),
    ]
    assert categories.totals(month, choices) == {"spending": 200000, "income": 285000}
    # Still to sort: counted by the way the money went.
    assert categories.totals([_row("MYSTERY SHOP", amount=-500)], choices)["spending"] == 500
    assert categories.totals([_row("MYSTERY DEPOSIT", amount=900)], choices)["income"] == 900

    # A group changes what it counts as.
    subscriptions = _named(choices, "Streaming TV")
    names = [
        "News & magazines",
        "Streaming TV",
        "Music",
        "Memberships & dues",
        "Software & storage",
    ]
    rows = [_row(f"SHOP {name}", owner=_named(choices, name).id, amount=-1000) for name in names]
    rows += month

    def by_group(choices):
        found: dict[str, int] = {}
        for row in rows:
            sorted_ = categories.sort(row, choices)
            if categories.counts_as(sorted_, row["amount_minor"]) == "spending":
                found[sorted_.category.group] = (
                    found.get(sorted_.category.group, 0) - row["amount_minor"]
                )
        return found

    before = by_group(choices)
    assert categories.totals(rows, choices)["spending"] == 205000
    records.change_group(profile, subscriptions.group_id, counts_as="not_counted")
    after_choices = _choices(profile)
    profile.close()
    assert categories.totals(rows, after_choices)["spending"] == 200000
    after = by_group(after_choices)
    assert "Subscriptions" not in after
    assert after == {group: total for group, total in before.items() if group != "Subscriptions"}


def _corner_market(profile, day: int) -> int:
    with profile.change() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO accounts (id, name, kind, currency)"
            " VALUES (1, 'Everyday', 'checking', 'USD')"
        )
        return connection.execute(
            "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
            " currency, category, subcategory) VALUES (1, ?, ?, -4210, 'USD',"
            " 'GENERAL_MERCHANDISE', 'GENERAL_MERCHANDISE_SUPERSTORES')",
            (f"2026-{1 + day // 28:02d}-{1 + day % 28:02d}", f"CORNER MARKET #{400 + day:04d}"),
        ).lastrowid


def _sorted_names(profile) -> dict[str, int]:
    with profile.read() as connection:
        choices = records.read_choices(connection)
        rows = connection.execute("SELECT * FROM transactions").fetchall()
    found: dict[str, int] = {}
    for row in rows:
        category = categories.sort(row, choices).category
        name = category.name if category else "To sort"
        found[name] = found.get(name, 0) + 1
    return found


def test_vendor_rule_applies_every_time(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        supplies = _category(connection, "Personal supplies")
        groceries = _category(connection, "Groceries")
        dining = _category(connection, "Dining out")
    records.match_label(profile, "GENERAL_MERCHANDISE_SUPERSTORES", supplies)
    visits = [_corner_market(profile, day) for day in range(24)]
    records.set_transaction_category(profile, visits[5], dining, False, DAY)
    assert _sorted_names(profile) == {"Personal supplies": 23, "Dining out": 1}

    # Every time for Corner Market: the reach is told first, then the rule is saved.
    assert records.rule_reach(profile, visits[0], groceries) == 22
    records.set_transaction_category(profile, visits[0], groceries, True, DAY)
    assert _sorted_names(profile) == {"Groceries": 23, "Dining out": 1}
    # Nothing left to move.
    assert records.rule_reach(profile, visits[1], groceries) == 0

    # A later transaction.
    _corner_market(profile, 30)
    assert _sorted_names(profile) == {"Groceries": 24, "Dining out": 1}

    # The rule is removed: the bank label's match applies again.
    with profile.read() as connection:
        rule = connection.execute("SELECT id FROM vendor_rules").fetchone()["id"]
    records.remove_vendor_rule(profile, rule)
    assert _sorted_names(profile) == {"Personal supplies": 24, "Dining out": 1}
    profile.close()


def _flags_by_name(profile) -> dict[str, tuple[bool, bool]]:
    held = settings.category_flags(profile)
    with profile.read() as connection:
        names = dict(connection.execute("SELECT id, name FROM categories").fetchall())
    return {names[one]: (flag.essential, flag.everyday) for one, flag in held.items()}


def test_essential_and_everyday(store):
    # The starting categories (requirement 11.28): 38 Essential, 30 Discretionary and 10
    # Everyday among the 68 spending categories.
    profile, _ = store.create("home", PASSWORD)
    flags = _flags_by_name(profile)
    spending = [
        name for _, counts_as, names in STARTING if counts_as == "spending" for name in names
    ]
    assert len(spending) == 68
    assert sum(flags[name][0] for name in spending) == 38
    assert sum(not flags[name][0] for name in spending) == 30
    assert sum(flags[name][1] for name in spending) == 10
    assert flags["Groceries"] == (True, True)
    assert flags["Mortgage/rent"] == (True, False)
    assert flags["Fuel"] == (True, True)
    assert flags["Dining out"] == (False, True)
    assert flags["Furniture & household"] == (False, False)

    # The owner marks Gym Essential and Pharmacy Everyday; both are kept after the profile
    # is closed and opened again, and the other flag of each stays as it was.
    with profile.read() as connection:
        gym = _category(connection, "Gym")
        pharmacy = _category(connection, "Pharmacy")
    settings.set_category_flags(profile, gym, True, None)
    settings.set_category_flags(profile, pharmacy, None, True)
    settings.set_category_flags(profile, pharmacy, False, None)
    profile.close()
    profile = store.open("home", PASSWORD)
    flags = _flags_by_name(profile)
    assert flags["Gym"] == (True, False)
    assert flags["Pharmacy"] == (False, True)

    # A category the owner adds starts Discretionary and not Everyday; renaming keeps flags.
    pets = next(i for i, (name, _, _) in enumerate(STARTING, 1) if name == "Pets")
    grooming = records.add_category(profile, pets, "Grooming")
    assert _flags_by_name(profile)["Grooming"] == (False, False)
    records.rename_category(profile, gym, "Fitness")
    assert _flags_by_name(profile)["Fitness"] == (True, False)
    # A category that does not exist is refused.
    with pytest.raises(Exception, match="does not exist"):
        settings.set_category_flags(profile, 9999, True, None)
    assert grooming in settings.category_flags(profile)
    profile.close()

    # A profile made before this change takes the written list by name (11.28).
    _layout_2_file(store, "older")
    profile = store.open("older", PASSWORD)
    flags = _flags_by_name(profile)
    assert sum(flags[name][0] for name in spending) == 38
    assert sum(flags[name][1] for name in spending) == 10
    profile.close()


def _visit(profile, vendor, category_id, day, *, import_id=None, pending=0) -> int:
    """One visit to a vendor on a December day, optionally sorted by the owner or from a file."""
    with profile.change() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO accounts (id, name, kind, currency)"
            " VALUES (1, 'Everyday', 'checking', 'USD')"
        )
        return connection.execute(
            "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
            " currency, owner_category_id, import_id, pending)"
            " VALUES (1, ?, ?, -2500, 'USD', ?, ?, ?)",
            (f"2026-12-{day:02d}", vendor, category_id, import_id, pending),
        ).lastrowid


def _a_file(profile) -> int:
    """An import record, so rows can say they came from a file."""
    with profile.change() as connection:
        return connection.execute(
            "INSERT INTO imports (account_id, first_day, last_day, transactions, imported_on)"
            " VALUES (1, '2026-01-02', '2026-01-30', 3, '2026-12-17')"
        ).lastrowid


def _from_a_file(vendor: str, import_id: int, **more) -> dict:
    return _row(vendor.upper(), import_id=import_id, **more)


def test_imported_vendor_usual_category(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        groceries = _category(connection, "Groceries")
        household = _category(connection, "Furniture & household")
        dining = _category(connection, "Dining out")
    _visit(profile, "x", None, 1)  # makes the account the visits need
    file = _a_file(profile)

    # Of 20 visits to Maple Street Market not from a file, 17 are Groceries and 3 Household.
    for day in range(20):
        _visit(profile, "MAPLE STREET MARKET", household if day < 3 else groceries, day + 1)
    # A tie: 4 and 4, the latest in Dining out.
    for day, found in enumerate([groceries, dining, groceries, dining] * 2, start=1):
        _visit(profile, "Harbor Grill", found, day)
    # Seen only in files, and a visit from a file that is the only one for its vendor.
    _visit(profile, "FILE ONLY CAFE", dining, 9, import_id=file)
    # Not posted yet, so not counted: it would have made Dining out the usual.
    for day in range(1, 4):
        _visit(profile, "Corner Bakery", dining, day, pending=1)
    _visit(profile, "Corner Bakery", groceries, 5)
    choices = _choices(profile)
    profile.close()

    assert choices.usual["maple street market"] == groceries
    assert choices.usual["harbor grill"] == dining
    assert choices.usual["corner bakery"] == groceries
    assert "file only cafe" not in choices.usual

    # An imported payment to a known vendor takes its usual category, and says so.
    found = categories.sort(_from_a_file("Maple Street Market #8841", file), choices)
    assert (found.category.id, found.source) == (groceries, categories.USUAL)
    assert found.vendor == "Maple Street Market"
    found = categories.sort(_from_a_file("Harbor Grill", file), choices)
    assert (found.category.id, found.source) == (dining, categories.USUAL)

    # A vendor seen only in files waits to be sorted.
    found = categories.sort(_from_a_file("File Only Cafe", file), choices)
    assert (found.category, found.source) == (None, categories.TO_SORT)

    # The first three steps still come first.
    found = categories.sort(_from_a_file("Maple Street Market", file, owner=dining), choices)
    assert (found.category.id, found.source) == (dining, categories.OWNER)
    ruled = categories.Choices(
        choices.categories, {"maple street market": household}, choices.label_matches, choices.usual
    )
    found = categories.sort(_from_a_file("Maple Street Market", file), ruled)
    assert (found.category.id, found.source) == (household, categories.VENDOR_RULE)
    found = categories.sort(
        _from_a_file("Maple Street Market", file, detailed="FOOD_AND_DRINK_RESTAURANT"), choices
    )
    assert (found.category.id, found.source) == (dining, categories.BANK_LABEL)

    # Plaid's rows (no file) are never given the step.
    found = categories.sort(_row("MAPLE STREET MARKET"), choices)
    assert (found.category, found.source) == (None, categories.TO_SORT)


def test_every_source_has_a_name_on_the_register():
    from household.cashflow import views

    sources = {
        categories.OWNER,
        categories.VENDOR_RULE,
        categories.BANK_LABEL,
        categories.USUAL,
        categories.TO_SORT,
    }
    assert set(views._FROM) == sources
    assert views._FROM[categories.USUAL] == "usual"
