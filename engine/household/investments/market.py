"""Reading market prices during a refresh (requirements 12.1 to 12.7, design Decision 2).

Prices are read after every connection has been read and before anything is
stored, so that the refresh's one safety copy and one save cover them too.
Reading sends GET requests to Tiingo only; storing touches the profile only.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

from household.sources.base import CouldNotReach, Refused
from household.sources.tiingo import (
    BENCHMARK,
    KEY_REFUSED,
    NOT_FOUND,
    OVER_LIMIT,
    TiingoSource,
    stored_key,
)

# Tiingo's free tier allows 50 requests an hour; 45 leaves room for a second refresh (12.5).
MOST_REQUESTS = 45
# How far back prices are read for a symbol never read before (12.1).
FIRST_DAYS = 730
# Kinds of security that Tiingo's daily prices do not cover: valued at the broker's price.
UNPRICED_KINDS = {"derivative", "cryptocurrency"}


def wants_market_price(security: dict) -> bool:
    """A security with a symbol that is not cash and not an option or a coin (12.1)."""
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


def what_is_held(connection) -> tuple[dict[str, str], dict[str, str]]:
    """For each symbol, the last day whose price is held, and the day it was last asked for."""
    last = {
        row[0]: row[1]
        for row in connection.execute("SELECT symbol, MAX(on_date) FROM prices GROUP BY symbol")
    }
    asked = dict(connection.execute("SELECT symbol, read_on FROM price_reads").fetchall())
    return last, asked


def read(
    symbols: list[str],
    last_held: dict[str, str],
    last_asked: dict[str, str],
    today: date,
    key: str | None = None,
) -> dict:
    """Ask Tiingo for the days not yet held of each symbol. Nothing is stored here.

    Returns {"prices": {symbol: [records]}, "outcomes": {symbol: outcome}, "message": text,
    "requests": n, "left": n, "not_found": [symbols]}.
    """
    key = key if key is not None else stored_key()
    reading: dict = {"prices": {}, "outcomes": {}, "requests": 0, "left": 0, "not_found": []}
    if not key:
        reading["message"] = (
            "Market prices were not read: no Tiingo key is held on this PC. "
            "Values use the broker's prices."
        )
        return reading
    on = today.isoformat()
    due = [symbol for symbol in symbols if last_asked.get(symbol) != on]
    # Symbols never asked for come first, then those asked for longest ago (Decision 2).
    due.sort(key=lambda symbol: (last_asked.get(symbol) or "", symbol))
    source = TiingoSource(key)
    stopped = None
    for number, symbol in enumerate(due):
        held = last_held.get(symbol)
        start = (
            date.fromisoformat(held) + timedelta(days=1)
            if held
            else today - timedelta(days=FIRST_DAYS)
        )
        if start > today:
            continue
        if reading["requests"] >= MOST_REQUESTS:
            reading["left"] = len(due) - number
            break
        reading["requests"] += 1
        try:
            reading["prices"][symbol] = source.fetch_daily_prices(symbol, start, today)
            reading["outcomes"][symbol] = "read"
        except CouldNotReach:
            stopped = "Tiingo could not be reached, so the prices held are unchanged."
            reading["left"] = len(due) - number
            break
        except Refused as error:
            if error.code == KEY_REFUSED:
                stopped = "Tiingo refused the key, so no prices were read."
                reading["prices"], reading["outcomes"] = {}, {}
                break
            if error.code == OVER_LIMIT:
                reading["left"] = len(due) - number
                stopped = "Tiingo's free limit was reached."
                break
            reading["outcomes"][symbol] = "not_found" if error.code == NOT_FOUND else "refused"
            if error.code == NOT_FOUND:
                reading["not_found"].append(symbol)
    reading["message"] = _message(reading, stopped)
    return reading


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
        parts.append(f"{reading['left']} left for the next refresh")
    text = ", ".join(parts) + "."
    return f"{text} {stopped}" if stopped else text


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
