"""The price of a security on a day (Calc 10, requirements 12.7 and 12.10).

A day's price is the newest price dated on or before that day: the market
close (Tiingo, or the demo's invented prices) or the broker's own price, from a
refresh's positions or from a trade. When both are dated the same day, the
market close is used. A bond with no price on or before a day takes the broker's
first price for it. Prices are exact decimals, never floating point.

The broker's prices come from positions and from buys, sells and share transfers only
(12.44): the price on a dividend or interest entry is the payment per share. Each is
turned into a price per unit held (12.45), since brokers quote a bond per 100 of its face
value: the unit is the broker's value over quantity times price, to a power of 10.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal

from household.money import minor_digits
from household.sources.tiingo import BENCHMARK

# A bond quoted per 100 of its face value, when no refresh says otherwise (12.45).
BOND_UNIT = Decimal("0.01")
# A symbol whose market prices begin this long after the benchmark's was not listed before
# them (12.53); the days cover weekends and holidays at the start of the range asked for.
LISTING_SLACK = timedelta(days=7)
# A price in today's shares is kept to this many places (Calc 10).
ADJUSTED_PLACES = Decimal("0.000001")


@dataclass
class Series:
    """Values by ISO date, kept in date order."""

    days: list[str] = field(default_factory=list)
    values: list[Decimal] = field(default_factory=list)

    @classmethod
    def of(cls, pairs: dict[str, Decimal]) -> Series:
        days = sorted(pairs)
        return cls(days, [pairs[day] for day in days])

    def on_or_before(self, day: str) -> Decimal | None:
        at = bisect_right(self.days, day)
        return self.values[at - 1] if at else None

    def dated_on_or_before(self, day: str) -> tuple[str, Decimal] | None:
        """The latest (day, value) on or before `day`."""
        at = bisect_right(self.days, day)
        return (self.days[at - 1], self.values[at - 1]) if at else None

    def first_day(self) -> str | None:
        return self.days[0] if self.days else None

    def between(self, first: str, last: str) -> list[tuple[str, Decimal]]:
        """Each (day, value) from `first` to `last`, both included."""
        start, end = bisect_left(self.days, first), bisect_right(self.days, last)
        return list(zip(self.days[start:end], self.values[start:end], strict=True))


@dataclass
class PriceBook:
    """Every price the profile holds.

    - `closes` and `adjusted`: market prices by symbol (Tiingo, or the demo's invented ones);
    - `splits`: by symbol, the days a split took effect and its factor;
    - `broker`: by security id, the broker's own prices from positions and trades;
    - `bonds`: the ids of securities of the kind `fixed income`.
    """

    closes: dict[str, Series] = field(default_factory=dict)
    adjusted: dict[str, Series] = field(default_factory=dict)
    splits: dict[str, dict[str, Decimal]] = field(default_factory=dict)
    broker: dict[int, Series] = field(default_factory=dict)
    bonds: set[int] = field(default_factory=set)
    # By security id: what a broker price is multiplied by to give a price per unit held.
    units: dict[int, Decimal] = field(default_factory=dict)

    def unit(self, security_id: int) -> Decimal:
        """A broker price times this is the price of one unit held (12.45)."""
        found = self.units.get(security_id)
        if found is not None:
            return found
        return BOND_UNIT if security_id in self.bonds else Decimal(1)

    def close(self, security_id: int, symbol: str | None, day: str) -> Decimal | None:
        """The newest price on or before a day, the market's on a tie (12.10)."""
        found = self.newest(security_id, symbol, day)
        if found is not None:
            return found
        series = self.broker.get(security_id)
        if security_id in self.bonds and series and series.values:
            return series.values[0]  # a bond's price changes little (12.10)
        return None

    def newest(self, security_id: int, symbol: str | None, day: str) -> Decimal | None:
        """The newest price dated on or before a day, the market's on a tie; None before
        the first."""
        market = self.closes[symbol].dated_on_or_before(day) if symbol in self.closes else None
        series = self.broker.get(security_id)
        broker = series.dated_on_or_before(day) if series else None
        if market is not None and (broker is None or market[0] >= broker[0]):
            return market[1]
        return broker[1] if broker is not None else None

    def close_known(
        self, security_id: int, symbol: str | None, day: str
    ) -> tuple[Decimal | None, bool]:
        """A day's price for a holding's value, and whether it is an estimate: the newest
        price on or before the day, or else its first known price (12.10). A bond's first
        broker price counts as known: a bond's price changes little."""
        found = self.close(security_id, symbol, day)
        if found is not None:
            return found, False
        first = self.first_price(security_id, symbol)
        return (first, True) if first is not None else (None, False)

    def first_price(self, security_id: int, symbol: str | None) -> Decimal | None:
        """The earliest price known for a security, market or broker, the market's on a tie."""
        market = self.closes.get(symbol) if symbol else None
        series = self.broker.get(security_id)
        candidates = []
        if market is not None and market.days:
            candidates.append((market.days[0], 0, market.values[0]))
        if series is not None and series.days:
            candidates.append((series.days[0], 1, series.values[0]))
        return min(candidates)[2] if candidates else None

    def market_close(self, symbol: str, day: str) -> Decimal | None:
        series = self.closes.get(symbol)
        return series.on_or_before(day) if series else None

    def adjusted_close(self, symbol: str, day: str) -> Decimal | None:
        series = self.adjusted.get(symbol)
        return series.on_or_before(day) if series else None

    def listing_day(self, symbol: str | None) -> str | None:
        """The day a symbol was listed: its first market close, when that comes more than 7
        days after the benchmark's first (12.53); None when nothing says so."""
        series = self.closes.get(symbol) if symbol else None
        benchmark = self.closes.get(BENCHMARK)
        if not series or not series.days or not benchmark or not benchmark.days:
            return None
        first, start = date.fromisoformat(series.days[0]), date.fromisoformat(benchmark.days[0])
        return series.days[0] if first - start > LISTING_SLACK else None

    def has_market_price(self, symbol: str | None) -> bool:
        return bool(symbol) and symbol in self.closes


def load(connection) -> PriceBook:
    """Read every price the open profile holds."""
    closes: dict[str, dict[str, Decimal]] = {}
    adjusted: dict[str, dict[str, Decimal]] = {}
    splits: dict[str, dict[str, Decimal]] = {}
    for symbol, on, close, adj, split in connection.execute(
        "SELECT symbol, on_date, close, adj_close, split_factor FROM prices"
    ):
        closes.setdefault(symbol, {})[on] = Decimal(close)
        adjusted.setdefault(symbol, {})[on] = Decimal(adj)
        if split is not None and Decimal(split) != 1:
            splits.setdefault(symbol, {})[on] = Decimal(split)
    broker: dict[int, dict[str, Decimal]] = {}
    for security_id, on, price in connection.execute(
        "SELECT security_id, COALESCE(price_on, on_date), price FROM positions"
        " WHERE price IS NOT NULL"
    ):
        broker.setdefault(security_id, {})[on] = Decimal(price)
    only = only_holdings(connection)
    for account_id, named, on, price, quantity, amount, currency in connection.execute(
        "SELECT account_id, security_id, on_date, price, quantity, amount_minor, currency"
        " FROM investment_activity WHERE (lower(kind) IN ('buy', 'sell')"
        " OR (lower(kind) = 'transfer' AND lower(COALESCE(subkind, '')) <> 'split'))"
    ):
        security_id = holding_of(named, account_id, quantity, only)
        if security_id is None:
            continue
        found = trade_price(price, quantity, amount, currency or "USD")
        if found is not None:
            broker.setdefault(security_id, {})[on] = found
    bonds = {
        row[0]
        for row in connection.execute("SELECT id FROM securities WHERE kind = 'fixed income'")
    }
    units: dict[int, Decimal] = {}
    for security_id, quantity, price, value, currency in connection.execute(
        "SELECT security_id, quantity, price, value_minor, currency FROM positions"
        " WHERE price IS NOT NULL AND value_minor IS NOT NULL ORDER BY on_date"
    ):
        found = unit_of(Decimal(quantity), Decimal(price), value, currency or "USD")
        if found is not None:
            units[security_id] = found  # the latest refresh that gives one wins
    book = PriceBook(
        closes={symbol: Series.of(days) for symbol, days in closes.items()},
        adjusted={symbol: Series.of(days) for symbol, days in adjusted.items()},
        splits=splits,
        bonds=bonds,
        units=units,
    )
    book.broker = {
        security: Series.of({on: price * book.unit(security) for on, price in days.items()})
        for security, days in broker.items()
    }
    return book


def split_adjusted(
    days: list[tuple[str, Decimal]], splits: dict[str, Decimal]
) -> list[tuple[str, Decimal]]:
    """Each (day, price) in today's shares: the price divided by the product of the factors
    of the splits dated after that day. A split's own day is already after it."""
    return [(day, split_adjust(price, day, splits)) for day, price in days]


def split_adjust(price: Decimal, day: str, splits: dict[str, Decimal]) -> Decimal:
    """One price in today's shares, to at most six decimal places."""
    ratio = Decimal(1)
    for on, factor in splits.items():
        if on > day:
            ratio *= factor
    if ratio == 1:
        return price
    adjusted = price / ratio
    if adjusted != adjusted.quantize(ADJUSTED_PLACES):
        adjusted = adjusted.quantize(ADJUSTED_PLACES, ROUND_HALF_EVEN)
    return adjusted


def only_holdings(connection) -> dict[int, int]:
    """By account, its one holding besides cash, when every refresh of it lists that one
    and no other (12.50)."""
    held: dict[int, set[int]] = {}
    for account_id, security_id in connection.execute(
        "SELECT DISTINCT positions.account_id, positions.security_id FROM positions"
        " JOIN securities ON securities.id = positions.security_id"
        " WHERE COALESCE(securities.cash_like, 0) = 0"
    ):
        held.setdefault(account_id, set()).add(security_id)
    return {account: next(iter(ids)) for account, ids in held.items() if len(ids) == 1}


def holding_of(
    security_id: int | None, account_id: int, quantity: str | None, only: dict[int, int]
) -> int | None:
    """An activity item's holding: the one it names, or else, when it carries shares, its
    account's only holding (12.50)."""
    if security_id is not None:
        return security_id
    if quantity is None or Decimal(quantity) == 0:
        return None
    return only.get(account_id)


def trade_price(
    price: str | None, quantity: str | None, amount_minor: int | None, currency: str
) -> Decimal | None:
    """A trade's price: the one given when above 0, else its amount over its shares, to
    six places (12.44); None when neither can say."""
    if price is not None and Decimal(price) > 0:
        return Decimal(price)
    if quantity is None or not amount_minor or Decimal(quantity) == 0:
        return None
    shares = abs(Decimal(quantity))
    paid = abs(Decimal(amount_minor).scaleb(-minor_digits(currency)))
    found = paid / shares
    if found != found.quantize(ADJUSTED_PLACES):
        found = found.quantize(ADJUSTED_PLACES, ROUND_HALF_EVEN)
    return found


def unit_of(quantity: Decimal, price: Decimal, value_minor: int, currency: str) -> Decimal | None:
    """The broker's value over quantity times price, to the nearest power of 10 (12.45);
    None when the figures cannot say."""
    product = quantity * price
    if product == 0 or value_minor == 0:
        return None
    ratio = abs(Decimal(value_minor).scaleb(-minor_digits(currency)) / product)
    return Decimal(1).scaleb(int(ratio.log10().to_integral_value(ROUND_HALF_EVEN)))
