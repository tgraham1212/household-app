"""The Holdings, Performance, Trades and Settings › Assumptions requests, against the demo
profile (docs/investments.md, docs/local-api.md, design Decision 10)."""

from decimal import ROUND_HALF_EVEN, Decimal

import pytest
from conftest import enter
from household import demo
from protection_tools import make_profile, sign_in

READS = [
    "/api/investments/holdings",
    "/api/investments/holdings/1",
    "/api/investments/performance",
    "/api/investments/trades",
    "/api/settings/tax-rates",
]


@pytest.fixture
def shown(app, store, double, tiingo):
    """Signed in to the demo profile, with the stand-ins for Plaid and Tiingo counting."""
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    client.double, client.tiingo = double, tiingo
    return client


def _minor(answer: dict | None) -> int:
    assert answer is not None and answer["currency"] == "USD"
    return answer["minor"]


def _balances_on_the_last_day() -> dict[int, int]:
    last = demo.LAST_DAY.isoformat()
    return {
        account: current
        for account, on, current, *_ in demo.generate()["balances"]
        if on == last and account in (demo.INVESTMENT, demo.BROKERAGE)
    }


def test_every_request_needs_an_open_profile(app, store):
    make_profile(store, "home")
    client = enter(app)
    for path in READS:
        answer = client.get(path)
        assert answer.status_code == 423, path
    answer = client.put("/api/settings/tax-rates", json={"defaults": True})
    assert answer.status_code == 423
    assert answer.headers["cache-control"] == "no-store"


def test_holdings(shown):
    balances = _balances_on_the_last_day()

    answer = shown.get("/api/investments/holdings")
    assert answer.status_code == 200 and answer.headers["cache-control"] == "no-store"
    held = answer.json()
    assert (held["as_of"], held["accounts"], held["by"]) == ("2026-12-13", "all", "holding")
    rows, figures = held["rows"], held["figures"]
    # The value is every holding and the cash, and agrees with the recorded balances.
    value = sum(_minor(row["value"]) for row in rows) + _minor(figures["cash"])
    assert _minor(figures["value"]) == value == sum(balances.values())
    assert [_minor(row["value"]) for row in rows] == sorted(
        (_minor(row["value"]) for row in rows), reverse=True
    )
    assert figures["largest"]["symbol"] == rows[0]["symbol"]
    expected = (Decimal(_minor(rows[0]["value"])) * 100 / value).quantize(
        Decimal("0.1"), ROUND_HALF_EVEN
    )
    assert figures["largest"]["share"] == float(expected)
    assert figures["change"] is not None
    nftsx = next(row for row in rows if row["symbol"] == "NFTSX")
    assert [a["type"] for a in nftsx["accounts"]] == ["retirement", "brokerage"]
    assert "NFMMX" not in [row["symbol"] for row in rows], "cash is not a holding"
    # Shares moved in keep no cost, and are counted as left out.
    assert figures["lots_without_cost"] >= 1
    priced = [row for row in rows if row["paid"] is not None]
    assert _minor(figures["gain"]) == sum(_minor(row["gain"]) for row in priced)

    # By account: each account a group with its own total, NFTSX once in each.
    grouped = shown.get("/api/investments/holdings", params={"by": "account"}).json()
    names = [group["account"]["name"] for group in grouped["groups"]]
    assert names == ["Retirement Account", "Brokerage Account"]
    for group in grouped["groups"]:
        own = sum(_minor(row["value"]) for row in group["rows"]) + _minor(group["cash"])
        assert _minor(group["total"]) == own == balances[group["account"]["id"]]
        assert [row["symbol"] for row in group["rows"]].count("NFTSX") == 1

    # Brokerage only: only its holdings, and every figure covers those alone.
    brokerage = shown.get("/api/investments/holdings", params={"accounts": "brokerage"}).json()
    assert {a["type"] for row in brokerage["rows"] for a in row["accounts"]} == {"brokerage"}
    assert _minor(brokerage["figures"]["value"]) == balances[demo.BROKERAGE]

    for params in ({"by": "symbol"}, {"accounts": "roth"}):
        refused = shown.get("/api/investments/holdings", params=params)
        assert refused.status_code == 400, params
    assert shown.double.requests == [] and shown.tiingo.requests == []


def test_holding(shown):
    nftsx = demo._SECURITY_ID["NFTSX"]
    opened = shown.get(f"/api/investments/holdings/{nftsx}").json()
    assert opened["symbol"] == "NFTSX" and opened["average_paid"] is not None
    assert [group["account"]["type"] for group in opened["groups"]] == ["retirement", "brokerage"]
    for group in opened["groups"]:
        before = [lot for lot in group["lots"] if lot["before"]]
        assert len(before) == 1, "a lot from before the history in each account"
        assert before[0]["long_term_from"] is None
    retirement_terms = {lot["term"] for lot in opened["groups"][0]["lots"]}
    assert retirement_terms == {"no tax"}
    assert set(opened["gain_by_term"]) == {"short", "long", "no tax"}
    assert _minor(opened["gain_by_term"]["no tax"]) != 0
    # 24 months of weekday closes, with each buy marked.
    assert 500 <= len(opened["prices"]) <= 523
    assert opened["prices"][-1]["on"] == "2026-12-11"
    assert opened["buys"] and all(buy["on"] >= opened["prices"][0]["on"] for buy in opened["buys"])
    lots_shares = sum(Decimal(lot["shares"]) for g in opened["groups"] for lot in g["lots"])
    assert lots_shares == Decimal(opened["shares"])

    assert shown.get("/api/investments/holdings/999").status_code == 404
    smts = demo._SECURITY_ID["SMTS"]  # sold in full
    assert shown.get(f"/api/investments/holdings/{smts}").status_code == 404
    hrbr = demo._SECURITY_ID["HRBR"]
    only = shown.get(f"/api/investments/holdings/{hrbr}", params={"accounts": "retirement"})
    assert only.status_code == 404


def test_performance(shown):
    answer = shown.get("/api/investments/performance").json()
    assert (answer["period"], answer["accounts"]) == ("2Y", "all")
    assert answer["periods"] == ["3M", "6M", "YTD", "1Y", "2Y"]
    assert (answer["start"], answer["end"]) == ("2024-12-13", "2026-12-13")
    assert [c["value"] for c in answer["choices"]] == [
        "all",
        "retirement",
        "brokerage",
        str(demo.INVESTMENT),
        str(demo.BROKERAGE),
    ]
    figures = answer["figures"]
    for name in ("return", "return_1y", "market", "against"):
        assert isinstance(figures[name], float), name
    assert figures["against"] == pytest.approx(figures["return"] - figures["market"], abs=0.11)
    split = {name: _minor(amount) for name, amount in answer["breakdown"].items()}
    assert (
        split["start"] + split["put_in"] + split["dividends"] + split["price_changes"]
        == (split["end"])
    )
    assert _minor(figures["value"]) == split["end"]
    assert _minor(figures["gain"]) == split["end"] - split["start"] - split["put_in"]
    chart = answer["chart"]
    assert len(chart["lines"]) == 2 and len(chart["market"]) == len(chart["days"])
    for line in chart["lines"]:
        assert len(line["returns"]) == len(line["values"]) == len(chart["days"])
    assert chart["market"][0] == 0.0

    table = answer["by_account"]
    assert [group["type"] for group in table["groups"]] == ["retirement", "brokerage"]
    shares = [row["share"] for group in table["groups"] for row in group["accounts"]]
    assert sum(shares) == pytest.approx(100, abs=0.11)
    assert table["total"]["share"] == 100.0
    assert table["market"]["return_2y"] == figures["market"]
    assert answer["checks"] == [], "the demo's past values agree with its balances"

    one = shown.get(
        "/api/investments/performance", params={"period": "3m", "accounts": demo.BROKERAGE}
    ).json()
    assert one["period"] == "3M" and one["start"] == "2026-09-13"
    assert [line["account"]["name"] for line in one["chart"]["lines"]] == ["Brokerage Account"]
    for params in ({"period": "MTD"}, {"accounts": "999"}, {"accounts": "roth"}):
        assert shown.get("/api/investments/performance", params=params).status_code == 400


def test_performance_names_a_holding_far_from_the_broker(app, store, double, tiingo):
    # The broker's value of one Brokerage holding on the last refresh is halved (12.46).
    demo.build(store)
    last = demo.LAST_DAY.isoformat()
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.change() as db:
        security, ticker, value = db.execute(
            "SELECT positions.security_id, securities.ticker, positions.value_minor"
            " FROM positions JOIN securities ON securities.id = positions.security_id"
            " WHERE positions.account_id = ? AND positions.on_date = ?"
            " AND securities.cash_like = 0 ORDER BY positions.security_id LIMIT 1",
            (demo.BROKERAGE, last),
        ).fetchone()
        db.execute(
            "UPDATE positions SET value_minor = ?"
            " WHERE account_id = ? AND security_id = ? AND on_date = ?",
            (value // 2, demo.BROKERAGE, security, last),
        )
    profile.close()
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200

    checks = client.get("/api/investments/performance").json()["checks"]
    assert [(c["account"]["id"], c["holding"], c["day"]) for c in checks] == [
        (demo.BROKERAGE, ticker, last)
    ]
    assert _minor(checks[0]["broker"]) == value // 2
    assert _minor(checks[0]["rebuilt"]) > value * 9 // 10


def test_performance_names_shares_below_zero(app, store, double, tiingo):
    # A buy of 10 shares on 2026-06-01 that no refresh lists, as if their sale were never
    # sent: working back from today's 0 would go below 0 shares (12.52).
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.change() as db:
        security = db.execute(
            "INSERT INTO securities (source_id, ticker, name, kind, cash_like)"
            " VALUES ('src-nfstk', 'NFSTK', 'Invented Stock', 'equity', 0)"
        ).lastrowid
        db.execute(
            "INSERT INTO investment_activity (account_id, security_id, source_id, on_date,"
            " kind, subkind, quantity, price, amount_minor, currency)"
            " VALUES (?, ?, 'item-nfstk', '2026-06-01', 'buy', 'buy', '10', '20', -20000, 'USD')",
            (demo.BROKERAGE, security),
        )
    profile.close()
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200

    checks = client.get("/api/investments/performance").json()["checks"]
    below = [check for check in checks if "below_zero" in check]
    assert [(c["account"]["id"], c["holding"], c["below_zero"]) for c in below] == [
        (demo.BROKERAGE, "NFSTK", "2026-05-31")
    ]


def test_trades(shown):
    answer = shown.get("/api/investments/trades").json()
    assert (answer["accounts"], answer["term"], answer["sold"]) == ("all", "any", "last-2-years")
    assert answer["years"] == [2026, 2025]
    trades = answer["trades"]
    assert answer["figures"]["sales"] == 17 and answer["figures"]["count"] == len(trades)
    assert [t["sold"] for t in trades] == sorted((t["sold"] for t in trades), reverse=True)
    assert {t["term"] for t in trades if t["account"]["type"] == "retirement"} == {"no tax"}
    sales: dict = {}
    for trade in trades:
        sales.setdefault((trade["account"]["id"], trade["symbol"], trade["sold"]), []).append(trade)
    assert any(len(parts) == 2 for parts in sales.values()), "a sale that used two lots"
    figures = answer["figures"]
    counted = [t for t in trades if t["gain"] is not None]
    assert _minor(figures["gain"]) == sum(_minor(t["gain"]) for t in counted)
    assert figures["with_gain"] == len([t for t in counted if _minor(t["gain"]) > 0])
    assert [group["name"] for group in answer["groups"]] == [
        "Short term",
        "Long term",
        "Brokerage",
        "Retirement",
    ]
    short, long_, brokerage, retirement = answer["groups"]
    assert short["count"] + long_["count"] == len(trades)
    assert brokerage["count"] + retirement["count"] == len(trades)
    assert brokerage["with_gain"] + retirement["with_gain"] == figures["with_gain"]
    days = [t["days_held"] for t in trades]
    assert short["average_days"] < 366 <= long_["average_days"]
    assert min(days) <= brokerage["average_days"] <= max(days)
    assert answer["soon"], "a lot turns long term within 90 days"
    assert answer["rates"]["income"] == "22"

    # The taxes' inputs are the Brokerage trades of each year.
    for year in answer["taxes"]:
        sold = shown.get(
            "/api/investments/trades", params={"accounts": "brokerage", "sold": year["year"]}
        ).json()
        assert _minor(sold["figures"]["taxable_short"]) == _minor(year["short_gain"])
        assert _minor(sold["figures"]["taxable_long"]) == _minor(year["long_gain"])
        assert year["trades"] == sold["figures"]["count"]
    assert [year["year"] for year in answer["taxes"]] == [2026, 2025]

    # Long term in Brokerage: only those trades.
    long_term = shown.get(
        "/api/investments/trades", params={"accounts": "brokerage", "term": "long"}
    ).json()
    assert long_term["trades"]
    assert {(t["account"]["type"], t["term"]) for t in long_term["trades"]} == {
        ("brokerage", "long")
    }
    year = shown.get("/api/investments/trades", params={"sold": "2025"}).json()
    assert year["trades"] and all(t["sold"].startswith("2025") for t in year["trades"])
    for params in ({"term": "medium"}, {"sold": "lately"}, {"accounts": "roth"}):
        assert shown.get("/api/investments/trades", params=params).status_code == 400


def test_trades_search_parameters(shown):
    # The search and gain choice are taken and checked (requirements 12.55, 12.56); the
    # answer says what it was narrowed by, and `of` counts before them.
    every = shown.get("/api/investments/trades").json()
    assert (every["q"], every["gain"], every["of"]) == ("", "any", every["figures"]["count"])
    answer = shown.get("/api/investments/trades", params={"q": "intc", "gain": "losses"})
    assert answer.status_code == 200
    assert (answer.json()["q"], answer.json()["gain"]) == ("intc", "losses")
    for params in ({"q": "x" * 101}, {"gain": "wins"}):
        assert shown.get("/api/investments/trades", params=params).status_code == 400, params


def test_tax_rates(shown):
    assert shown.get("/api/settings/tax-rates").json() == {
        "income": "22",
        "long_term": "15",
        "state": "5",
        "defaults": {"income": "22", "long_term": "15", "state": "5"},
    }
    before = shown.get("/api/investments/trades").json()["soon"][0]

    # A new rate is kept and every estimate uses it.
    kept = shown.put("/api/settings/tax-rates", json={"income": 22, "long_term": 20, "state": 5})
    assert kept.status_code == 200 and kept.json()["long_term"] == "20"
    assert shown.get("/api/settings/tax-rates").json()["long_term"] == "20"
    after = shown.get("/api/investments/trades").json()["soon"][0]
    gain = Decimal(_minor(after["gain"]))
    assert _minor(after["tax_then"]) == int((gain * Decimal("0.25")).to_integral_value())
    assert _minor(after["tax_then"]) > _minor(before["tax_then"])

    # Out of range, too precise, or missing: refused with the reason.
    for body, reason in (
        ({"income": 22, "long_term": 15, "state": 75}, "from 0 to 60"),
        ({"income": -1, "long_term": 15, "state": 5}, "from 0 to 60"),
        ({"income": "22.555", "long_term": 15, "state": 5}, "2 decimal places"),
        ({"income": "lots", "long_term": 15, "state": 5}, "a number"),
        ({"income": 22, "long_term": 15}, "Give the income"),
    ):
        refused = shown.put("/api/settings/tax-rates", json=body)
        assert refused.status_code == 400 and reason in refused.json()["detail"], body
    assert shown.get("/api/settings/tax-rates").json()["long_term"] == "20"

    # Decimals are kept as typed, and the defaults can be put back.
    kept = shown.put(
        "/api/settings/tax-rates", json={"income": "24.5", "long_term": 0, "state": "60"}
    )
    assert (kept.json()["income"], kept.json()["long_term"], kept.json()["state"]) == (
        "24.5",
        "0",
        "60",
    )
    back = shown.put("/api/settings/tax-rates", json={"defaults": True}).json()
    assert (back["income"], back["long_term"], back["state"]) == ("22", "15", "5")
