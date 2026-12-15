"""Reading market prices during a refresh (requirements 12.1 to 12.7 and 12.43, design
Decision 2).

Tiingo fills the days no one priced. Each refresh already brings the broker's price
for every holding, so once a symbol's history is read, Tiingo is asked for it only
when a trading day on which it was held has no price from either source. `SPY`, which
no broker prices, is asked for once a day. At most 45 requests go out in any hour,
counted across refreshes by the running app.

Prices are read after every connection has been read and before anything is stored,
so that the refresh's one safety copy and one save cover them too. Reading sends GET
requests to Tiingo only; storing touches the profile only.
"""

from __future__ import annotations

import threading
from bisect import bisect_right
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from household.calculations import holdings_history as hh
from household.calculations import prices as prices_calc
from household.sources.base import CouldNotReach, Refused
from household.sources.tiingo import (
    BENCHMARK,
    KEY_REFUSED,
    NOT_FOUND,
    OVER_LIMIT,
    TiingoSource,
    stored_key,
)

# Tiingo's free tier allows 50 requests an hour; 45 leaves room to spare (12.5).
MOST_REQUESTS = 45
HOUR = timedelta(hours=1)
# How far back prices are read for a symbol never read before (12.1).
FIRST_DAYS = 730
# How long a symbol that Tiingo gave nothing for, or no prices for its missing days, waits
# before it is asked again (12.43).
WAIT_DAYS = 7
# A missing day this many days or more before the ask, with no price in Tiingo's answer,
# means Tiingo stopped pricing the symbol; a newer one may not be published yet (12.43).
PUBLISH_DAYS = 2
# Kinds of security that Tiingo's daily prices do not cover: valued at the broker's price.
UNPRICED_KINDS = {"derivative", "cryptocurrency", "fixed income", "loan"}
# Answers after which a symbol with no price held waits WAIT_DAYS.
_WAIT_AFTER = {"not_found", "read"}


def wants_market_price(security: dict) -> bool:
    """A security with a symbol that is not cash, a bond, a loan, an option or a coin (12.1)."""
    return bool(
        security.get("ticker")
        and not security.get("cash_like")
        and (security.get("kind") or "") not in UNPRICED_KINDS
    )


def symbols_to_price(connection, readings: Iterable[dict]) -> list[str]:
    """Every symbol held at any time, in the profile or in what this refresh read, and SPY."""
    found = {
        row["ticker"]
        for row in connection.execute(
            "SELECT ticker, cash_like, kind FROM securities"
            " WHERE id IN (SELECT security_id FROM positions)"
            " OR id IN (SELECT security_id FROM investment_activity)"
        )
        if wants_market_price(dict(row))
    }
    for reading in readings:
        for record in [*(reading.get("positions") or []), *(reading.get("activity") or [])]:
            security = record.get("security")
            if security and wants_market_price(security):
                found.add(security["ticker"])
    found.add(BENCHMARK)
    return sorted(found)


# -- what the profile already holds ---------------------------------------------------


@dataclass
class Known:
    """What a refresh needs from the profile to decide what to ask Tiingo for."""

    symbols: list[str]
    # By symbol: the last day with a Tiingo price.
    last_market: dict[str, str] = field(default_factory=dict)
    # By symbol: the day it was last asked for, and Tiingo's answer.
    asked: dict[str, tuple[str, str]] = field(default_factory=dict)
    # The days SPY has a price, in order, in the last FIRST_DAYS days.
    benchmark_days: list[str] = field(default_factory=list)
    # By symbol: the days it was held, in the last FIRST_DAYS days.
    held: dict[str, set[str]] = field(default_factory=dict)
    # By symbol: the days a broker priced it.
    broker: dict[str, set[str]] = field(default_factory=dict)


def _price_given(text: object) -> bool:
    try:
        return text is not None and Decimal(str(text)) > 0
    except InvalidOperation:
        return False


def _held_days(connection, first: str, last: str) -> dict[str, set[str]]:
    """By symbol, the days some investment account held it (Calc 11)."""
    book = prices_calc.load(connection)
    held: dict[str, set[str]] = {}
    for rows in hh.load(connection).values():
        history = hh.rebuild(rows, book, first, last)
        for day, quantities in zip(history.days, history.quantities, strict=False):
            for security_id, quantity in quantities.items():
                security = rows.securities.get(security_id)
                if quantity and security is not None and security.symbol:
                    held.setdefault(security.symbol, set()).add(day)
    return held


def what_is_known(connection, readings: list[dict], today: date) -> Known:
    """Read, from the profile and from this refresh's readings, what Decision 2 needs."""
    first = (today - timedelta(days=FIRST_DAYS)).isoformat()
    known = Known(symbols_to_price(connection, readings))
    known.last_market = {
        row[0]: row[1]
        for row in connection.execute("SELECT symbol, MAX(on_date) FROM prices GROUP BY symbol")
    }
    known.asked = {
        row[0]: (row[1], row[2])
        for row in connection.execute("SELECT symbol, read_on, outcome FROM price_reads")
    }
    known.benchmark_days = [
        row[0]
        for row in connection.execute(
            "SELECT on_date FROM prices WHERE symbol = ? AND on_date >= ? ORDER BY on_date",
            (BENCHMARK, first),
        )
    ]
    for symbol, on in connection.execute(
        "SELECT securities.ticker, COALESCE(positions.price_on, positions.on_date)"
        " FROM positions JOIN securities ON securities.id = positions.security_id"
        " WHERE positions.price IS NOT NULL AND securities.ticker IS NOT NULL"
        " UNION ALL"
        " SELECT securities.ticker, investment_activity.on_date"
        " FROM investment_activity JOIN securities"
        " ON securities.id = investment_activity.security_id"
        " WHERE investment_activity.price IS NOT NULL"
        " AND CAST(investment_activity.price AS REAL) > 0 AND securities.ticker IS NOT NULL"
    ):
        known.broker.setdefault(symbol, set()).add(on)
    for reading in readings:
        for record in reading.get("positions") or []:
            security = record.get("security") or {}
            if security.get("ticker") and _price_given(record.get("price")):
                on = record.get("price_on") or today.isoformat()
                known.broker.setdefault(security["ticker"], set()).add(on)
        for record in reading.get("activity") or []:
            security = record.get("security") or {}
            if security.get("ticker") and _price_given(record.get("price")) and record.get("on"):
                known.broker.setdefault(security["ticker"], set()).add(record["on"])
    known.held = _held_days(connection, first, today.isoformat())
    return known


# -- which days are missing -------------------------------------------------------------


def trading_days(benchmark_days: Iterable[str], today: date) -> list[str]:
    """The days SPY has a price, then the weekdays after its last price, before today."""
    days = sorted({day for day in benchmark_days if day <= today.isoformat()})
    on = (
        date.fromisoformat(days[-1]) + timedelta(days=1)
        if days
        else today - timedelta(days=FIRST_DAYS)
    )
    while on < today:
        if on.weekday() < 5:
            days.append(on.isoformat())
        on += timedelta(days=1)
    return days


def missing_days(symbol: str, known: Known, trading: list[str]) -> list[str]:
    """The trading days after the symbol's last market price on which it was held and no
    one priced it (12.4).

    A price covers the trading day it is dated on, or the trading day before it when it
    is dated on a day the market was closed. Days on or before the last market price were
    asked for already, so a day Tiingo had no price for is not asked for again.
    """
    after = known.last_market.get(symbol, "")
    held = known.held.get(symbol, set())
    candidates = [day for day in trading if day > after and day in held]
    if not candidates:
        return []
    covered = set()
    for priced in known.broker.get(symbol, ()):
        at = bisect_right(trading, priced)
        if at:
            covered.add(trading[at - 1])
    return [day for day in candidates if day not in covered]


# -- the hourly count -------------------------------------------------------------------


class Budget:
    """The Tiingo requests sent in the last hour, counted by the running app (12.5).

    Kept in memory only, so the profile's layout does not change. After a restart the
    count starts empty; if Tiingo then answers 429, the refresh stops all the same.
    """

    def __init__(self) -> None:
        self._sent: list[datetime] = []
        self._closed_until: datetime | None = None
        self._lock = threading.Lock()

    def _drop_old(self, now: datetime) -> None:
        self._sent = [at for at in self._sent if now - at < HOUR]

    def room(self, now: datetime) -> int:
        with self._lock:
            if self._closed_until is not None and now < self._closed_until:
                return 0
            self._drop_old(now)
            return max(0, MOST_REQUESTS - len(self._sent))

    def spend(self, now: datetime) -> None:
        with self._lock:
            self._sent.append(now)

    def close_for_an_hour(self, now: datetime) -> None:
        with self._lock:
            self._closed_until = now + HOUR

    def opens_at(self, now: datetime) -> datetime:
        """The time after which a refresh can ask again."""
        with self._lock:
            if self._closed_until is not None and now < self._closed_until:
                return self._closed_until
            self._drop_old(now)
            return min(self._sent) + HOUR if self._sent else now


# -- reading ------------------------------------------------------------------------------


@dataclass
class _Ask:
    symbol: str
    start: date
    end: date


def read(
    known: Known,
    today: date,
    now: datetime,
    budget: Budget | None = None,
    key: str | None = None,
) -> dict:
    """Ask Tiingo for what Decision 2 says is due. Nothing is stored here.

    Returns {"prices": {symbol: [records]}, "outcomes": {symbol: outcome}, "message": text,
    "requests": n, "left": n, "after": datetime or None, "not_found": [symbols]}.
    """
    key = key if key is not None else stored_key()
    budget = budget if budget is not None else Budget()
    reading: dict = {
        "prices": {},
        "outcomes": {},
        "requests": 0,
        "left": 0,
        "after": None,
        "not_found": [],
    }
    if not key:
        reading["message"] = (
            "Market prices were not read: no Tiingo key is held on this PC. "
            "Values use the broker's prices."
        )
        return reading
    on = today.isoformat()

    def due(symbol: str) -> bool:
        last_on, outcome = known.asked.get(symbol, (None, None))
        if last_on == on:
            return False
        if symbol not in known.last_market and last_on and outcome in _WAIT_AFTER:
            return (today - date.fromisoformat(last_on)).days >= WAIT_DAYS
        return True

    def _no_prices_lately(symbol: str, first_missing: str) -> bool:
        """Asked for within WAIT_DAYS, PUBLISH_DAYS or more after the first missing day,
        and Tiingo's answer brought no price for it: Tiingo has stopped pricing it (12.43)."""
        last_on, outcome = known.asked.get(symbol, (None, None))
        return (
            last_on is not None
            and outcome == "read"
            and (date.fromisoformat(last_on) - date.fromisoformat(first_missing)).days
            >= PUBLISH_DAYS
            and (today - date.fromisoformat(last_on)).days < WAIT_DAYS
        )

    # Symbols never read come first, then SPY (12.5).
    first: list[_Ask] = [
        _Ask(symbol, today - timedelta(days=FIRST_DAYS), today)
        for symbol in known.symbols
        if symbol not in known.last_market and due(symbol)
    ]
    if BENCHMARK in known.last_market and due(BENCHMARK):
        start = date.fromisoformat(known.last_market[BENCHMARK]) + timedelta(days=1)
        if start <= today:
            first.append(_Ask(BENCHMARK, start, today))

    def gaps() -> list[_Ask]:
        """Then the symbols with a missing day, the oldest missing day first (12.4)."""
        new_days = (record["on"] for record in reading["prices"].get(BENCHMARK, []))
        trading = trading_days([*known.benchmark_days, *new_days], today)
        found = []
        for symbol in known.symbols:
            if symbol == BENCHMARK or symbol not in known.last_market or not due(symbol):
                continue
            missing = missing_days(symbol, known, trading)
            if missing and not _no_prices_lately(symbol, missing[0]):
                found.append((missing[0], symbol, missing[-1]))
        return [
            _Ask(symbol, date.fromisoformat(start), date.fromisoformat(end))
            for start, symbol, end in sorted(found)
        ]

    source = TiingoSource(key)
    stopped, left = _send(first, source, reading, budget, now)
    if stopped is None and left == 0:
        stopped, left = _send(gaps(), source, reading, budget, now)
    elif stopped != KEY_REFUSED:
        left += len(gaps())
    reading["left"] = left
    reading["message"] = _message(reading, stopped)
    return reading


def _send(
    asks: list[_Ask], source: TiingoSource, reading: dict, budget: Budget, now: datetime
) -> tuple[str | None, int]:
    """Send the asks in order until one stops the reading. Returns why, and how many are
    left."""
    for number, ask in enumerate(asks):
        if budget.room(now) == 0:
            reading["after"] = budget.opens_at(now)
            return None, len(asks) - number
        budget.spend(now)
        reading["requests"] += 1
        try:
            reading["prices"][ask.symbol] = source.fetch_daily_prices(
                ask.symbol, ask.start, ask.end
            )
            reading["outcomes"][ask.symbol] = "read"
        except CouldNotReach:
            return "UNREACHABLE", len(asks) - number
        except Refused as error:
            if error.code == KEY_REFUSED:
                reading["prices"], reading["outcomes"] = {}, {}
                return KEY_REFUSED, 0
            if error.code == OVER_LIMIT:
                budget.close_for_an_hour(now)
                reading["after"] = budget.opens_at(now)
                return OVER_LIMIT, len(asks) - number
            reading["outcomes"][ask.symbol] = "not_found" if error.code == NOT_FOUND else "refused"
            if error.code == NOT_FOUND:
                reading["not_found"].append(ask.symbol)
    return None, 0


_STOPPED = {
    "UNREACHABLE": "Tiingo could not be reached, so the prices held are unchanged.",
    KEY_REFUSED: "Tiingo refused the key, so no prices were read.",
    OVER_LIMIT: "Tiingo's free limit was reached.",
}


def clock(at: datetime) -> str:
    """A time as this PC shows it, hours and minutes."""
    return at.astimezone().strftime("%H:%M")


def _message(reading: dict, stopped: str | None) -> str:
    read_count = sum(1 for outcome in reading["outcomes"].values() if outcome == "read")
    parts = [f"Market prices: {read_count} symbol{'s' if read_count != 1 else ''} read"]
    if reading["not_found"]:
        parts.append(
            f"{len(reading['not_found'])} not known to Tiingo ({', '.join(reading['not_found'])})"
        )
    refused = [symbol for symbol, outcome in reading["outcomes"].items() if outcome == "refused"]
    if refused:
        parts.append(f"{len(refused)} refused ({', '.join(refused)})")
    if reading["left"]:
        if reading["after"] is not None:
            parts.append(f"{reading['left']} left for a refresh after {clock(reading['after'])}")
        else:
            parts.append(f"{reading['left']} left for the next refresh")
    text = ", ".join(parts) + "."
    return f"{text} {_STOPPED[stopped]}" if stopped else text


def store(connection, reading: dict, today: date) -> int:
    """Write what was read: one record per symbol per day, the later figures kept (12.7).

    Returns how many records were written or changed.
    """
    written = 0
    for symbol, records in reading["prices"].items():
        for record in records:
            values = (record["close"], record["adj_close"], record["split_factor"])
            existing = connection.execute(
                "SELECT close, adj_close, split_factor FROM prices"
                " WHERE symbol = ? AND on_date = ?",
                (symbol, record["on"]),
            ).fetchone()
            if existing is not None and tuple(existing) == values:
                continue
            connection.execute(
                "INSERT INTO prices (symbol, on_date, close, adj_close, split_factor)"
                " VALUES (?, ?, ?, ?, ?) ON CONFLICT (symbol, on_date) DO UPDATE SET"
                " close = excluded.close, adj_close = excluded.adj_close,"
                " split_factor = excluded.split_factor",
                (symbol, record["on"], *values),
            )
            written += 1
    for symbol, outcome in reading["outcomes"].items():
        connection.execute(
            "INSERT INTO price_reads (symbol, read_on, outcome) VALUES (?, ?, ?)"
            " ON CONFLICT (symbol) DO UPDATE SET read_on = excluded.read_on,"
            " outcome = excluded.outcome",
            (symbol, today.isoformat(), outcome),
        )
        written += 1
    return written
