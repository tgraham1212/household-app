"""Requirements 3.5 and 8.15: the demo profile is synthetic, repeatable, and opens with a
published password."""

from datetime import date

import pytest
from household import demo
from household.calculations import categories, recurring
from household.calculations.recurring import Visit
from household.cashflow import records
from household.protection import WrongSecret, format

TABLES = (
    "accounts",
    "transactions",
    "balances",
    "securities",
    "positions",
    "investment_activity",
    "card_details",
    "loan_details",
    "connections",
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
    """Card spending and card payments cancel out in every month before the current one, so
    the generator's sums are exact; this month's payment is still to come."""
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as connection:
        before, this_month = connection.execute(
            "SELECT SUM(CASE WHEN posted_on < '2026-12-01' THEN amount_minor ELSE 0 END),"
            " SUM(CASE WHEN posted_on >= '2026-12-01' THEN amount_minor ELSE 0 END)"
            " FROM transactions WHERE account_id = 3"
        ).fetchone()
        owed = connection.execute(
            "SELECT current_minor FROM balances WHERE account_id = 3 ORDER BY on_date DESC"
        ).fetchone()[0]
    profile.close()
    assert before == 0
    assert this_month < 0 and owed == -this_month


def test_demo_shows_cash_flow(store):
    """The demo has data for each cash flow view on its last day, which the engine takes as
    today for the demo alone (design Decision 6)."""
    assert demo.LAST_DAY == date(2026, 12, 13)
    assert demo.today_for("demo", date(2027, 5, 1)) == demo.LAST_DAY
    assert demo.today_for("home", date(2027, 5, 1)) == date(2027, 5, 1)

    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as connection:
        choices = records.read_choices(connection)
        rows = connection.execute("SELECT * FROM transactions WHERE NOT pending").fetchall()
    profile.close()
    assert "2026-12-10" <= max(row["posted_on"] for row in rows) <= "2026-12-13"

    sorted_rows = [(row, categories.sort(row, choices)) for row in rows]
    visits = [
        Visit(row["id"], found.vendor, date.fromisoformat(row["posted_on"]), row["amount_minor"])
        for row, found in sorted_rows
    ]
    found = recurring.find(visits, {}, demo.LAST_DAY)
    rhythms = {item.rhythm for item in found.recurring}
    assert {"monthly", "twice_monthly"} <= rhythms
    assert "Saturday Farmers Market" in [item.vendor for item in found.to_sort]
    # Fit Club is a gym, on a fixed day: recurring every month.
    (gym,) = [item for item in found.recurring if item.vendor == "Fit Club"]
    assert gym.rhythm == "monthly" and gym.amount_minor == 3900
    gym_row = next(found for row, found in sorted_rows if row["description"] == "Fit Club")
    assert gym_row.category.name == "Gym"
    # Shops have their own labels; the superstore waits in "To sort".
    shops = {row["description"]: found for row, found in sorted_rows}
    assert shops["Pine & Oak Hardware"].category.name == "Maintenance & repairs"
    assert shops["Lantern Books"].category.name == "Books"
    assert shops["Northside Pharmacy"].category.name == "Pharmacy"
    assert shops["Trail Outfitters"].category.name == "Sports"
    assert shops["Bigbox Superstore"].category is None
    # Bills still to come this month after the last day.
    coming = [item for item in found.recurring if item.next_on.month == 12]
    assert any(item.next_on > demo.LAST_DAY for item in coming)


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
