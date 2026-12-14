"""The synthetic demo profile (requirement 3.5).

Everything here is invented: the institutions, the accounts, the securities and
every figure. The same seed number always produces the same data, so tests and
screenshots are stable and safe to publish. The demo has no connection to any
outside service and can take none.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from decimal import Decimal

from household.profiles import ProfileStore
from household.protection import locks

DEMO_NAME = "demo"
# Published on purpose: the demo's data is invented, so anyone may open it.
DEMO_PASSWORD = "household-demo"  # noqa: S105
DEFAULT_SEED = 1
# A fixed last day keeps the data identical whenever it is built. It is part-way through a
# month, so that the demo has a current month with bills still to come; the engine takes it
# as today when the demo is open (`today_for`).
LAST_DAY = date(2026, 12, 13)
MONTHS = 18

_GROCERS = ["Maple Street Market", "Greenfield Grocery", "Corner Pantry"]
_DINING = ["Blue Door Cafe", "Noodle Garden", "Harbor Tacos", "Sunrise Bagels"]
# Each shop with the detailed label its bank gives. The superstore's label has no starting
# match, so its visits wait in "To sort".
_SHOPS = {
    "Pine & Oak Hardware": "HOME_IMPROVEMENT_HARDWARE",
    "Lantern Books": "GENERAL_MERCHANDISE_BOOKSTORES_AND_NEWSSTANDS",
    "Northside Pharmacy": "MEDICAL_PHARMACIES_AND_SUPPLEMENTS",
    "Trail Outfitters": "GENERAL_MERCHANDISE_SPORTING_GOODS",
    "Bigbox Superstore": "GENERAL_MERCHANDISE_SUPERSTORES",
}
_FUEL = ["Summit Fuel", "Crossroads Gas"]
# name, price, day of the month charged, detailed label
_SUBSCRIPTIONS = [
    ("Streamly", 1599, 4, "ENTERTAINMENT_TV_AND_MOVIES"),
    ("Tunebox", 1099, 17, "ENTERTAINMENT_MUSIC_AND_AUDIO"),
    ("CloudLocker", 299, 21, "GENERAL_SERVICES_OTHER_GENERAL_SERVICES"),
    ("Fit Club", 3900, 6, "PERSONAL_CARE_GYMS_AND_FITNESS_CENTERS"),
]
# A market visited every Saturday, for amounts that vary: on a rhythm, but not a bill.
_MARKET = "Saturday Farmers Market"

CHECKING, SAVINGS, CARD, INVESTMENT, LOAN = 1, 2, 3, 4, 5
BANK, CARD_ISSUER, BROKER = "Lakeshore Bank", "Summit Card Services", "Northfield Investments"
# The day of each month on which a balance and the positions are recorded.
RECORD_DAY = 20
MORTGAGE_PAYMENT = 161247
_MORTGAGE_START = 28450000
_MORTGAGE_RATE = "3.625"  # percent a year
# ticker, name, kind, cash-like, opening price in cents, cents bought each month
_SECURITIES = [
    ("NFTSX", "Northfield Total Stock Index", "mutual fund", 0, 11840, 30000),
    ("NFINX", "Northfield International Index", "mutual fund", 0, 3215, 10000),
    ("NFBND", "Northfield Bond Index", "mutual fund", 0, 1042, 7500),
    ("NFSCV", "Northfield Small Cap Value ETF", "etf", 0, 6480, 2500),
    ("NFMMX", "Northfield Money Market", "cash", 1, 100, 0),
]
_CATEGORIES = {
    "income": ("INCOME", "INCOME_WAGES"),
    "interest": ("INCOME", "INCOME_INTEREST_EARNED"),
    "mortgage": ("LOAN_PAYMENTS", "LOAN_PAYMENTS_MORTGAGE_PAYMENT"),
    "transfer out": ("TRANSFER_OUT", "TRANSFER_OUT_SAVINGS"),
    "transfer in": ("TRANSFER_IN", "TRANSFER_IN_SAVINGS"),
    "utilities": ("RENT_AND_UTILITIES", "RENT_AND_UTILITIES_GAS_AND_ELECTRICITY"),
    "internet": ("RENT_AND_UTILITIES", "RENT_AND_UTILITIES_INTERNET_AND_CABLE"),
    "groceries": ("FOOD_AND_DRINK", "FOOD_AND_DRINK_GROCERIES"),
    "dining": ("FOOD_AND_DRINK", "FOOD_AND_DRINK_RESTAURANT"),
    "fuel": ("TRANSPORTATION", "TRANSPORTATION_GAS"),
    "card payment": ("LOAN_PAYMENTS", "LOAN_PAYMENTS_CREDIT_CARD_PAYMENT"),
}


def _labels(group: str) -> tuple[str, str]:
    """The primary and detailed bank labels of a row's group. A group that is itself a
    detailed label (the shops and subscriptions) takes its primary label from it."""
    if group in _CATEGORIES:
        return _CATEGORIES[group]
    for primary in ("GENERAL_MERCHANDISE", "HOME_IMPROVEMENT", "MEDICAL", "ENTERTAINMENT",
                    "GENERAL_SERVICES", "PERSONAL_CARE"):  # fmt: skip
        if group.startswith(primary + "_"):
            return primary, group
    raise ValueError(f"No bank label for {group!r}.")


def today_for(profile_name: str, today: date) -> date:
    """The day the engine takes as today: the demo's last day for the demo profile, so that
    it always has a current month with data (design Decision 6)."""
    return LAST_DAY if profile_name == DEMO_NAME else today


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


def _spending(rng: random.Random) -> list[tuple[int, date, str, int, str]]:
    """Bank and card transactions: (account, day, description, amount, group)."""
    rows: list[tuple[int, date, str, int, str]] = []
    for first in _months(LAST_DAY, MONTHS):
        days = _month_length(first)

        def day(number: int, first: date = first, days: int = days) -> date:
            return first + timedelta(days=min(number, days) - 1)

        # Income and fixed costs, from checking.
        for payday in (1, 15):
            rows.append((CHECKING, day(payday), "Paycheck - Brightwater Design", 285000, "income"))
        rows.append(
            (CHECKING, day(2), "Mortgage payment - Lakeshore Bank", -MORTGAGE_PAYMENT, "mortgage")
        )
        rows.append((CHECKING, day(5), "Transfer to savings", -40000, "transfer out"))
        rows.append((SAVINGS, day(5), "Transfer from checking", 40000, "transfer in"))
        # Varies with the season, but within a third of the usual bill: recurring, "about".
        power = -rng.randint(9000, 13500)
        rows.append((CHECKING, day(12), "City Power & Light", power, "utilities"))
        rows.append((CHECKING, day(18), "Clearwave Internet", -6500, "internet"))
        rows.append((SAVINGS, day(days), "Interest", rng.randint(900, 1400), "interest"))

        # Everyday spending, on the card.
        spent = 0
        for name, price, charged_on, label in _SUBSCRIPTIONS:
            rows.append((CARD, day(charged_on), name, -price, label))
            spent += price
        for number in range(1, days + 1):
            if day(number).weekday() == 5:  # a Saturday
                amount = rng.randint(1800, 6400)
                rows.append((CARD, day(number), _MARKET, -amount, "groceries"))
                spent += amount
        for names, group, times, low, high in (
            (_GROCERS, "groceries", (4, 6), 3500, 14500),
            (_DINING, "dining", (4, 8), 900, 6200),
            (_FUEL, "fuel", (2, 4), 3000, 5600),
            (list(_SHOPS), "shops", (1, 4), 1200, 18000),
        ):
            for _ in range(rng.randint(*times)):
                amount = rng.randint(low, high)
                name = rng.choice(names)
                label = _SHOPS[name] if group == "shops" else group
                rows.append((CARD, day(rng.randint(1, days)), name, -amount, label))
                spent += amount

        # The card is paid in full from checking: a transfer, not spending.
        rows.append((CHECKING, day(25), "Payment to Rewards Card", -spent, "card payment"))
        rows.append((CARD, day(25), "Payment received - thank you", spent, "card payment"))
    # Nothing after the last day: this month's card payment is still to come.
    rows = [row for row in rows if row[1] <= LAST_DAY]
    rows.sort(key=lambda row: (row[1], row[0]))
    return rows


def _record_days() -> list[date]:
    """The record day of each month, or the last day when this month's comes after it."""
    return [min(first.replace(day=RECORD_DAY), LAST_DAY) for first in _months(LAST_DAY, MONTHS)]


def _investments(rng: random.Random) -> tuple[list[dict], list[dict], list[dict]]:
    """Positions on each record day, the activity behind them, and the account's balances."""
    prices = [Decimal(opening) / 100 for *_, opening, _ in _SECURITIES]
    quantities = [Decimal(0)] * len(_SECURITIES)
    costs = [0] * len(_SECURITIES)
    # What the account held before the demo's 18 months begin.
    for index, (*_, opening, monthly) in enumerate(_SECURITIES):
        opened_with = monthly * 60 if monthly else 412000
        quantities[index] = (Decimal(opened_with) / opening).quantize(Decimal("0.001"))
        costs[index] = int(opened_with * Decimal("0.82")) if monthly else opened_with
    positions, activity, balances = [], [], []
    for month, on in enumerate(_record_days()):
        bought_on = on.replace(day=min(16, on.day))
        for index, (ticker, name, _, cash_like, _, monthly) in enumerate(_SECURITIES):
            if cash_like:
                continue
            drift = Decimal(rng.randint(-380, 520)) / 10000
            prices[index] = (prices[index] * (1 + drift)).quantize(Decimal("0.01"))
            shares = (Decimal(monthly) / 100 / prices[index]).quantize(Decimal("0.001"))
            amount = int((shares * prices[index] * 100).to_integral_value())
            quantities[index] += shares
            costs[index] += amount
            activity.append(
                {
                    "account": INVESTMENT,
                    "security": index + 1,
                    "source_id": f"demo-buy-{month + 1:02d}-{ticker}",
                    "on_date": bought_on.isoformat(),
                    "kind": "buy",
                    "subkind": "buy",
                    "quantity": format(shares, "f"),
                    "price": format(prices[index], "f"),
                    "amount_minor": -amount,
                    "fees_minor": 0,
                    "description": f"Bought {name}",
                }
            )
            if month % 3 == 2:
                worth_now = quantities[index] * prices[index]
                paid = int((worth_now * Decimal("0.45")).to_integral_value())
                activity.append(
                    {
                        "account": INVESTMENT,
                        "security": index + 1,
                        "source_id": f"demo-dividend-{month + 1:02d}-{ticker}",
                        "on_date": on.replace(day=min(18, on.day)).isoformat(),
                        "kind": "cash",
                        "subkind": "dividend",
                        "quantity": None,
                        "price": None,
                        "amount_minor": paid,
                        "fees_minor": None,
                        "description": f"Dividend - {name}",
                    }
                )
        worth = 0
        for index in range(len(_SECURITIES)):
            value = int((quantities[index] * prices[index] * 100).to_integral_value())
            worth += value
            positions.append(
                {
                    "account": INVESTMENT,
                    "security": index + 1,
                    "on_date": on.isoformat(),
                    "quantity": format(quantities[index], "f"),
                    "price": format(prices[index], "f"),
                    "price_on": on.isoformat(),
                    "value_minor": value,
                    "cost_basis_minor": costs[index],
                }
            )
        balances.append((INVESTMENT, on.isoformat(), worth, None, None))
    return positions, activity, balances


def generate(seed: int = DEFAULT_SEED) -> dict[str, list]:
    """Everything the demo profile holds, as rows for each table."""
    rng = random.Random(seed)  # noqa: S311 - invented data, not security
    spending = _spending(rng)
    transactions = [
        (number, account, posted.isoformat(), description, amount, "USD", *_labels(group))
        for number, (account, posted, description, amount, group) in enumerate(spending, start=1)
    ]
    accounts = [
        (CHECKING, "Everyday Checking", "checking", "USD", BANK, "4410"),
        (SAVINGS, "Rainy Day Savings", "savings", "USD", BANK, "4428"),
        (CARD, "Rewards Card", "credit_card", "USD", CARD_ISSUER, "7702"),
        (INVESTMENT, "Retirement Account", "investment", "USD", BROKER, "0934"),
        (LOAN, "Home Loan", "loan", "USD", BANK, "5561"),
    ]

    # A balance for each account on the record day of each month. For the card and the
    # loan it is what is owed, as a positive figure (Calc 3).
    record_days = _record_days()
    held = {CHECKING: 248300, SAVINGS: 1164000, CARD: 0}
    owed = _MORTGAGE_START
    rate = Decimal(_MORTGAGE_RATE) / 1200
    balances: list[tuple] = []
    remaining = list(spending)
    for on in record_days:
        while remaining and remaining[0][1] <= on:
            account, _, _, amount, group = remaining.pop(0)
            held[account] += amount
            if group == "mortgage":
                interest = int((owed * rate).to_integral_value())
                owed -= MORTGAGE_PAYMENT - interest
        balances += [
            (CHECKING, on.isoformat(), held[CHECKING], held[CHECKING], None),
            (SAVINGS, on.isoformat(), held[SAVINGS], held[SAVINGS], None),
            (CARD, on.isoformat(), -held[CARD], 800000 + held[CARD], 800000),
            (LOAN, on.isoformat(), owed, None, None),
        ]

    # A second generator, so that the investments leave the spending above as it was.
    positions, activity, invested = _investments(random.Random(seed + 7919))  # noqa: S311
    last = record_days[-1]
    paid = next(row for row in reversed(spending) if row[0] == CARD and row[4] == "card payment")
    return {
        "accounts": accounts,
        "transactions": transactions,
        "balances": sorted(balances + invested, key=lambda row: (row[1], row[0])),
        "securities": [
            (number, f"demo-{ticker}", ticker, name, kind, "USD", cash_like)
            for number, (ticker, name, kind, cash_like, _, _) in enumerate(_SECURITIES, start=1)
        ],
        "positions": positions,
        "investment_activity": activity,
        "card_details": [
            (
                CARD,
                -held[CARD],
                last.isoformat(),
                3500,
                "2026-12-25",
                paid[3],
                paid[1].isoformat(),
                "22.49",
                "USD",
            )
        ],
        "loan_details": [
            (
                LOAN,
                _MORTGAGE_RATE,
                "2027-01-02",
                MORTGAGE_PAYMENT,
                "2050-06-02",
                MORTGAGE_PAYMENT,
                "2026-12-02",
                "USD",
            )
        ],
    }


def build(store: ProfileStore, seed: int = DEFAULT_SEED) -> None:
    """Create the demo profile afresh, replacing any earlier one. It is left closed.

    Its password is published and its lock is the light one (requirement 8.15).
    It is made without a Windows lock: with a published password it needs no
    other way in, and rebuilding it then leaves nothing behind in Credential
    Manager.
    """
    if store.exists(DEMO_NAME):
        store.delete(DEMO_NAME)
    # The demo as it was before profiles were encrypted: an ordinary database file.
    (store.folder / f"{DEMO_NAME}.db").unlink(missing_ok=True)
    rows = generate(seed)
    profile, _ = store.create(DEMO_NAME, DEMO_PASSWORD, cost=locks.LIGHT, windows=False)
    try:
        with profile.change() as connection:
            connection.executemany(
                "INSERT INTO accounts (id, name, kind, currency, institution, mask)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                rows["accounts"],
            )
            connection.executemany(
                "INSERT INTO transactions (id, account_id, posted_on, description,"
                " amount_minor, currency, category, subcategory)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                rows["transactions"],
            )
            connection.executemany(
                "INSERT INTO balances (account_id, on_date, current_minor, available_minor,"
                " limit_minor, currency) VALUES (?, ?, ?, ?, ?, 'USD')",
                rows["balances"],
            )
            connection.executemany(
                "INSERT INTO securities (id, source_id, ticker, name, kind, currency, cash_like)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                rows["securities"],
            )
            connection.executemany(
                "INSERT INTO positions (account_id, security_id, on_date, quantity, price,"
                " price_on, value_minor, cost_basis_minor, currency) VALUES"
                " (:account, :security, :on_date, :quantity, :price, :price_on,"
                " :value_minor, :cost_basis_minor, 'USD')",
                rows["positions"],
            )
            connection.executemany(
                "INSERT INTO investment_activity (account_id, security_id, source_id, on_date,"
                " kind, subkind, quantity, price, amount_minor, fees_minor, currency,"
                " description) VALUES (:account, :security, :source_id, :on_date, :kind,"
                " :subkind, :quantity, :price, :amount_minor, :fees_minor, 'USD', :description)",
                rows["investment_activity"],
            )
            connection.execute(
                "INSERT INTO card_details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows["card_details"][0],
            )
            connection.execute(
                "INSERT INTO loan_details VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows["loan_details"][0]
            )
    finally:
        profile.close()
