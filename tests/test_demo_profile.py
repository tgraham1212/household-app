"""Requirements 3.5 and 8.15: the demo profile is synthetic, repeatable, and opens with a
published password."""

from datetime import date

import pytest
from household import demo
from household.protection import WrongSecret, format


def _contents(store):
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        with profile.read() as connection:
            accounts = [
                tuple(row) for row in connection.execute("SELECT * FROM accounts ORDER BY id")
            ]
            transactions = [
                tuple(row) for row in connection.execute("SELECT * FROM transactions ORDER BY id")
            ]
            return accounts, transactions
    finally:
        profile.close()


def test_seed_is_repeatable(store):
    demo.build(store, seed=1)
    first = _contents(store)
    demo.build(store, seed=1)
    second = _contents(store)
    assert first == second

    demo.build(store, seed=2)
    assert _contents(store) != first, "a different seed gives different data"


def test_demo_has_accounts_and_history(store):
    demo.build(store)
    accounts, transactions = _contents(store)
    assert len(accounts) >= 3

    dates = [date.fromisoformat(row[2]) for row in transactions]
    months = {(day.year, day.month) for day in dates}
    assert len(months) >= 12
    assert max(dates) <= demo.LAST_DAY

    assert all(isinstance(row[4], int) for row in transactions)
    assert {row[5] for row in transactions} == {"USD"}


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
        assert connection.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 3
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
