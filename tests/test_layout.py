"""The database layout: layout 4 (investments), and the steps up from layouts 1 to 3."""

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
LATEST = 4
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
        assert _tables(connection) == LAYOUT_4_TABLES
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
        assert _tables(connection) == LAYOUT_4_TABLES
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
        assert _tables(connection) == LAYOUT_4_TABLES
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
        assert rates == STARTING_RATES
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
