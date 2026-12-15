"""Lots and trades (Calc 13, requirements 12.19 to 12.25).

Every share that enters an account opens a lot: a buy, a reinvested dividend, a transfer
in. A sale is matched to the earliest open lots of the same security in the same account
(first in, first out), and each part matched is one trade. The shares an account held
before its earliest activity are one "before" lot, whose cost comes from the broker's
cost basis.

A cost or a sale's proceeds split between parts is rounded half to even to the cent, the
last part taking the remainder, so the parts always add up exactly to the whole. A cost
that is not given is never guessed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal

from household.calculations.holdings_history import AccountRows, History, tiingo_splits
from household.calculations.prices import PriceBook

LONG, SHORT, UNKNOWN = "long", "short", "unknown"
BEFORE_LONG_DAYS = 365  # a sale from a "before" lot this long after its date is long term


def _part(total: int, shares: Decimal, of: Decimal) -> int:
    """`total` × shares / of, in minor units, half to even."""
    return int((Decimal(total) * shares / of).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def anniversary(bought: str) -> date:
    """One year after a buy: 28 February for a buy on 29 February (12.23)."""
    day = date.fromisoformat(bought)
    if day.month == 2 and day.day == 29:
        return date(day.year + 1, 2, 28)
    return day.replace(year=day.year + 1)


def long_term_from(bought: str) -> date:
    """The first day a sale of shares bought on `bought` is long term."""
    return anniversary(bought) + timedelta(days=1)


def term(bought: str, sold: str, before: bool = False) -> str:
    """Long or short term; a "before" lot's is not known unless clearly long (12.23, 12.24)."""
    if before:
        held = (date.fromisoformat(sold) - date.fromisoformat(bought)).days
        return LONG if held > BEFORE_LONG_DAYS else UNKNOWN
    return LONG if date.fromisoformat(sold) > anniversary(bought) else SHORT


@dataclass
class Lot:
    account_id: int
    security_id: int
    opened: str  # the day bought, or for a "before" lot the account's earliest activity
    shares: Decimal
    cost: int | None
    before: bool = False
    # A "before" lot's cost is known only at the end: the trades sold from it get theirs then.
    sold: list[Trade] = field(default_factory=list)

    @property
    def cost_per_share(self) -> Decimal | None:
        return None if self.cost is None or not self.shares else Decimal(self.cost) / self.shares


@dataclass
class Trade:
    account_id: int
    security_id: int
    bought: str
    sold: str
    shares: Decimal
    cost: int | None
    proceeds: int
    before: bool = False
    taxed: bool = True  # False in a Retirement account: no tax, whatever the term

    @property
    def term(self) -> str:
        return term(self.bought, self.sold, self.before)

    @property
    def counted_term(self) -> str:
        """The term the tax estimate uses: not known counts as short (12.24)."""
        return LONG if self.term == LONG else SHORT

    @property
    def gain(self) -> int | None:
        return None if self.cost is None else self.proceeds - self.cost

    @property
    def ratio(self) -> Decimal | None:
        """The gain over the cost (12.25)."""
        if self.cost is None or self.cost == 0:
            return None
        return Decimal(self.proceeds - self.cost) / Decimal(self.cost)

    @property
    def days_held(self) -> int:
        """Days from buy to sale; for a "before" lot, at least this many."""
        return (date.fromisoformat(self.sold) - date.fromisoformat(self.bought)).days


@dataclass
class Matched:
    lots: list[Lot]  # open lots, oldest first
    trades: list[Trade]


def _take(lot: Lot, shares: Decimal) -> int | None:
    """Take shares out of a lot; returns their cost, the lot keeping the rest exactly."""
    if lot.cost is None:
        lot.shares -= shares
        return None
    part = lot.cost if shares >= lot.shares else _part(lot.cost, shares, lot.shares)
    lot.cost -= part
    lot.shares -= shares
    return part


def match(rows: AccountRows, history: History, book: PriceBook, taxed: bool = True) -> Matched:
    """The open lots and the trades of one account (12.19 to 12.21)."""
    items = sorted(
        (item for item in rows.items if item.security_id is not None),
        key=lambda item: (item.on, item.id),
    )
    in_cash = {sid for sid, security in rows.securities.items() if security.cash_like}
    items = [item for item in items if item.security_id not in in_cash]
    open_lots: dict[int, list[Lot]] = {}
    trades: list[Trade] = []

    # The "before" lots: what was held the day before the earliest activity.
    earliest = min((item.on for item in rows.items), default=None)
    if earliest is not None:
        day_before = (date.fromisoformat(earliest) - timedelta(days=1)).isoformat()
        for security_id in sorted(rows.securities):
            if security_id in in_cash:
                continue
            held = history.quantity_on(security_id, day_before)
            if held > 0:
                lot = Lot(rows.account_id, security_id, earliest, held, None, before=True)
                open_lots.setdefault(security_id, []).append(lot)

    splits = tiingo_splits(rows, book)
    events = sorted({item.on for item in items} | set(splits))
    by_day: dict[str, list] = {}
    for item in items:
        by_day.setdefault(item.on, []).append(item)
    for day in events:
        for security_id, factor in splits.get(day, {}).items():
            for lot in open_lots.get(security_id, []):
                lot.shares *= factor
        for item in by_day.get(day, []):
            _apply(rows.account_id, item, open_lots, trades, taxed)

    _cost_before_lots(rows, open_lots)
    lots = [lot for held in open_lots.values() for lot in held if lot.shares > 0]
    lots.sort(key=lambda lot: (lot.security_id, lot.opened, not lot.before))
    return Matched(lots, trades)


def _apply(account_id, item, open_lots, trades, taxed) -> None:
    kind, sub = (item.kind or "").lower(), (item.subkind or "").lower()
    shares = abs(item.quantity or Decimal(0))
    held = open_lots.setdefault(item.security_id, [])
    if kind == "buy":
        cost = abs(item.amount_minor) if item.amount_minor is not None else None
        held.append(Lot(account_id, item.security_id, item.on, shares, cost))
    elif kind == "sell":
        _sell(account_id, item, shares, held, trades, taxed)
    elif kind == "transfer" and sub == "split":
        # Spread over the open lots in proportion; their costs do not change.
        total = sum((lot.shares for lot in held), Decimal(0))
        if total > 0:
            for lot in held:
                lot.shares += shares * lot.shares / total
    else:
        signed = item.quantity or Decimal(0)
        if signed > 0:
            # Shares moved in keep a cost Plaid does not give (12.20).
            held.append(Lot(account_id, item.security_id, item.on, signed, None))
        elif signed < 0:
            _remove(held, -signed)


def _remove(held: list[Lot], shares: Decimal) -> None:
    """Shares moved out, first in first out: no sale, so no trade."""
    for lot in held:
        if shares <= 0:
            break
        taken = min(shares, lot.shares)
        if lot.before and lot.cost is None:
            lot.shares -= taken
        else:
            _take(lot, taken)
        shares -= taken
    held[:] = [lot for lot in held if lot.shares > 0 or lot.before]


def _sell(account_id, item, shares, held, trades, taxed) -> None:
    """Match a sale to the earliest open lots (12.19)."""
    proceeds = item.amount_minor or 0
    left, proceeds_left = shares, proceeds
    for lot in held:
        if left <= 0:
            break
        if lot.shares <= 0:
            continue
        taken = min(left, lot.shares)
        last = taken == left
        part = proceeds_left if last else _part(proceeds, taken, shares)
        trade = Trade(
            account_id,
            item.security_id,
            lot.opened,
            item.on,
            taken,
            None if lot.before else _take(lot, taken),
            part,
            lot.before,
            taxed,
        )
        if lot.before:
            lot.shares -= taken
            lot.sold.append(trade)
        trades.append(trade)
        left -= taken
        proceeds_left -= part
    held[:] = [lot for lot in held if lot.shares > 0 or lot.before]
    if left > 0:
        # More shares sold than were held: missing history. The rest has no known cost.
        trades.append(
            Trade(
                account_id,
                item.security_id,
                item.on,
                item.on,
                left,
                None,
                proceeds_left,
                True,
                taxed,
            )
        )


def _cost_before_lots(rows: AccountRows, open_lots: dict[int, list[Lot]]) -> None:
    """A "before" lot costs the broker's latest cost basis less the later lots still
    open; its cost per share also prices the shares sold from it earlier (Decision 7)."""
    latest = max(rows.costs) if rows.costs else None
    for security_id, held in open_lots.items():
        for lot in [one for one in held if one.before]:
            basis = rows.costs[latest].get(security_id) if latest else None
            later = [one for one in held if not one.before and one.shares > 0]
            if (
                basis is None
                or lot.shares <= 0
                or any(one.cost is None for one in later)
                or basis - sum(one.cost for one in later) < 0
            ):
                continue  # not given: every trade from it shows its cost as not given
            remaining = basis - sum(one.cost for one in later)
            for trade in lot.sold:
                trade.cost = _part(remaining, trade.shares, lot.shares)
            lot.cost = remaining


def gain_from_trades(trades: list[Trade]) -> tuple[int, int]:
    """The gain of the trades with a cost, and how many were left out for having none
    (12.22)."""
    counted = [trade.gain for trade in trades if trade.gain is not None]
    return sum(counted), len(trades) - len(counted)
