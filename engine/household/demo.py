"""The synthetic demo profile (requirement 3.5).

Everything here is invented: the institutions, the accounts, the securities and
every figure. The same seed number always produces the same data, so tests and
screenshots are stable and safe to publish. The demo has no connection to any
outside service and can take none.
"""

from __future__ import annotations

import calendar
import random
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal

from household.calculations.holdings_history import worth
from household.calculations.prices import Series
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
# Months of Everyday Checking before the demo's 18, added as if from a bank's file, so that
# Settings > History shows an import (statement-import design Decision 9).
IMPORT_MONTHS = 6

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
# A busy Saturday in the demo's last month, so the calendar's day list has a full day to
# show (requirement 11.29): known shops at amounts inside their usual ranges.
_BUSY_SATURDAY = date(2026, 12, 5)
_BUSY_SHOPPING = [
    ("Greenfield Grocery", 6412, "groceries"),
    ("Noodle Garden", 4860, "dining"),
    ("Sunrise Bagels", 975, "dining"),
    ("Blue Door Cafe", 1425, "dining"),
    ("Harbor Tacos", 2210, "dining"),
    ("Summit Fuel", 4118, "fuel"),
    ("Lantern Books", 2247, _SHOPS["Lantern Books"]),
    ("Trail Outfitters", 5840, _SHOPS["Trail Outfitters"]),
    ("Northside Pharmacy", 1863, _SHOPS["Northside Pharmacy"]),
    ("Pine & Oak Hardware", 3389, _SHOPS["Pine & Oak Hardware"]),
]

CHECKING, SAVINGS, CARD, INVESTMENT, LOAN, BROKERAGE = 1, 2, 3, 4, 5, 6
# A second card, with its own due date, so that Debts lists two (design Decision 10).
STORE_CARD = 7
_STORE_CARD_OWED = 18640
BANK, CARD_ISSUER, BROKER = "Lakeshore Bank", "Summit Card Services", "Northfield Investments"
# The day of each month on which a balance and the positions are recorded.
RECORD_DAY = 20
MORTGAGE_PAYMENT = 161247
_MORTGAGE_START = 28450000
_MORTGAGE_RATE = "3.625"  # percent a year
# Daily prices reach this many days back from the last day, for the two-year views.
PRICE_DAYS = 730
# ticker, name, kind, cash-like, price two years before the last day, drift a year,
# largest daily move in hundredths of a percent. Every one is invented.
_SECURITIES = [
    ("NFTSX", "Northfield Total Stock Index", "mutual fund", 0, "104.20", "0.12", 80),
    ("NFINX", "Northfield International Index", "mutual fund", 0, "29.80", "0.07", 85),
    ("NFBND", "Northfield Bond Index", "mutual fund", 0, "10.31", "0.02", 25),
    ("NFSCV", "Northfield Small Cap Value ETF", "etf", 0, "58.60", "0.09", 110),
    ("NFMMX", "Northfield Money Market", "cash", 1, "1", "0", 0),
    ("HRBR", "Harbor Rail Company", "equity", 0, "42.00", "0.28", 150),
    ("LNTR", "Lantern Robotics", "equity", 0, "18.50", "0.35", 180),
    ("MPLF", "Maple Foods", "equity", 0, "61.00", "0.06", 110),
    ("SMTS", "Summit Solar", "equity", 0, "27.40", "-0.22", 170),
    ("CLWP", "Clearwater Pharma", "equity", 0, "88.00", "-0.15", 150),
    ("GRNS", "Granite Software", "equity", 0, "70.00", "0.40", 160),
]
_SECURITY_ID = {ticker: number for number, (ticker, *_) in enumerate(_SECURITIES, start=1)}
# What the owner has set each fund to be in, so Holdings shows the finer kinds (12.60).
_FUND_KINDS = {
    "NFTSX": "us_stocks",
    "NFINX": "international_stocks",
    "NFBND": "bonds",
    "NFSCV": "us_stocks",
}
_CASH_FUND = _SECURITY_ID["NFMMX"]
# The S&P 500 fund: priced, for the comparison, but not held.
_MARKET_FUND = ("SPY", "470.00", "0.11", 90)
# An invented 3-for-1 split, which only the prices report, as Tiingo would.
_SPLIT = ("GRNS", date(2026, 4, 15), Decimal(3))
# What each account held before the demo's 18 months of activity: shares, and cash.
_HELD_BEFORE = {
    INVESTMENT: ({"NFTSX": "160", "NFINX": "420", "NFBND": "1500", "NFSCV": "90"}, 412000),
    BROKERAGE: ({"NFTSX": "40", "MPLF": "60"}, 2500000),
}
# The Retirement Account's buys each month, in cents, paid for by a contribution.
_MONTHLY = {"NFTSX": 30000, "NFINX": 10000, "NFBND": 7500, "NFSCV": 2500}
# Trades on set days: (day, account, buy / sell / transfer, ticker, shares).
_TRADES = [
    ("2025-07-08", BROKERAGE, "buy", "HRBR", "50"),
    ("2025-07-08", BROKERAGE, "buy", "SMTS", "120"),
    ("2025-07-22", BROKERAGE, "buy", "CLWP", "30"),
    ("2025-08-12", BROKERAGE, "buy", "GRNS", "10"),
    ("2025-08-12", BROKERAGE, "buy", "LNTR", "150"),
    ("2025-09-09", BROKERAGE, "buy", "MPLF", "40"),
    ("2025-09-23", BROKERAGE, "sell", "SMTS", "60"),
    ("2025-10-14", BROKERAGE, "buy", "HRBR", "30"),
    ("2025-10-21", INVESTMENT, "sell", "NFBND", "300"),
    ("2025-10-28", BROKERAGE, "sell", "HRBR", "20"),
    ("2025-11-10", INVESTMENT, "transfer", "NFINX", "25"),
    ("2025-11-18", BROKERAGE, "buy", "SMTS", "80"),
    ("2025-11-25", BROKERAGE, "sell", "CLWP", "15"),
    ("2025-12-16", BROKERAGE, "sell", "GRNS", "4"),
    ("2025-12-16", BROKERAGE, "sell", "NFTSX", "10"),
    ("2026-01-20", BROKERAGE, "buy", "LNTR", "100"),
    ("2026-02-10", BROKERAGE, "sell", "SMTS", "100"),
    ("2026-03-10", BROKERAGE, "buy", "CLWP", "25"),
    ("2026-03-17", INVESTMENT, "sell", "NFSCV", "30"),
    ("2026-03-24", BROKERAGE, "sell", "MPLF", "20"),
    ("2026-04-28", BROKERAGE, "sell", "HRBR", "20"),
    ("2026-05-12", BROKERAGE, "buy", "MPLF", "30"),
    ("2026-06-16", BROKERAGE, "buy", "NFTSX", "15"),
    ("2026-07-14", BROKERAGE, "sell", "HRBR", "25"),
    ("2026-08-11", BROKERAGE, "sell", "CLWP", "15"),
    ("2026-09-15", BROKERAGE, "sell", "GRNS", "9"),
    ("2026-09-22", INVESTMENT, "sell", "NFBND", "250"),
    ("2026-10-13", BROKERAGE, "sell", "LNTR", "75"),
    ("2026-11-10", BROKERAGE, "sell", "SMTS", "40"),
    ("2026-12-08", BROKERAGE, "sell", "MPLF", "20"),
]
_NAMES = {ticker: name for ticker, name, *_ in _SECURITIES}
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
    "water": ("RENT_AND_UTILITIES", "RENT_AND_UTILITIES_WATER"),
    "travel": ("TRAVEL", "TRAVEL_LODGING"),
    "repairs": ("HOME_IMPROVEMENT", "HOME_IMPROVEMENT_REPAIR_AND_MAINTENANCE"),
    "tuition": ("GENERAL_SERVICES", "GENERAL_SERVICES_EDUCATION"),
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
        # Bills less often than monthly, for Projections: water every three months, and a
        # cabin booked and the school's tuition paid each August, two bills in one month.
        if first.month in (1, 4, 7, 10):
            rows.append((CHECKING, day(10), "Riverbend Water & Sewer", -18600, "water"))
        if first.month == 8:
            rows.append((CHECKING, day(14), "Lakeview Cabin Rentals", -95000, "travel"))
            rows.append((CHECKING, day(20), "Northfield Tuition Payment", -320000, "tuition"))
        # A new roof: a one-time cost large enough to be listed on its own.
        if (first.year, first.month) == (2026, 9):
            rows.append((CHECKING, day(8), "Ridgeline Roofing", -186000, "repairs"))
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
        # Fixed amounts, drawn after the random ones so that nothing else changes.
        if first == _BUSY_SATURDAY.replace(day=1):
            for name, amount, label in _BUSY_SHOPPING:
                rows.append((CARD, _BUSY_SATURDAY, name, -amount, label))
                spent += amount

        # The card is paid in full from checking: a transfer, not spending.
        rows.append((CHECKING, day(25), "Payment to Rewards Card", -spent, "card payment"))
        rows.append((CARD, day(25), "Payment received - thank you", spent, "card payment"))
    # Nothing after the last day: this month's card payment is still to come.
    rows = [row for row in rows if row[1] <= LAST_DAY]
    rows.sort(key=lambda row: (row[1], row[0]))
    return rows


def _checking_file(rng: random.Random) -> list[tuple[date, str, int]]:
    """Everyday Checking's 6 months before the demo's own, as a bank's file gives them:
    (day, description, amount), with no bank label, so each takes its vendor's usual
    category. The card payments are in the range of the demo's own, so they stay one
    monthly payment."""
    rows: list[tuple[date, str, int]] = []
    before = _months(LAST_DAY, MONTHS)[0] - timedelta(days=1)
    for first in _months(before, IMPORT_MONTHS):
        days = _month_length(first)

        def day(number: int, first: date = first, days: int = days) -> date:
            return first + timedelta(days=min(number, days) - 1)

        month = [
            (day(1), "Paycheck - Brightwater Design", 285000),
            (day(2), "Mortgage payment - Lakeshore Bank", -MORTGAGE_PAYMENT),
            (day(5), "Transfer to savings", -40000),
            (day(12), "City Power & Light", -rng.randint(9000, 13500)),
            (day(15), "Paycheck - Brightwater Design", 285000),
            (day(18), "Clearwave Internet", -6500),
        ]
        if first.month in (1, 4, 7, 10):
            month.append((day(10), "Riverbend Water & Sewer", -18600))
        month.append((day(25), "Payment to Rewards Card", -rng.randint(90000, 150000)))
        rows += sorted(month)
    return rows


def _record_days() -> list[date]:
    """The record day of each month, or the last day when this month's comes after it."""
    return [min(first.replace(day=RECORD_DAY), LAST_DAY) for first in _months(LAST_DAY, MONTHS)]


def _price_days() -> list[date]:
    """Every weekday of the two years up to the last day."""
    first = LAST_DAY - timedelta(days=PRICE_DAYS)
    every = (first + timedelta(days=n) for n in range(PRICE_DAYS + 1))
    return [day for day in every if day.weekday() < 5]


def _prices(rng: random.Random) -> dict[str, list[tuple[str, Decimal, Decimal, Decimal]]]:
    """Each symbol's daily (day, close, adjusted close, split factor): an invented walk."""
    days = _price_days()
    walks = [(t, opening, drift, swing) for t, _, _, cash, opening, drift, swing in _SECURITIES
             if not cash] + [_MARKET_FUND]  # fmt: skip
    found = {}
    for ticker, opening, drift, swing in walks:
        price, rows = Decimal(opening), []
        daily = Decimal(drift) / 252
        for day in days:
            if rows:
                move = daily + Decimal(rng.randint(-swing, swing)) / 10000
                price = (price * (1 + move)).quantize(Decimal("0.01"))
            close, adjusted, factor = price, price, Decimal(1)
            if ticker == _SPLIT[0]:
                # Before the split a share was worth three of today's.
                if day < _SPLIT[1]:
                    close = (price * _SPLIT[2]).quantize(Decimal("0.01"))
                elif day == _SPLIT[1]:
                    factor = _SPLIT[2]
            if ticker == _MARKET_FUND[0]:
                # Its dividends, reinvested: earlier days are adjusted down a little.
                years = Decimal((LAST_DAY - day).days) / 365
                adjusted = (price * (1 - Decimal("0.014") * years)).quantize(Decimal("0.0001"))
            rows.append((day.isoformat(), close, adjusted, factor))
        found[ticker] = rows
    return found


def _investments(rng: random.Random) -> dict[str, list]:
    """The two investment accounts, day by day: activity, the positions and balance on each
    record day, and the daily prices behind them. Every share and every cent that moves is
    in the activity, so the past can be worked back exactly (Calc 11)."""
    prices = _prices(rng)
    closes = {ticker: Series.of({day: close for day, close, _, _ in rows})
              for ticker, rows in prices.items()}  # fmt: skip
    tickers = {number: ticker for ticker, number in _SECURITY_ID.items()}

    def close(ticker: str, day: date) -> Decimal:
        return closes[ticker].on_or_before(day.isoformat())

    held = {account: {_SECURITY_ID[t]: Decimal(q) for t, q in shares.items()}
            for account, (shares, _) in _HELD_BEFORE.items()}  # fmt: skip
    cash = {account: in_cash for account, (_, in_cash) in _HELD_BEFORE.items()}
    first_day = _price_days()[0]
    # Open lots, oldest first, as [shares, cost]; what was held before costs 80% of its
    # value two years back.
    lots = {
        (account, security): [[quantity, int(worth(quantity, close(tickers[security], first_day))
                                               * Decimal("0.8"))]]
        for account, shares in held.items()
        for security, quantity in shares.items()
    }  # fmt: skip

    events: list[tuple] = []  # (day, order, account, kind, ticker, shares or cents)
    record_days = _record_days()
    for month, first in enumerate(_months(LAST_DAY, MONTHS)):
        for day, order, account, kind, ticker, figure in (
            (first.replace(day=5), 0, BROKERAGE, "deposit", None, 150000),
            (first.replace(day=16), 0, INVESTMENT, "contribution", None, None),
            *((first.replace(day=16), 1, INVESTMENT, "monthly", t, c) for t, c in _MONTHLY.items()),
        ):
            events.append((day, order, account, kind, ticker, figure))
        if month % 3 == 2:
            for ticker in (*_MONTHLY, "MPLF"):
                account = BROKERAGE if ticker == "MPLF" else INVESTMENT
                events.append((first.replace(day=18), 2, account, "dividend", ticker, None))
    for on, account, kind, ticker, shares in _TRADES:
        events.append((date.fromisoformat(on), 3, account, kind, ticker, Decimal(shares)))
    events = sorted((event for event in events if event[0] <= LAST_DAY),
                    key=lambda event: (event[0], event[1], event[2], event[4] or ""))  # fmt: skip

    activity: list[dict] = []

    def record(account, day, kind, subkind, ticker, quantity, price, amount, description):
        activity.append(
            {
                "account": account,
                "security": _SECURITY_ID[ticker] if ticker else None,
                "source_id": f"demo-{len(activity) + 1:04d}",
                "on_date": day.isoformat(),
                "kind": kind,
                "subkind": subkind,
                "quantity": format(quantity, "f") if quantity is not None else None,
                "price": format(price, "f") if price is not None else None,
                "amount_minor": amount,
                "fees_minor": 0,
                "description": description,
            }
        )

    def buy(account, ticker, shares, cost):
        security = _SECURITY_ID[ticker]
        held[account][security] = held[account].get(security, Decimal(0)) + shares
        lots.setdefault((account, security), []).append([shares, cost])

    def sell(account, day, ticker, shares, price):
        security = _SECURITY_ID[ticker]
        proceeds = worth(shares, price)
        held[account][security] -= shares
        left = shares
        for lot in lots[(account, security)]:
            taken = min(left, lot[0])
            if not taken:
                continue
            part = (
                lot[1]
                if taken == lot[0]
                else int(
                    (Decimal(lot[1]) * taken / lot[0]).quantize(
                        Decimal(1), rounding=ROUND_HALF_EVEN
                    )
                )
            )
            lot[0], lot[1], left = lot[0] - taken, lot[1] - part, left - taken
        lots[(account, security)] = [lot for lot in lots[(account, security)] if lot[0] > 0]
        cash[account] += proceeds
        record(account, day, "sell", "sell", ticker, -shares, price, proceeds,
               f"Sold {_NAMES[ticker]}")  # fmt: skip

    split_pending = [True]

    def split_by(day: date) -> None:
        """The split takes effect at the start of its day."""
        if split_pending[0] and day >= _SPLIT[1]:
            split_pending[0] = False
            security = _SECURITY_ID[_SPLIT[0]]
            for owner in held:
                if security in held[owner]:
                    held[owner][security] *= _SPLIT[2]
                    for lot in lots.get((owner, security), []):
                        lot[0] *= _SPLIT[2]

    positions, balances = [], []
    pending = list(events)
    for on in record_days:
        while pending and pending[0][0] <= on:
            day, _, account, kind, ticker, figure = pending.pop(0)
            split_by(day)
            price = close(ticker, day) if ticker else None
            if kind == "deposit":
                cash[account] += figure
                record(account, day, "cash", "deposit", None, None, None, figure, "Deposit")
            elif kind == "contribution":
                total = sum(worth(_shares(c, close(t, day)), close(t, day))
                            for t, c in _MONTHLY.items())  # fmt: skip
                cash[account] += total
                record(account, day, "cash", "contribution", None, None, None, total,
                       "Contribution")  # fmt: skip
            elif kind == "monthly" or kind == "buy":
                shares = _shares(figure, price) if kind == "monthly" else figure
                cost = worth(shares, price)
                buy(account, ticker, shares, cost)
                cash[account] -= cost
                record(account, day, "buy", "buy", ticker, shares, price, -cost,
                       f"Bought {_NAMES[ticker]}")  # fmt: skip
            elif kind == "sell":
                sell(account, day, ticker, figure, price)
            elif kind == "transfer":
                # Moved in from another broker, which knew what they cost.
                buy(account, ticker, figure, int(worth(figure, price) * Decimal("0.9")))
                record(account, day, "transfer", "transfer", ticker, figure, price, 0,
                       f"Transfer in - {_NAMES[ticker]}")  # fmt: skip
            elif kind == "dividend":
                security = _SECURITY_ID[ticker]
                rate = Decimal("0.006") if ticker == "MPLF" else Decimal("0.0045")
                paid = int(worth(held[account].get(security, Decimal(0)), price) * rate)
                if not paid:
                    continue
                cash[account] += paid
                record(account, day, "cash", "dividend", ticker, None, None, paid,
                       f"Dividend - {_NAMES[ticker]}")  # fmt: skip
        split_by(on)
        for account in (INVESTMENT, BROKERAGE):
            total = cash[account]
            for security, quantity in sorted(held[account].items()):
                if not quantity:
                    continue
                price = close(tickers[security], on)
                value = worth(quantity, price)
                total += value
                positions.append(
                    {
                        "account": account,
                        "security": security,
                        "on_date": on.isoformat(),
                        "quantity": format(quantity, "f"),
                        "price": format(price, "f"),
                        "price_on": on.isoformat(),
                        "value_minor": value,
                        "cost_basis_minor": sum(lot[1] for lot in lots[(account, security)]),
                    }
                )
            positions.append(
                {
                    "account": account,
                    "security": _CASH_FUND,
                    "on_date": on.isoformat(),
                    "quantity": format(Decimal(cash[account]) / 100, "f"),
                    "price": "1",
                    "price_on": on.isoformat(),
                    "value_minor": cash[account],
                    "cost_basis_minor": cash[account],
                }
            )
            balances.append((account, on.isoformat(), total, None, None))
    price_rows = [
        (ticker, day, format(close_, "f"), format(adjusted, "f"), format(factor, "f"))
        for ticker, rows in prices.items()
        for day, close_, adjusted, factor in rows
    ]
    return {"positions": positions, "activity": activity, "balances": balances,
            "prices": price_rows}  # fmt: skip


# The homes (design Decision 10). The ZIP code 00000 and the state ZZ are not real ones.
HOME, CABIN = 1, 2
DEMO_ZIP = "00000"
_CITY, _STATE = "Exampleton", "ZZ"
_HOMES = [
    # id, name, use, street, beds, baths, square feet, bought in, value source, own value, loan
    (HOME, "Home", "primary", "100 Demo Lane", 3, "2", 1850, "2018-05", "rentcast", None, LOAN),
    (CABIN, "Cabin", "second", "8 Sample Pond Road", 2, "1", 900, "2026-03", "own", 24500000,
     None),
]  # fmt: skip
# RentCast estimates: Home's is 12 days before the last day, so a refresh would not ask.
_ESTIMATES = [
    (HOME, "2026-12-01", 43150000, 39500000, 46800000),
    (CABIN, "2026-06-15", 23200000, 21000000, 25500000),
    (CABIN, "2026-11-20", 23800000, 21500000, 26000000),
]
INDEX_FROM, INDEX_TO = date(2014, 11, 30), date(2026, 11, 30)


def _address(street: str) -> str:
    return f"{street}, {_CITY}, {_STATE} {DEMO_ZIP}"


def _home_index(rng: random.Random) -> list[tuple[str, str, str, str]]:
    """Invented monthly values for the ZIP code, from November 2014: 8% a year to 2016, then
    about 4 1/2%, with a dip in 2023, so that its 10-year stretches differ."""
    rows, value = [], Decimal(255000)
    year, month = INDEX_FROM.year, INDEX_FROM.month
    while (year, month) <= (INDEX_TO.year, INDEX_TO.month):
        end = date(year, month, calendar.monthrange(year, month)[1])
        rows.append(("zip", DEMO_ZIP, end.isoformat(), str(value.quantize(Decimal("0.0001")))))
        yearly = {2015: "0.08", 2016: "0.08", 2023: "-0.02"}.get(year, "0.045")
        wobble = Decimal(rng.randint(-40, 40)) / 10000
        value *= 1 + Decimal(yearly) / 12 + wobble
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return rows


def _shares(cents: int, price: Decimal) -> Decimal:
    """The shares a sum buys, to a thousandth."""
    return (Decimal(cents) / 100 / price).quantize(Decimal("0.001"))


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
        (BROKERAGE, "Brokerage Account", "investment", "USD", BROKER, "2217"),
        (STORE_CARD, "Store Card", "credit_card", "USD", "Pine Credit", "3381"),
    ]
    # The investment accounts' types and subtypes, as Plaid would report them.
    reported = {INVESTMENT: ("investment", "ira"), BROKERAGE: ("investment", "brokerage")}
    accounts = [(*row, *reported.get(row[0], (None, None))) for row in accounts]

    # A balance for each account on the record day of each month. For the card and the
    # loan it is what is owed, as a positive figure (Calc 3).
    record_days = _record_days()
    # Checking starts high enough that the import's 6 months, worked back, stay above zero.
    held = {CHECKING: 1648300, SAVINGS: 1164000, CARD: 0}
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
            (STORE_CARD, on.isoformat(), _STORE_CARD_OWED, 300000 - _STORE_CARD_OWED, 300000),
        ]

    # A second generator, so that the investments leave the spending above as it was.
    invested = _investments(random.Random(seed + 7919))  # noqa: S311
    last = record_days[-1]
    paid = next(row for row in reversed(spending) if row[0] == CARD and row[4] == "card payment")
    return {
        "accounts": accounts,
        "transactions": transactions,
        "balances": sorted(balances + invested["balances"], key=lambda row: (row[1], row[0])),
        "securities": [
            (number, f"demo-{ticker}", ticker, name, kind, "USD", cash_like)
            for number, (ticker, name, kind, cash_like, *_) in enumerate(_SECURITIES, start=1)
        ],
        "fund_kinds": [(_SECURITY_ID[ticker], kind, 100) for ticker, kind in _FUND_KINDS.items()],
        "positions": invested["positions"],
        "investment_activity": invested["activity"],
        "prices": invested["prices"],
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
            ),
            (
                STORE_CARD,
                _STORE_CARD_OWED,
                last.isoformat(),
                2500,
                "2027-01-08",
                _STORE_CARD_OWED,
                "2026-12-08",
                "26.99",
                "USD",
            ),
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
        "properties": [
            (
                number,
                name,
                use,
                street,
                _CITY,
                _STATE,
                DEMO_ZIP,
                beds,
                baths,
                feet,
                bought,
                source,
                own,
                loan,
                "USD",
            )
            for number, name, use, street, beds, baths, feet, bought, source, own, loan in _HOMES
        ],  # fmt: skip
        "home_estimates": [
            (number, on, _address(_HOMES[number - 1][3]), value, low, high, "USD")
            for number, on, value, low, high in _ESTIMATES
        ],
        # A third generator, so that the homes leave everything above as it was.
        "home_index": _home_index(random.Random(seed + 104729)),  # noqa: S311
        **_import(random.Random(seed + 15485863)),  # noqa: S311 - and a fourth, for the import
    }


def _import(rng: random.Random) -> dict[str, list]:
    """The demo's one import: its row in imports, and the transactions it added."""
    rows = _checking_file(rng)
    days = [posted.isoformat() for posted, _, _ in rows]
    return {
        "imports": [(1, CHECKING, min(days), max(days), len(rows), LAST_DAY.isoformat())],
        "imported": [
            (CHECKING, posted.isoformat(), description, amount, "USD", f"ofx:demo-{number:04d}", 1)
            for number, (posted, description, amount) in enumerate(rows, start=1)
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
                "INSERT INTO accounts (id, name, kind, currency, institution, mask,"
                " reported_type, reported_subtype) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                rows["accounts"],
            )
            connection.executemany(
                "INSERT INTO transactions (id, account_id, posted_on, description,"
                " amount_minor, currency, category, subcategory)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                rows["transactions"],
            )
            connection.executemany(
                "INSERT INTO imports (id, account_id, first_day, last_day, transactions,"
                " imported_on) VALUES (?, ?, ?, ?, ?, ?)",
                rows["imports"],
            )
            connection.executemany(
                "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
                " currency, source_id, import_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                rows["imported"],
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
                "INSERT INTO fund_kinds (security_id, kind, share) VALUES (?, ?, ?)",
                rows["fund_kinds"],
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
            connection.executemany(
                "INSERT INTO prices (symbol, on_date, close, adj_close, split_factor)"
                " VALUES (?, ?, ?, ?, ?)",
                rows["prices"],
            )
            connection.executemany(
                "INSERT INTO card_details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows["card_details"]
            )
            connection.execute(
                "INSERT INTO loan_details (account_id, interest_rate, next_payment_on,"
                " next_payment_minor, maturity_on, last_payment_minor, last_payment_on,"
                " currency) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                rows["loan_details"][0],
            )
            connection.executemany(
                "INSERT INTO properties (id, name, use, street, city, state, zip, beds, baths,"
                " square_feet, bought_in, value_source, own_value_minor, loan_account_id,"
                " currency) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows["properties"],
            )
            connection.executemany(
                "INSERT INTO home_estimates VALUES (?, ?, ?, ?, ?, ?, ?)", rows["home_estimates"]
            )
            connection.executemany("INSERT INTO home_index VALUES (?, ?, ?, ?)", rows["home_index"])
    finally:
        profile.close()
