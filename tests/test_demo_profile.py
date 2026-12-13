"""Requirements 3.5 and 8.15: the demo profile is synthetic, repeatable, and opens with a
published password."""

from datetime import date

import pytest
from household import demo
from household.protection import WrongSecret, format

TABLES = (
    "accounts", "transactions", "balances", "securities", "positions", "investment_activity",
    "card_details", "loan_details", "connections",
)


def _contents(store) -> dict[str, list[tuple]]:
    """Every row of every table, in a fixed order."""
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        with profile.read() as connection:
            return {
                table: [
                    tuple(row)
                    for row in connection.execute(f"SELECT * FROM {table} ORDER BY 1, 2, 3")  # noqa: S608
                ]
                for table in TABLES
            }
    finally:
        profile.close()


def test_seed_is_repeatable(store):
    demo.build(store, seed=1)
    first = _contents(store)
    demo.build(store, seed=1)
    second = _contents(store)
    assert first == second

    assert first["positions"] and first["balances"] and first["investment_activity"]

    demo.build(store, seed=2)
    other = _contents(store)
    for table in ("transactions", "balances", "positions", "investment_activity"):
        assert other[table] != first[table], f"a different seed gives different {table}"


def _months(days) -> set[tuple[int, int]]:
    return {(day.year, day.month) for day in map(date.fromisoformat, days)}


def test_demo_has_accounts_and_history(store):
    demo.build(store)
    held = _contents(store)
    accounts, transactions = held["accounts"], held["transactions"]
    kinds = [row[2] for row in accounts]
    assert len(accounts) >= 5
    assert kinds.count("investment") == 1 and kinds.count("loan") == 1
    assert held["connections"] == [], "the demo is connected to nothing"

    dates = [row[2] for row in transactions]
    assert len(_months(dates)) >= 12
    assert max(dates) <= demo.LAST_DAY.isoformat()
    assert all(isinstance(row[4], int) for row in transactions)
    assert {row[5] for row in transactions} == {"USD"}
    assert all(row[10] for row in transactions), "every transaction has a category"

    # At least 12 months of balance records, for every account.
    balances = held["balances"]
    for account in accounts:
        own = [row for row in balances if row[0] == account[0]]
        assert len(_months(row[1] for row in own)) >= 12, account[1]
        assert all(isinstance(row[2], int) and row[2] >= 0 for row in own), account[1]
    # A mortgage that is paid down, month by month.
    owed = [row[2] for row in balances if row[0] == demo.LOAN]
    assert owed == sorted(owed, reverse=True) and owed[0] > owed[-1]

    # The investment account: at least 4 positions on its latest day, which add up to
    # its balance, and a year of positions behind them.
    positions = held["positions"]
    latest = max(row[2] for row in positions)
    today = [row for row in positions if row[2] == latest]
    assert len(today) >= 4 and {row[0] for row in positions} == {demo.INVESTMENT}
    assert len(_months(row[2] for row in positions)) >= 12
    (balance,) = [row for row in balances if row[0] == demo.INVESTMENT and row[1] == latest]
    assert sum(row[6] for row in today) == balance[2]
    for _, _, _, quantity, price, _, value, cost, _ in today:
        assert abs(float(quantity) * float(price) * 100 - value) <= 1
        assert isinstance(cost, int) and cost > 0
    assert len(held["securities"]) == len(today)
    assert len(held["investment_activity"]) >= 12 * 4
    assert len(held["card_details"]) == 1 and len(held["loan_details"]) == 1


def test_demo_card_is_paid_in_full(store):
    """Card spending and card payments cancel out, so the generator's sums are exact."""
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as connection:
        balance = connection.execute(
            "SELECT SUM(amount_minor) FROM transactions WHERE account_id = 3"
        ).fetchone()[0]
    profile.close()
    assert balance == 0


def test_demo_opens_with_the_published_password(store, credentials):
    demo.build(store)
    assert demo.DEMO_PASSWORD == "household-demo"
    assert store.list() == ["demo"]
    assert sorted(path.name for path in store.folder.iterdir()) == ["demo.household"]

    profile = store.open("demo", "household-demo")
    with profile.read() as connection:
        assert connection.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 5
    profile.close()
    with pytest.raises(WrongSecret):
        store.open("demo", "household-demo ")

    # Its lock is the light one, and it has no Windows lock, so building it leaves
    # nothing in Credential Manager however often it is rebuilt.
    header = format.read(store.path("demo").read_bytes()).header
    lock = header["locks"]["password"]
    assert (lock["memory_kib"], lock["passes"]) == (19_456, 2)
    assert header["locks"]["windows"] is None
    assert credentials == {}

    # A demo from before profiles were encrypted is removed when the demo is rebuilt;
    # any other old database file is left alone.
    (store.folder / "demo.db").write_bytes(b"SQLite format 3\x00 the earlier demo")
    (store.folder / "old.db").write_bytes(b"SQLite format 3\x00 something else")
    demo.build(store)
    assert sorted(path.name for path in store.folder.iterdir()) == ["demo.household", "old.db"]
    store.open("demo", "household-demo").close()
