"""Requirements 12.19 to 12.25: lots, first in first out, and each trade's figures."""

from datetime import date
from decimal import Decimal

from household.calculations import holdings_history as hh
from household.calculations import lots, returns
from household.calculations.prices import PriceBook

AAPL, NFBND, MSFT = 1, 2, 3
SECURITIES = {
    AAPL: hh.Security(AAPL, "AAPL"),
    NFBND: hh.Security(NFBND, "NFBND"),
    MSFT: hh.Security(MSFT, "MSFT"),
}


def _item(number, on, kind, subkind, security, quantity, amount=None):
    return hh.Item(
        id=number,
        on=on,
        kind=kind,
        subkind=subkind,
        security_id=security,
        quantity=Decimal(quantity),
        amount_minor=amount,
    )


def _matched(held, items, costs=None, on="2026-12-13", first="2024-12-01"):
    rows = hh.AccountRows(
        account_id=7,
        securities=SECURITIES,
        positions={on: {sid: Decimal(q) for sid, q in held.items()}},
        items=list(items),
        costs={on: costs or {}},
    )
    history = hh.rebuild(rows, PriceBook(), first, on)
    return lots.match(rows, history, PriceBook())


def _trade(bought, sold, cost, proceeds, before=False, taxed=True, shares="1"):
    return lots.Trade(7, AAPL, bought, sold, Decimal(shares), cost, proceeds, before, taxed)


# -- requirement 12.19 ------------------------------------------------------------


def test_first_in_first_out():
    matched = _matched(
        {AAPL: 5},
        [
            _item(1, "2025-01-10", "buy", "buy", AAPL, "10", -100000),
            _item(2, "2025-06-01", "buy", "buy", AAPL, "10", -150000),
            _item(3, "2026-02-01", "sell", "sell", AAPL, "-15", 210000),
        ],
        costs={AAPL: 75000},
    )
    assert [(t.bought, t.shares, t.cost, t.proceeds) for t in matched.trades] == [
        ("2025-01-10", 10, 100000, 140000),
        ("2025-06-01", 5, 75000, 70000),
    ]
    assert [(lot.opened, lot.shares, lot.cost, lot.before) for lot in matched.lots] == [
        ("2025-06-01", 5, 75000, False)
    ]
    # The parts add up exactly to the sale and to the lot.
    assert sum(t.proceeds for t in matched.trades) == 210000
    assert matched.trades[1].cost + matched.lots[0].cost == 150000

    # A third of a cost: the part sold rounds half to even, the lot keeps the rest.
    matched = _matched(
        {AAPL: 2},
        [
            _item(1, "2025-01-10", "buy", "buy", AAPL, "3", -100000),
            _item(2, "2026-02-01", "sell", "sell", AAPL, "-1", 40000),
        ],
    )
    assert (matched.trades[0].cost, matched.lots[0].cost) == (33333, 66667)


# -- requirement 12.20 ------------------------------------------------------------


def test_lots():
    matched = _matched(
        {AAPL: "10.231"},
        [
            _item(1, "2026-03-15", "buy", "dividend reinvestment", AAPL, "0.231", -4210),
            _item(2, "2026-05-01", "transfer", "transfer", AAPL, "10"),
        ],
    )
    assert [(lot.opened, lot.shares, lot.cost) for lot in matched.lots] == [
        ("2026-03-15", Decimal("0.231"), 4210),
        ("2026-05-01", 10, None),
    ]
    assert matched.trades == []


# -- requirement 12.21 ------------------------------------------------------------


def test_before_lot():
    # 150 AAPL held, 24,300.00 cost basis; 20 bought since 2024-12-16 for 4,308.00.
    matched = _matched(
        {AAPL: 150},
        [_item(1, "2024-12-16", "buy", "buy", AAPL, "20", -430800)],
        costs={AAPL: 2430000},
    )
    before = matched.lots[0]
    assert (before.before, before.opened, before.shares, before.cost) == (
        True,
        "2024-12-16",
        130,
        1999200,
    )
    assert matched.lots[1].cost == 430800

    # Shares sold from it earlier take its cost per share, and the parts add up exactly.
    matched = _matched(
        {AAPL: 150},
        [
            _item(1, "2024-12-16", "buy", "buy", AAPL, "20", -430800),
            _item(2, "2024-12-20", "sell", "sell", AAPL, "-30", 480000),
        ],
        costs={AAPL: 2430000},
    )
    (sold,) = matched.trades
    assert (sold.before, sold.shares, sold.cost) == (True, 30, 461354)
    assert matched.lots[0].shares == 130 and matched.lots[0].cost == 1999200

    # Sold in full before today: every trade from it shows its cost as not given.
    matched = _matched(
        {AAPL: 20},
        [
            _item(1, "2024-12-16", "buy", "buy", AAPL, "20", -430800),
            _item(2, "2025-10-02", "sell", "sell", NFBND, "-40", 200000),
        ],
        costs={AAPL: 430800},
    )
    (sold,) = matched.trades
    assert (sold.security_id, sold.before, sold.cost, sold.gain) == (NFBND, True, None, None)


# -- requirement 12.22 ------------------------------------------------------------


def test_unknown_cost_is_left_out():
    trades = [_trade("2026-01-05", "2026-03-01", 100000, 110000) for _ in range(11)]
    trades.append(_trade("2026-01-05", "2026-04-01", None, 90000))
    assert lots.gain_from_trades(trades) == (110000, 1)


# -- requirement 12.23 ------------------------------------------------------------


def test_long_or_short_term():
    assert lots.term("2025-03-10", "2026-03-10") == "short"
    assert lots.term("2025-03-10", "2026-03-11") == "long"
    assert lots.term("2024-02-29", "2025-02-28") == "short"
    assert lots.term("2024-02-29", "2025-03-01") == "long"
    assert lots.long_term_from("2024-02-29") == date(2025, 3, 1)


# -- requirement 12.24 ------------------------------------------------------------


def test_before_lot_term():
    soon = _trade("2024-12-16", "2025-05-01", 1000, 1200, before=True)
    later = _trade("2024-12-16", "2026-01-05", 1000, 1200, before=True)
    assert (soon.term, soon.counted_term) == ("unknown", "short")
    assert (later.term, later.counted_term) == ("long", "long")


# -- requirement 12.25 ------------------------------------------------------------


def test_trade_figures():
    trade = _trade("2025-06-01", "2026-02-01", 75000, 70000, shares="5")
    assert trade.gain == -5000
    assert returns.percent(trade.ratio) == Decimal("-6.7")
    assert trade.days_held == 245
