"""The database layout: layout 10 (the owner's kind for each fund), and the steps up from
layouts 1 to 9."""

from household import backup, storage
from household.protection import format, locks, saving
from protection_tools import PASSWORD, TEST_COST

LAYOUT_2_TABLES = {
    "accounts",
    "balances",
    "card_details",
    "connections",
    "investment_activity",
    "loan_details",
    "positions",
    "securities",
    "transactions",
}
# Layout 3 adds the owner's groups, categories and choices (docs/cash-flow.md).
LAYOUT_3_TABLES = LAYOUT_2_TABLES | {
    "category_groups",
    "categories",
    "vendor_rules",
    "label_matches",
    "vendor_repeats",
}
# Layout 4 adds market prices and the owner's settings (docs/investments.md).
LAYOUT_4_TABLES = LAYOUT_3_TABLES | {"prices", "price_reads", "settings"}
# Layout 5 adds the owner's properties and their home values (docs/assets.md).
LAYOUT_5_TABLES = LAYOUT_4_TABLES | {"properties", "home_estimates", "home_index", "zip_metros"}
# Layouts 6 and 7 add only columns and settings rows: each loan's original amount and term
# (docs/assets.md), and each category's two flags and the assumptions (docs/projections.md).
# Layout 8 adds the imports of a bank's file, and each transaction's import
# (docs/statement-import.md). Layout 9 adds the last refresh's result
# (docs/connected-accounts.md). Layout 10 adds the owner's kind for each fund
# (docs/investments.md).
LATEST_TABLES = LAYOUT_5_TABLES | {"imports", "last_refresh", "fund_kinds"}
LATEST = 10
STARTING_RATES = {"tax.income": "22", "tax.long_term": "15", "tax.state": "5"}
# The demo profile as layout 1 held it: three accounts and their transactions.
ACCOUNTS = [
    (1, "Everyday Checking", "checking", "USD"),
    (2, "Rainy Day Savings", "savings", "USD"),
    (3, "Rewards Card", "credit_card", "USD"),
]
TRANSACTIONS = [
    (1, 1, "2026-01-01", "Paycheck - Brightwater Design", 285000, "USD"),
    (2, 1, "2026-01-02", "Rent - Willow Court Apartments", -165000, "USD"),
    (3, 2, "2026-01-05", "Transfer from checking", 40000, "USD"),
    (4, 3, "2026-01-06", "Maple Street Market", -8421, "USD"),
    (5, 3, "2026-01-25", "Payment received - thank you", 8421, "USD"),
]


def _tax_rates(settings: dict) -> dict:
    """The tax rows of the settings (layout 7 adds the projections' own rows beside them)."""
    return {key: value for key, value in settings.items() if key.startswith("tax.")}


def _tables(connection) -> set[str]:
    rows = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    return {row["name"] for row in rows}


def _layout_1_file(store, name: str) -> bytes:
    """Write a profile file whose database stopped at layout 1, as the last version made it."""
    first = storage.migrations()[0]
    assert first[0] == 1
    older = storage.open_profile()
    older.executescript(first[1].read_text(encoding="utf-8"))
    older.execute("PRAGMA user_version = 1")
    older.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", ACCOUNTS)
    older.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?)", TRANSACTIONS)
    older.commit()
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    store.folder.mkdir(parents=True, exist_ok=True)
    saving.save(store.path(name), format.write(header, data_key, older.serialize()))
    older.close()
    return store.path(name).read_bytes()


def test_a_new_profile_is_made_at_the_latest_layout(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    profile.close()


def test_a_layout_1_profile_upgrades_with_every_row_intact(store):
    before = _layout_1_file(store, "older")

    profile = store.open("older", PASSWORD)

    # A safety copy of the file as it was came first.
    (copy,) = backup.copies(store, "older")
    assert copy.path.read_bytes() == before
    assert store.path("older").read_bytes() != before, "the upgraded profile was saved"

    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        accounts = connection.execute(
            "SELECT id, name, kind, currency FROM accounts ORDER BY id"
        ).fetchall()
        assert [tuple(row) for row in accounts] == ACCOUNTS
        transactions = connection.execute(
            "SELECT id, account_id, posted_on, description, amount_minor, currency"
            " FROM transactions ORDER BY id"
        ).fetchall()
        assert [tuple(row) for row in transactions] == TRANSACTIONS
        # The new columns start empty, and nothing points at a missing row.
        assert (
            connection.execute(
                "SELECT COUNT(*) FROM accounts WHERE connection_id IS NOT NULL"
                " OR kind_set_by_owner != 0"
            ).fetchone()[0]
            == 0
        )
        pending = connection.execute("SELECT COUNT(*) FROM transactions WHERE pending")
        assert pending.fetchone()[0] == 0
        changed = connection.execute(
            "SELECT COUNT(*) FROM transactions WHERE owner_category_id IS NOT NULL"
        )
        assert changed.fetchone()[0] == 0
        typed = connection.execute("SELECT COUNT(*) FROM accounts WHERE investment_type")
        assert typed.fetchone()[0] == 0
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    # The rebuilt tables take the new kinds and keep refusing an unknown one.
    with profile.change() as connection:
        connection.execute(
            "INSERT INTO accounts (name, kind, currency) VALUES ('Brokerage', 'investment', 'USD')"
        )
    profile.close()

    # Opened again, nothing is upgraded twice.
    again = store.open("older", PASSWORD)
    assert len(backup.copies(store, "older")) == 1
    again.close()


def _layout_3_file(store, name: str) -> None:
    """Write a profile file whose database stopped at layout 3, with an investment account,
    a position and an activity item."""
    older = storage.open_profile()
    for number, script in storage.migrations():
        if number <= 3:
            older.executescript(script.read_text(encoding="utf-8"))
            older.execute(f"PRAGMA user_version = {number}")
    older.executescript(
        "INSERT INTO accounts (id, name, kind, currency, reported_type, reported_subtype)"
        " VALUES (1, 'Brokerage', 'investment', 'USD', 'investment', 'brokerage');"
        "INSERT INTO securities (id, source_id, ticker, name) VALUES (1, 's1', 'EXIDX', 'Index');"
        "INSERT INTO positions (account_id, security_id, on_date, quantity, price, value_minor)"
        " VALUES (1, 1, '2026-12-01', '12.5', '200.01', 250013);"
        "INSERT INTO investment_activity (account_id, security_id, source_id, on_date, kind,"
        " quantity, price, amount_minor) VALUES (1, 1, 'a1', '2026-11-02', 'buy', '2.5',"
        " '200', -50000);"
    )
    older.commit()
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    store.folder.mkdir(parents=True, exist_ok=True)
    saving.save(store.path(name), format.write(header, data_key, older.serialize()))
    older.close()


def test_a_layout_3_profile_gains_prices_and_the_starting_tax_rates(store):
    _layout_3_file(store, "older")

    profile = store.open("older", PASSWORD)

    assert len(backup.copies(store, "older")) == 1, "a safety copy came first"
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        position = connection.execute(
            "SELECT quantity, price, value_minor FROM positions"
        ).fetchone()
        assert tuple(position) == ("12.5", "200.01", 250013)
        activity = connection.execute(
            "SELECT quantity, price, amount_minor FROM investment_activity"
        ).fetchone()
        assert tuple(activity) == ("2.5", "200", -50000)
        account = connection.execute("SELECT investment_type FROM accounts").fetchone()
        assert account[0] is None, "the type follows the subtype until the owner sets one"
        rates = dict(connection.execute("SELECT key, value FROM settings").fetchall())
        assert _tax_rates(rates) == STARTING_RATES
        assert connection.execute("SELECT COUNT(*) FROM prices").fetchone()[0] == 0
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []

    # A type other than the two is refused.
    with profile.change() as connection:
        connection.execute("UPDATE accounts SET investment_type = 'retirement'")
    try:
        with profile.change() as connection:
            connection.execute("UPDATE accounts SET investment_type = 'savings'")
    except Exception as error:  # noqa: BLE001 - sqlite's own error
        assert "CHECK" in str(error)
    else:
        raise AssertionError("an unknown type was accepted")
    profile.close()


def _layout_4_file(store, name: str) -> None:
    """Write a profile file whose database stopped at layout 4, with an account, a price,
    a price read and a changed tax rate."""
    older = storage.open_profile()
    for number, script in storage.migrations():
        if number <= 4:
            older.executescript(script.read_text(encoding="utf-8"))
            older.execute(f"PRAGMA user_version = {number}")
    older.executescript(
        "INSERT INTO accounts (id, name, kind, currency) VALUES (1, 'Home Loan', 'loan', 'USD');"
        "INSERT INTO prices (symbol, on_date, close, adj_close, split_factor)"
        " VALUES ('EXIDX', '2026-12-11', '200.01', '199.5', '1');"
        "INSERT INTO price_reads (symbol, read_on, outcome) VALUES ('EXIDX', '2026-12-14', 'read');"
        "UPDATE settings SET value = '24' WHERE key = 'tax.income';"
    )
    older.commit()
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    store.folder.mkdir(parents=True, exist_ok=True)
    saving.save(store.path(name), format.write(header, data_key, older.serialize()))
    older.close()


def _refused(profile, statement: str, parameters=()) -> str:
    try:
        with profile.change() as connection:
            connection.execute(statement, parameters)
    except Exception as error:  # noqa: BLE001 - sqlite's own error
        return str(error)
    raise AssertionError(f"accepted: {statement} {parameters}")


def test_a_layout_4_profile_gains_the_real_estate_tables(store):
    _layout_4_file(store, "older")

    profile = store.open("older", PASSWORD)

    assert len(backup.copies(store, "older")) == 1, "a safety copy came first"
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        price = connection.execute("SELECT close, adj_close, split_factor FROM prices").fetchone()
        assert tuple(price) == ("200.01", "199.5", "1")
        read = connection.execute("SELECT symbol, read_on, outcome FROM price_reads").fetchone()
        assert tuple(read) == ("EXIDX", "2026-12-14", "read")
        rates = dict(connection.execute("SELECT key, value FROM settings").fetchall())
        assert _tax_rates(rates) == {**STARTING_RATES, "tax.income": "24"}
        for table in ("properties", "home_estimates", "home_index", "zip_metros"):
            count = connection.execute(f"SELECT COUNT(*) FROM {table}")  # noqa: S608 - fixed names
            assert count.fetchone()[0] == 0
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []

    # A property is kept as given, with its estimate and its area's index.
    insert = (
        "INSERT INTO properties (name, use, street, city, state, zip, baths, value_source,"
        " own_value_minor, loan_account_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    with profile.change() as connection:
        connection.execute(
            insert,
            (
                "Home",
                "primary",
                "12 Example Lane",
                "Springfield",
                "IL",
                "00000",
                "2.5",
                "rentcast",
                None,
                1,
            ),
        )
        connection.execute(
            "INSERT INTO home_estimates (property_id, on_date, address, value_minor, low_minor,"
            " high_minor, currency) VALUES (1, '2026-12-14', ?, 43150000, 39500000, 46800000,"
            " 'USD')",
            ("12 Example Lane, Springfield, IL 00000",),
        )
        connection.execute(
            "INSERT INTO home_index (area, region, month_end, value)"
            " VALUES ('zip', '00000', '2026-11-30', '412345.6789')"
        )
    with profile.read() as connection:
        assert connection.execute("SELECT baths FROM properties").fetchone()[0] == "2.5"
        assert connection.execute("SELECT value FROM home_index").fetchone()[0] == "412345.6789"

    # A ZIP code of 4 digits, a state of 3 letters, an unknown use or source, and an own
    # value missing when the source is the owner's own are each refused.
    good = [
        "Cabin",
        "second",
        "1 Lake Road",
        "Example Falls",
        "IL",
        "00002",
        None,
        "own",
        24500000,
        None,
    ]
    for column, bad in (
        (5, "1234"),
        (5, "0000A"),
        (4, "ILL"),
        (1, "rental"),
        (7, "zillow"),
        (8, None),
    ):
        values = list(good)
        values[column] = bad
        assert "CHECK" in _refused(profile, insert, values)
    profile.close()


def _layout_5_file(store, name: str) -> None:
    """Write a profile file whose database stopped at layout 5, with a mortgage and its
    details."""
    older = storage.open_profile()
    for number, script in storage.migrations():
        if number <= 5:
            older.executescript(script.read_text(encoding="utf-8"))
            older.execute(f"PRAGMA user_version = {number}")
    older.executescript(
        "INSERT INTO accounts (id, name, kind, currency) VALUES (1, 'Home Loan', 'loan', 'USD');"
        "INSERT INTO loan_details (account_id, interest_rate, next_payment_on,"
        " next_payment_minor, maturity_on, currency)"
        " VALUES (1, '3.25', '2027-01-02', 165000, NULL, 'USD');"
    )
    older.commit()
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    store.folder.mkdir(parents=True, exist_ok=True)
    saving.save(store.path(name), format.write(header, data_key, older.serialize()))
    older.close()


def test_a_layout_5_profile_gains_the_loan_terms(store):
    _layout_5_file(store, "older")

    profile = store.open("older", PASSWORD)

    assert len(backup.copies(store, "older")) == 1, "a safety copy came first"
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        loan = connection.execute("SELECT * FROM loan_details").fetchone()
        kept = ("interest_rate", "next_payment_on", "next_payment_minor", "maturity_on")
        assert tuple(loan[key] for key in kept) == ("3.25", "2027-01-02", 165000, None)
        assert (loan["original_minor"], loan["term_months"]) == (None, None)

    # The two are kept as whole numbers above 0.
    with profile.change() as connection:
        connection.execute("UPDATE loan_details SET original_minor = 30000000, term_months = 360")
    for column, bad in (("term_months", 0), ("term_months", "30 year"), ("original_minor", 12.5)):
        statement = f"UPDATE loan_details SET {column} = ?"  # noqa: S608 - fixed names
        assert "CHECK" in _refused(profile, statement, (bad,))
    profile.close()


def _layout_6_file(store, name: str) -> None:
    """Write a profile file whose database stopped at layout 6, with a category the owner
    added, one they renamed, and a tax rate they changed."""
    older = storage.open_profile()
    for number, script in storage.migrations():
        if number <= 6:
            older.executescript(script.read_text(encoding="utf-8"))
            older.execute(f"PRAGMA user_version = {number}")
    older.executescript(
        "INSERT INTO categories (group_id, name, position) VALUES (10, 'Grooming', 3);"
        "UPDATE categories SET name = 'Weekly shop' WHERE name = 'Groceries';"
        "UPDATE settings SET value = '24' WHERE key = 'tax.income';"
    )
    older.commit()
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    store.folder.mkdir(parents=True, exist_ok=True)
    saving.save(store.path(name), format.write(header, data_key, older.serialize()))
    older.close()


def test_a_layout_6_profile_gains_the_flags_and_the_assumptions(store):
    _layout_6_file(store, "older")

    profile = store.open("older", PASSWORD)

    assert len(backup.copies(store, "older")) == 1, "a safety copy came first"
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        flags = {
            row["name"]: (row["essential"], row["everyday"])
            for row in connection.execute("SELECT name, essential, everyday FROM categories")
        }
        # The written list's values, by name.
        assert flags["Mortgage/rent"] == (1, 0)
        assert flags["Fuel"] == (1, 1)
        assert flags["Dining out"] == (0, 1)
        assert flags["Gym"] == (0, 0)
        # A category the owner added or renamed starts Discretionary and not Everyday.
        assert flags["Grooming"] == (0, 0)
        assert flags["Weekly shop"] == (0, 0)
        # The written list: 38 Essential and 10 Everyday among the 68 spending categories
        # (the renamed one has lost its place on the list, so 37 are left).
        assert sum(one[0] for one in flags.values()) == 37
        assert sum(one[1] for one in flags.values()) == 9
        settings = dict(connection.execute("SELECT key, value FROM settings").fetchall())
        assert settings == {
            **STARTING_RATES,
            "tax.income": "24",
            "projection.return_low": "4.5",
            "projection.return_expected": "7.5",
            "projection.return_high": "9.5",
            "projection.raise": "3.5",
            "projection.inflation": "2.5",
            "projection.left_over": "cash",
        }
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []

    # A flag is 0 or 1 and nothing else.
    for column in ("essential", "everyday"):
        statement = f"UPDATE categories SET {column} = ?"  # noqa: S608 - fixed names
        assert "CHECK" in _refused(profile, statement, (2,))
    profile.close()


def test_a_new_profile_starts_with_the_written_list(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.read() as connection:
        spending = (
            "SELECT COUNT(*) FROM categories c JOIN category_groups g ON g.id = c.group_id"
            " WHERE g.counts_as = 'spending'"
        )
        assert connection.execute(spending).fetchone()[0] == 68
        assert connection.execute(spending + " AND c.essential = 1").fetchone()[0] == 38
        assert connection.execute(spending + " AND c.essential = 0").fetchone()[0] == 30
        assert connection.execute(spending + " AND c.everyday = 1").fetchone()[0] == 10
    profile.close()


def _layout_7_file(store, name: str, layout: int = 7) -> None:
    """Write a profile file whose database stopped at layout 7 (or the layout given), with one
    account and two of its transactions."""
    older = storage.open_profile()
    for number, script in storage.migrations():
        if number <= layout:
            older.executescript(script.read_text(encoding="utf-8"))
            older.execute(f"PRAGMA user_version = {number}")
    older.executemany(
        "INSERT INTO accounts (id, name, kind, currency) VALUES (?, ?, ?, ?)", ACCOUNTS[:1]
    )
    older.executemany(
        "INSERT INTO transactions (id, account_id, posted_on, description, amount_minor,"
        " currency) VALUES (?, ?, ?, ?, ?, ?)",
        TRANSACTIONS[:2],
    )
    older.commit()
    header, data_key, _ = locks.new_header(PASSWORD, TEST_COST)
    store.folder.mkdir(parents=True, exist_ok=True)
    saving.save(store.path(name), format.write(header, data_key, older.serialize()))
    older.close()


def test_a_layout_7_profile_gains_the_imports(store):
    _layout_7_file(store, "older")

    profile = store.open("older", PASSWORD)

    assert len(backup.copies(store, "older")) == 1, "a safety copy came first"
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(imports)")}
        assert columns == {
            "id",
            "account_id",
            "first_day",
            "last_day",
            "transactions",
            "imported_on",
            "balance_on",
            "file_minor",
            "worked_minor",
        }
        # Every transaction is kept, and none came from a file.
        rows = connection.execute(
            "SELECT id, account_id, posted_on, description, amount_minor, currency, import_id"
            " FROM transactions ORDER BY id"
        ).fetchall()
        assert [tuple(row)[:6] for row in rows] == TRANSACTIONS[:2]
        assert [row["import_id"] for row in rows] == [None, None]
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    profile.close()


def test_a_layout_8_profile_gains_the_last_refresh(store):
    _layout_7_file(store, "older", layout=8)

    profile = store.open("older", PASSWORD)

    assert len(backup.copies(store, "older")) == 1, "a safety copy came first"
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(last_refresh)")}
        assert columns == {"id", "at", "result"}
        assert connection.execute("SELECT COUNT(*) FROM last_refresh").fetchone()[0] == 0
        rows = connection.execute(
            "SELECT id, account_id, posted_on, description, amount_minor, currency"
            " FROM transactions ORDER BY id"
        ).fetchall()
        assert [tuple(row) for row in rows] == TRANSACTIONS[:2]
    profile.close()


def test_a_layout_9_profile_gains_the_fund_kinds(store):
    _layout_7_file(store, "older", layout=9)

    profile = store.open("older", PASSWORD)

    assert len(backup.copies(store, "older")) == 1, "a safety copy came first"
    with profile.read() as connection:
        assert storage.schema_version(connection) == LATEST
        assert _tables(connection) == LATEST_TABLES
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(fund_kinds)")}
        assert columns == {"security_id", "kind", "share"}
        assert connection.execute("SELECT COUNT(*) FROM fund_kinds").fetchone()[0] == 0
        rows = connection.execute(
            "SELECT id, account_id, posted_on, description, amount_minor, currency"
            " FROM transactions ORDER BY id"
        ).fetchall()
        assert [tuple(row) for row in rows] == TRANSACTIONS[:2]
    profile.close()
