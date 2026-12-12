"""Requirement 3.5: the demo profile is synthetic and repeatable."""

from datetime import date

from household import demo, storage


def _contents(store):
    connection = storage.open_profile(store.path(demo.DEMO_NAME))
    try:
        accounts = [tuple(row) for row in connection.execute("SELECT * FROM accounts ORDER BY id")]
        transactions = [
            tuple(row) for row in connection.execute("SELECT * FROM transactions ORDER BY id")
        ]
        return accounts, transactions
    finally:
        connection.close()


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
    connection = storage.open_profile(store.path(demo.DEMO_NAME))
    balance = connection.execute(
        "SELECT SUM(amount_minor) FROM transactions WHERE account_id = 3"
    ).fetchone()[0]
    connection.close()
    assert balance == 0
