"""Past holdings and value (Calc 11, requirements 12.9 to 12.12 and 12.18).

Plaid gives what an account holds on the day of each refresh, and two years of the
activity that led there. The holdings of any other day are worked back from the nearest
later refresh: the shares and cash that came in after the day are taken off, and those
that left are put back. Each refresh's positions are trusted as they are, so the working
back starts again from each one and an error stays between two refreshes.

Quantities and prices are exact decimals; money is whole minor units (Calc 1).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal

from household.calculations.prices import PriceBook, holding_of, only_holdings

# What each kind of activity does (design Decision 5). Plaid's type decides the
# direction; the sign of the quantity does not, because brokers differ in it.
PUT_IN = {"contribution", "deposit"}
TAKEN_OUT = {"withdrawal"}
DIVIDENDS = {
    "dividend",
    "qualified dividend",
    "non-qualified dividend",
    "long-term capital gain",
    "short-term capital gain",
}
# Shares below 0 by less than this are rounding, set to 0 without naming them (12.52).
DUST = Decimal("0.0001")
MISMATCH = Decimal("0.01")  # a rebuilt value more than 1% from the balance is named (12.18)
# A holding more than 10% from the broker's value on a refresh day is named (12.46).
HOLDING_LIMIT = Decimal("0.10")
CENT = Decimal("0.01")


@dataclass(frozen=True)
class Security:
    id: int
    symbol: str | None
    cash_like: bool = False


@dataclass(frozen=True)
class Item:
    """One investment activity item. `amount_minor` is the cash effect: in is positive."""

    id: int
    on: str
    kind: str | None
    subkind: str | None
    security_id: int | None = None
    quantity: Decimal | None = None
    price: Decimal | None = None
    amount_minor: int | None = None


@dataclass(frozen=True)
class Effect:
    """What one item does to an account: shares in (out when negative), cash in, and
    whether it is money put in (taken out when negative) or a dividend."""

    shares: Decimal = Decimal(0)
    cash: int = 0
    put_in: int = 0
    dividend: int = 0
    listed: bool = True


@dataclass
class AccountRows:
    """Everything the profile holds about one investment account."""

    account_id: int
    securities: dict[int, Security]
    # By day of a refresh: each non-cash security's quantity, and the cash held.
    positions: dict[str, dict[int, Decimal]] = field(default_factory=dict)
    cash: dict[str, int] = field(default_factory=dict)
    items: list[Item] = field(default_factory=list)
    balances: dict[str, int] = field(default_factory=dict)
    # By day of a refresh: the broker's cost basis of each non-cash security, if given.
    costs: dict[str, dict[int, int | None]] = field(default_factory=dict)
    # By day of a refresh: the broker's value of each non-cash security, if given.
    broker_values: dict[str, dict[int, int | None]] = field(default_factory=dict)


@dataclass
class History:
    """One account, day by day from `first` to `last`."""

    account_id: int
    days: list[str]
    quantities: list[dict[int, Decimal]]
    cash: list[int]
    values: list[int | None]  # None when a holding had no price that day
    put_in: dict[str, int]  # money put in (taken out when negative), by day
    dividends: dict[str, int]
    mismatches: list[dict]  # days where the rebuilt value is far from the balance (12.18)
    unlisted: list[Item]  # items of a kind the table does not list
    # Holdings far from the broker's value on a refresh day (12.46).
    far_holdings: list[dict] = field(default_factory=list)
    # Days whose value used a holding's first known price, carried back (12.10).
    estimated: set[str] = field(default_factory=set)
    # Holdings that working back took below 0 shares, each with the latest such day (12.52).
    below_zero: list[dict] = field(default_factory=list)

    def index(self, day: str) -> int | None:
        """The place of `day`, or of the latest day before it; None before the first."""
        if not self.days or day < self.days[0]:
            return None
        start = date.fromisoformat(self.days[0])
        return min((date.fromisoformat(day) - start).days, len(self.days) - 1)

    def value_on(self, day: str) -> int | None:
        at = self.index(day)
        return None if at is None else self.values[at]

    def quantity_on(self, security_id: int, day: str) -> Decimal:
        at = self.index(day)
        return Decimal(0) if at is None else self.quantities[at].get(security_id, Decimal(0))


def minor(amount: Decimal) -> int:
    """An amount in whole units to minor units, half to even (Calc 1)."""
    return int((amount / CENT).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def worth(quantity: Decimal, price: Decimal) -> int:
    """A holding's value in minor units: rounded to the cent before any adding (12.10)."""
    return minor((quantity * price).quantize(CENT, rounding=ROUND_HALF_EVEN))


def effect(item: Item, security: Security | None, book: PriceBook) -> Effect:
    """What one item does to the account's shares and cash (design Decision 5)."""
    kind, sub = (item.kind or "").lower(), (item.subkind or "").lower()
    cash = item.amount_minor or 0
    quantity = abs(item.quantity or Decimal(0))
    in_cash = security is None or security.cash_like
    if kind in ("buy", "sell") and in_cash:
        return Effect()  # cash moving into or out of a cash fund: no change in cash held
    if kind == "buy":
        if sub == "contribution":
            # Bought with money from outside the account, as a 401(k) payroll contribution.
            return Effect(shares=quantity, put_in=abs(cash))
        return Effect(shares=quantity, cash=cash)
    if kind == "sell":
        return Effect(shares=-quantity, cash=cash)
    if kind == "cash":
        if sub in PUT_IN and not in_cash and quantity:
            # Shares put in, such as an employer's match paid in fund shares (12.51).
            return Effect(shares=quantity, put_in=abs(cash))
        if sub in PUT_IN or sub in TAKEN_OUT:
            return Effect(cash=cash, put_in=cash)
        if sub in DIVIDENDS:
            return Effect(cash=cash, dividend=cash)
        return Effect(cash=cash)
    if kind == "fee":
        return Effect(cash=cash)
    if kind == "transfer":
        if in_cash:
            moved = cash or (worth(item.quantity, item.price or Decimal(1)) if item.quantity else 0)
            return Effect(cash=moved, put_in=moved)
        if sub == "split":
            return Effect(shares=quantity)
        shares = item.quantity or Decimal(0)
        price = book.close(security.id, security.symbol, item.on)
        if price is None and item.price is not None:
            price = item.price * book.unit(security.id)  # per unit held (12.45)
        return Effect(shares=shares, put_in=worth(shares, price) if price is not None else 0)
    # A cancel, or a kind the table does not list: applied as given, and named (12.18).
    shares = Decimal(0) if in_cash else (item.quantity or Decimal(0))
    return Effect(shares=shares, cash=cash, listed=False)


def _days(first: str, last: str) -> list[str]:
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    return [(start + timedelta(days=n)).isoformat() for n in range((end - start).days + 1)]


def tiingo_splits(rows: AccountRows, book: PriceBook) -> dict[str, dict[int, Decimal]]:
    """Tiingo's splits of the securities in this account, on days Plaid reported none."""
    reported = {
        (item.on, item.security_id)
        for item in rows.items
        if (item.kind or "").lower() == "transfer" and (item.subkind or "").lower() == "split"
    }
    found: dict[str, dict[int, Decimal]] = {}
    for security in rows.securities.values():
        if security.cash_like or not security.symbol:
            continue
        for on, factor in book.splits.get(security.symbol, {}).items():
            if (on, security.id) not in reported:
                found.setdefault(on, {})[security.id] = factor
    return found


def reported_splits(
    accounts: list[tuple[AccountRows, History]], security_id: int
) -> dict[str, Decimal] | None:
    """The splits of one security that Plaid reports, by day, as the quantity after over the
    quantity before (Calc 10). None when any of them cannot be worked out: nothing held
    the day before, or the day before is outside the rebuilt history."""
    found: dict[str, Decimal] = {}
    for rows, history in accounts:
        for item in rows.items:
            if (
                item.security_id != security_id
                or (item.kind or "").lower() != "transfer"
                or (item.subkind or "").lower() != "split"
            ):
                continue
            at = history.index(item.on)
            if at is None or at == 0 or item.quantity is None:
                return None
            before = history.quantities[at - 1].get(security_id, Decimal(0))
            if before <= 0 or before + item.quantity <= 0:
                return None
            ratio = (before + item.quantity) / before
            if ratio != 1:
                found[item.on] = ratio
    return found


def rebuild(rows: AccountRows, book: PriceBook, first: str, last: str) -> History:
    """Each day's holdings, cash and value from `first` to `last` (12.9 to 12.11)."""
    days = _days(first, last)
    by_day: dict[str, list[tuple[Item, Effect]]] = {}
    put_in: dict[str, int] = {}
    dividends: dict[str, int] = {}
    unlisted = []
    for item in sorted(rows.items, key=lambda one: (one.on, one.id)):
        made = effect(item, rows.securities.get(item.security_id), book)
        by_day.setdefault(item.on, []).append((item, made))
        if made.put_in:
            put_in[item.on] = put_in.get(item.on, 0) + made.put_in
        if made.dividend:
            dividends[item.on] = dividends.get(item.on, 0) + made.dividend
        if not made.listed:
            unlisted.append(item)
    splits = tiingo_splits(rows, book)
    listing = {
        security_id: day
        for security_id, security in rows.securities.items()
        if (day := book.listing_day(security.symbol)) is not None
    }

    def shown(held: dict[int, Decimal], day: str) -> dict[int, Decimal]:
        """The holdings of a day, less the securities not yet listed (12.53)."""
        if not listing:
            return dict(held)
        return {sid: q for sid, q in held.items() if not (sid in listing and day < listing[sid])}

    estimated: set[str] = set()

    def value(held: dict[int, Decimal], cash: int, day: str) -> tuple[int | None, bool]:
        """The day's value, and whether a holding's price in it is an estimate (12.10)."""
        total, guessed = cash, False
        for security_id, quantity in held.items():
            if quantity == 0:
                continue
            security = rows.securities[security_id]
            price, estimate = book.close_known(security_id, security.symbol, day)
            if price is None:
                return None, False
            guessed = guessed or estimate
            total += worth(quantity, price)
        return total, guessed

    def known(held: dict[int, Decimal], cash: int, day: str) -> int | None:
        """The day's value when no price in it is an estimate, for the checks (12.18)."""
        found, guessed = value(shown(held, day), cash, day)
        return None if guessed else found

    def record(day: str, held: dict[int, Decimal], cash: int) -> None:
        quantities[place[day]], cash_by_day[place[day]] = shown(held, day), cash
        found, guessed = value(quantities[place[day]], cash, day)
        values[place[day]] = found
        if guessed:
            estimated.add(day)

    quantities: list[dict[int, Decimal]] = [{} for _ in days]
    cash_by_day = [0] * len(days)
    values: list[int | None] = [None] * len(days)
    mismatches = []
    far_holdings: list[dict] = []
    recorded = sorted(rows.positions)
    if not recorded or not days:
        return History(
            rows.account_id,
            days,
            quantities,
            cash_by_day,
            values,
            put_in,
            dividends,
            mismatches,
            unlisted,
        )
    place = {day: n for n, day in enumerate(days)}

    # After the last refresh: its holdings, carried forward through later splits.
    latest = recorded[-1]
    held, cash = dict(rows.positions[latest]), rows.cash.get(latest, 0)
    for day in days:
        if day <= latest:
            continue
        for security_id, factor in splits.get(day, {}).items():
            if security_id in held:
                held[security_id] *= factor
        record(day, held, cash)

    # Back from the last refresh, starting again at each earlier one.
    below: dict[int, str] = {}
    held, cash = dict(rows.positions[latest]), rows.cash.get(latest, 0)
    cursor = date.fromisoformat(latest)
    while cursor >= date.fromisoformat(first):
        day = cursor.isoformat()
        if day in rows.positions:
            if day != latest and day in rows.balances:
                _check(rows, mismatches, day, known(held, cash, day))
            held, cash = dict(rows.positions[day]), rows.cash.get(day, 0)
            _check_holdings(rows, book, far_holdings, day, held)
        elif day in rows.balances:
            _check(rows, mismatches, day, known(held, cash, day))
        if day in place:
            record(day, held, cash)
        # Undo the day: first its items, then a split that took effect that morning.
        for item, made in reversed(by_day.get(day, [])):
            if made.shares and item.security_id is not None:
                held[item.security_id] = held.get(item.security_id, Decimal(0)) - made.shares
            cash -= made.cash
        for security_id, factor in splits.get(day, {}).items():
            if security_id in held:
                held[security_id] /= factor
        cursor -= timedelta(days=1)
        # A sale never sent would leave fewer than 0 shares: none are held (12.52).
        for security_id, quantity in list(held.items()):
            if quantity >= 0:
                continue
            held[security_id] = Decimal(0)
            on = cursor.isoformat()
            if quantity < -DUST and security_id not in below and on >= first:
                below[security_id] = on
    for held_on in quantities:
        for security_id in [sid for sid, quantity in held_on.items() if quantity == 0]:
            del held_on[security_id]
    return History(
        rows.account_id,
        days,
        quantities,
        cash_by_day,
        values,
        put_in,
        dividends,
        mismatches,
        unlisted,
        far_holdings,
        estimated,
        [
            {"day": on, "security_id": security_id}
            for security_id, on in sorted(below.items(), key=lambda one: (one[1], one[0]))
        ],
    )


def _check(rows: AccountRows, mismatches: list, day: str, rebuilt: int | None) -> None:
    """Name the day when the value worked back differs from the balance by more than 1%."""
    balance = rows.balances[day]
    if rebuilt is None or balance is None:
        return
    if abs(Decimal(rebuilt - balance)) > abs(Decimal(balance)) * MISMATCH:
        mismatches.append({"day": day, "rebuilt": rebuilt, "balance": balance})


def _check_holdings(
    rows: AccountRows, book: PriceBook, far: list, day: str, held: dict[int, Decimal]
) -> None:
    """Name each holding whose value at the app's price is more than 10% from the
    broker's value for it on a refresh day (12.46)."""
    for security_id, quantity in held.items():
        broker = rows.broker_values.get(day, {}).get(security_id)
        if broker is None or quantity == 0:
            continue
        security = rows.securities[security_id]
        price = book.close(security_id, security.symbol, day)
        if price is None:
            continue
        mine = worth(quantity, price)
        if abs(Decimal(mine - broker)) > abs(Decimal(broker)) * HOLDING_LIMIT:
            far.append({"day": day, "security_id": security_id, "rebuilt": mine, "broker": broker})


def load(connection) -> dict[int, AccountRows]:
    """Every investment account of the open profile, with its rows (for Calc 11 and 13)."""
    securities = {
        row["id"]: Security(row["id"], row["ticker"], bool(row["cash_like"]))
        for row in connection.execute("SELECT id, ticker, cash_like FROM securities")
    }
    accounts: dict[int, AccountRows] = {
        row[0]: AccountRows(row[0], securities)
        for row in connection.execute(
            "SELECT id FROM accounts WHERE kind = 'investment'"
            " OR id IN (SELECT account_id FROM positions)"
            " OR id IN (SELECT account_id FROM investment_activity)"
        )
    }
    for row in connection.execute(
        "SELECT account_id, security_id, on_date, quantity, price, value_minor,"
        " cost_basis_minor FROM positions"
    ):
        rows = accounts[row["account_id"]]
        held = rows.positions.setdefault(row["on_date"], {})
        costs = rows.costs.setdefault(row["on_date"], {})
        if securities[row["security_id"]].cash_like:
            in_cash = row["value_minor"]
            if in_cash is None and row["price"] is not None:
                in_cash = worth(Decimal(row["quantity"]), Decimal(row["price"]))
            rows.cash[row["on_date"]] = rows.cash.get(row["on_date"], 0) + (in_cash or 0)
        else:
            held[row["security_id"]] = Decimal(row["quantity"])
            costs[row["security_id"]] = row["cost_basis_minor"]
            values = rows.broker_values.setdefault(row["on_date"], {})
            values[row["security_id"]] = row["value_minor"]
    only = only_holdings(connection)
    for row in connection.execute(
        "SELECT id, account_id, security_id, on_date, kind, subkind, quantity, price,"
        " amount_minor FROM investment_activity"
    ):
        accounts[row["account_id"]].items.append(
            Item(
                id=row["id"],
                on=row["on_date"],
                kind=row["kind"],
                subkind=row["subkind"],
                security_id=holding_of(
                    row["security_id"], row["account_id"], row["quantity"], only
                ),
                quantity=Decimal(row["quantity"]) if row["quantity"] is not None else None,
                price=Decimal(row["price"]) if row["price"] is not None else None,
                amount_minor=row["amount_minor"],
            )
        )
    for account_id, on, current in connection.execute(
        "SELECT account_id, on_date, current_minor FROM balances"
    ):
        if account_id in accounts and current is not None:
            accounts[account_id].balances[on] = current
    return accounts
