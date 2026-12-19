"""The Trades search and gain choice (requirements 12.55 and 12.56), against the demo profile;
a break-even trade and one with no known cost are added to it where a case needs them."""

import dataclasses

import pytest
from conftest import enter
from household import demo
from household.investments import views
from protection_tools import sign_in

TRADES = "/api/investments/trades"


@pytest.fixture
def shown(app, store, double, tiingo):
    """Signed in to the demo profile."""
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    client.double, client.tiingo = double, tiingo
    return client


@pytest.fixture
def with_odd_trades(shown, monkeypatch):
    """The demo's trades plus a break-even one (symbol BREVN) and one with no known cost
    (symbol NOCST), both copies of a real trade so the account and security exist."""
    real = views._read

    def read(profile, today):
        held = real(profile, today)
        account = next(a for a in held.accounts if held.matched[a].trades)
        first = held.matched[account].trades[0]
        for symbol, cost in (("BREVN", first.proceeds), ("NOCST", None)):
            security = max(held.securities) + 1
            held.securities[security] = {
                **held.securities[first.security_id],
                "symbol": symbol,
                "name": f"{symbol} Corp",
            }
            held.matched[account].trades.append(
                dataclasses.replace(first, security_id=security, cost=cost)
            )
        return held

    monkeypatch.setattr(views, "_read", read)
    return shown


def _get(client, **params) -> dict:
    answer = client.get(TRADES, params=params)
    assert answer.status_code == 200
    return answer.json()


def _minor(money) -> int:
    return money["minor"]


def _words_of(trade: dict) -> str:
    return f"{trade['symbol']} {trade['name']} {trade['account']['name']}".lower()


def _agrees_with(answer: dict, trades: list[dict]) -> None:
    """The figures, groups, list and total are those of exactly these trades."""
    counted = [t for t in trades if t["gain"] is not None]
    assert answer["trades"] == trades
    assert answer["figures"]["count"] == len(trades)
    assert answer["figures"]["with_gain"] == sum(1 for t in counted if _minor(t["gain"]) > 0)
    assert _minor(answer["figures"]["gain"]) == sum(_minor(t["gain"]) for t in counted)
    assert _minor(answer["total"]["gain"]) == sum(_minor(t["gain"]) for t in counted)
    assert _minor(answer["total"]["sold_for"]) == sum(_minor(t["sold_for"]) for t in trades)
    short, long_, brokerage, retirement = answer["groups"]
    assert short["count"] + long_["count"] == len(trades)
    assert brokerage["count"] + retirement["count"] == len(trades)
    assert short["with_gain"] + long_["with_gain"] == answer["figures"]["with_gain"]


def test_search_narrows_the_view(shown):
    every = _get(shown)
    trades = every["trades"]
    assert every["figures"]["count"] > 3

    # A symbol, whatever its case, keeps only that symbol's trades.
    symbol = trades[0]["symbol"]
    mine = [t for t in trades if t["symbol"] == symbol]
    assert 0 < len(mine) < len(trades)
    for typed in (symbol, symbol.lower(), f"  {symbol.title()} "):
        answer = _get(shown, q=typed)
        _agrees_with(answer, [t for t in trades if symbol.lower() in _words_of(t)])
        assert {t["symbol"] for t in answer["trades"]} >= {symbol}

    # A word from a security's name (not its symbol or account).
    name = next(t for t in trades if t["name"])["name"]
    word = name.split()[0].lower()
    answer = _get(shown, q=word.upper())
    _agrees_with(answer, [t for t in trades if word in _words_of(t)])
    assert any(word in t["name"].lower() for t in answer["trades"])

    # A word from an account's name, as the answer shows it.
    account = next(t for t in trades if t["account"]["type"] == "retirement")["account"]["name"]
    word = account.split()[0].lower()
    answer = _get(shown, q=word)
    _agrees_with(answer, [t for t in trades if word in _words_of(t)])
    assert any(word in t["account"]["name"].lower() for t in answer["trades"])

    # Two words must both match, in any order, in different fields.
    both = f"{account.split()[-1].lower()} {symbol.lower()}"
    expected = [t for t in trades if all(w in _words_of(t) for w in both.split())]
    assert _get(shown, q=both)["trades"] == expected
    assert _get(shown, q=" ".join(reversed(both.split())))["trades"] == expected
    assert _get(shown, q=f"{symbol} zzzqq")["trades"] == []

    # Empty or spaces-only searches nothing; nothing found gives an empty view.
    for blank in ("", "   "):
        assert _get(shown, q=blank)["trades"] == trades
    nothing = _get(shown, q="zzzqq")
    assert nothing["trades"] == [] and nothing["figures"]["count"] == 0
    assert nothing["figures"]["sales"] == 0

    # `of` is what the account, term and year choices hold, before the search.
    assert _get(shown, q=symbol)["of"] == len(trades)
    assert nothing["of"] == len(trades)
    brokerage = _get(shown, accounts="brokerage")
    assert _get(shown, accounts="brokerage", q=symbol)["of"] == brokerage["figures"]["count"]
    assert brokerage["of"] == brokerage["figures"]["count"] < len(trades)

    # The tax estimate and Long term soon always cover every Brokerage trade and lot.
    narrowed = _get(shown, q=symbol)
    assert narrowed["taxes"] == every["taxes"]
    assert narrowed["soon"] == every["soon"]
    assert every["soon"]
    assert _get(shown, q="zzzqq")["taxes"] == every["taxes"]
    assert _get(shown, q="zzzqq")["soon"] == every["soon"]


def test_gain_choice(shown):
    every = _get(shown)
    trades = every["trades"]
    gains = [t for t in trades if t["gain"] is not None and _minor(t["gain"]) > 0]
    losses = [t for t in trades if t["gain"] is not None and _minor(t["gain"]) <= 0]
    assert gains and losses, "the demo has both"

    got = _get(shown, gain="gains")
    _agrees_with(got, gains)
    assert got["figures"]["with_gain"] == len(gains) == got["figures"]["count"]
    lost = _get(shown, gain="losses")
    _agrees_with(lost, losses)
    assert lost["figures"]["with_gain"] == 0
    assert _get(shown, gain="any")["trades"] == trades
    assert got["of"] == lost["of"] == len(trades)
    assert (got["gain"], lost["gain"]) == ("gains", "losses")

    # Gains and a search together.
    symbol = gains[0]["symbol"]
    both = _get(shown, gain="gains", q=symbol.lower())
    _agrees_with(both, [t for t in gains if t["symbol"] == symbol])
    assert both["of"] == len(trades)

    # The tax estimate and Long term soon do not follow the gain choice.
    assert got["taxes"] == every["taxes"] and lost["taxes"] == every["taxes"]
    assert got["soon"] == every["soon"] and lost["soon"] == every["soon"]


def test_break_even_and_no_cost_trades(with_odd_trades):
    every = _get(with_odd_trades)
    symbols = [t["symbol"] for t in every["trades"]]
    assert "BREVN" in symbols and "NOCST" in symbols
    even = next(t for t in every["trades"] if t["symbol"] == "BREVN")
    unknown = next(t for t in every["trades"] if t["symbol"] == "NOCST")
    assert _minor(even["gain"]) == 0 and unknown["gain"] is None

    # A break-even trade counts as a loss; one with no cost shows under Any only.
    losses = [t["symbol"] for t in _get(with_odd_trades, gain="losses")["trades"]]
    assert "BREVN" in losses and "NOCST" not in losses
    gains = [t["symbol"] for t in _get(with_odd_trades, gain="gains")["trades"]]
    assert "BREVN" not in gains and "NOCST" not in gains
    assert "NOCST" in [t["symbol"] for t in _get(with_odd_trades)["trades"]]
    # Searched for by name, it is still only under Any.
    assert [t["symbol"] for t in _get(with_odd_trades, q="nocst")["trades"]] == ["NOCST"]
    assert _get(with_odd_trades, q="nocst", gain="losses")["trades"] == []
    assert _get(with_odd_trades, q="nocst", gain="gains")["trades"] == []
    assert _get(with_odd_trades, q="nocst", gain="losses")["of"] == every["of"]
