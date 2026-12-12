"""The synthetic demo profile (requirement 3.5).

Everything here is invented. The same seed number always produces the same
accounts and transactions, so tests and screenshots are stable and safe to
publish.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

from household import storage
from household.profiles import ProfileStore

DEMO_NAME = "demo"
DEFAULT_SEED = 1
# A fixed last day keeps the data identical whenever it is built.
LAST_DAY = date(2026, 11, 30)
MONTHS = 18

_GROCERS = ["Maple Street Market", "Greenfield Grocery", "Corner Pantry"]
_DINING = ["Blue Door Cafe", "Noodle Garden", "Harbor Tacos", "Sunrise Bagels"]
_SHOPS = ["Pine & Oak Hardware", "Lantern Books", "Northside Pharmacy", "Trail Outfitters"]
_FUEL = ["Summit Fuel", "Crossroads Gas"]
_SUBSCRIPTIONS = [("Streamly", 1599), ("Tunebox", 1099), ("CloudLocker", 299), ("Fit Club", 3900)]


def _months(last_day: date, count: int) -> list[date]:
    """First day of each of the `count` months ending with last_day's month."""
    year, month = last_day.year, last_day.month
    firsts = []
    for _ in range(count):
        firsts.append(date(year, month, 1))
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return list(reversed(firsts))


def _month_length(first: date) -> int:
    following = date(first.year + (first.month == 12), first.month % 12 + 1, 1)
    return (following - first).days


def generate(seed: int = DEFAULT_SEED) -> tuple[list[tuple], list[tuple]]:
    """Rows for the accounts and transactions tables."""
    rng = random.Random(seed)  # noqa: S311 - invented data, not security
    checking, savings, card = 1, 2, 3
    accounts = [
        (checking, "Everyday Checking", "checking", "USD"),
        (savings, "Rainy Day Savings", "savings", "USD"),
        (card, "Rewards Card", "credit_card", "USD"),
    ]
    rows: list[tuple[int, date, str, int]] = []

    for first in _months(LAST_DAY, MONTHS):
        days = _month_length(first)

        def day(number: int, first: date = first, days: int = days) -> date:
            return first + timedelta(days=min(number, days) - 1)

        # Income and fixed costs, from checking.
        for payday in (1, 15):
            rows.append((checking, day(payday), "Paycheck - Brightwater Design", 285000))
        rows.append((checking, day(2), "Rent - Willow Court Apartments", -165000))
        rows.append((checking, day(5), "Transfer to savings", -40000))
        rows.append((savings, day(5), "Transfer from checking", 40000))
        rows.append((checking, day(12), "City Power & Light", -rng.randint(7000, 14500)))
        rows.append((checking, day(18), "Clearwave Internet", -6500))
        rows.append((savings, day(days), "Interest", rng.randint(900, 1400)))

        # Everyday spending, on the card.
        spent = 0
        for name, price in _SUBSCRIPTIONS:
            rows.append((card, day(rng.randint(3, 9)), name, -price))
            spent += price
        for _ in range(rng.randint(5, 7)):
            amount = rng.randint(3500, 14500)
            rows.append((card, day(rng.randint(1, days)), rng.choice(_GROCERS), -amount))
            spent += amount
        for _ in range(rng.randint(4, 8)):
            amount = rng.randint(900, 6200)
            rows.append((card, day(rng.randint(1, days)), rng.choice(_DINING), -amount))
            spent += amount
        for _ in range(rng.randint(2, 4)):
            amount = rng.randint(3000, 5600)
            rows.append((card, day(rng.randint(1, days)), rng.choice(_FUEL), -amount))
            spent += amount
        for _ in range(rng.randint(1, 4)):
            amount = rng.randint(1200, 18000)
            rows.append((card, day(rng.randint(1, days)), rng.choice(_SHOPS), -amount))
            spent += amount

        # The card is paid in full from checking: a transfer, not spending.
        rows.append((checking, day(25), "Payment to Rewards Card", -spent))
        rows.append((card, day(25), "Payment received - thank you", spent))

    rows.sort(key=lambda row: (row[1], row[0]))
    transactions = [
        (number, account, posted.isoformat(), description, amount, "USD")
        for number, (account, posted, description, amount) in enumerate(rows, start=1)
    ]
    return accounts, transactions


def build(store: ProfileStore, seed: int = DEFAULT_SEED) -> None:
    """Create the demo profile afresh, replacing any earlier one."""
    if store.exists(DEMO_NAME):
        store.delete(DEMO_NAME)
    accounts, transactions = generate(seed)
    connection = storage.open_profile(store.path(DEMO_NAME))
    try:
        connection.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", accounts)
        connection.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?)", transactions)
        connection.commit()
    finally:
        connection.close()
