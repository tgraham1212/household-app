"""The price of a security on a day (Calc 10, requirements 12.7 and 12.10).

A day's price is the newest price dated on or before that day: the market
close (Tiingo, or the demo's invented prices) or the broker's own price, from a
refresh's positions or from a trade. When both are dated the same day, the
market close is used. A bond with no price on or before a day takes the broker's
first price for it. Prices are exact decimals, never floating point.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from decimal import Decimal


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

    def close(self, security_id: int, symbol: str | None, day: str) -> Decimal | None:
        """The newest price on or before a day, the market's on a tie (12.10)."""
        market = self.closes[symbol].dated_on_or_before(day) if symbol in self.closes else None
        series = self.broker.get(security_id)
        broker = series.dated_on_or_before(day) if series else None
        if market is not None and (broker is None or market[0] >= broker[0]):
            return market[1]
        if broker is not None:
            return broker[1]
        if security_id in self.bonds and series and series.values:
            return series.values[0]  # a bond's price changes little (12.10)
        return None

    def market_close(self, symbol: str, day: str) -> Decimal | None:
        series = self.closes.get(symbol)
        return series.on_or_before(day) if series else None

    def adjusted_close(self, symbol: str, day: str) -> Decimal | None:
        series = self.adjusted.get(symbol)
        return series.on_or_before(day) if series else None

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
        " UNION ALL"
        " SELECT security_id, on_date, price FROM investment_activity"
        " WHERE security_id IS NOT NULL AND price IS NOT NULL AND CAST(price AS REAL) > 0"
    ):
        broker.setdefault(security_id, {})[on] = Decimal(price)
    bonds = {
        row[0]
        for row in connection.execute("SELECT id FROM securities WHERE kind = 'fixed income'")
    }
    return PriceBook(
        closes={symbol: Series.of(days) for symbol, days in closes.items()},
        adjusted={symbol: Series.of(days) for symbol, days in adjusted.items()},
        splits=splits,
        broker={security: Series.of(days) for security, days in broker.items()},
        bonds=bonds,
    )
