"""The owner's kind for each fund, and a fund split by share (requirements 12.60 to 12.62).

Plaid is played by tests/plaid_double.py. Its brokerage login holds a mutual fund in both
accounts, an ETF in the Retirement account and a cash sweep (design Decisions 2, 3 and 5).
"""

import re
from datetime import date

import pytest
from conftest import enter
from household.api import create_app
from household.connections.refresh import Refresher, refresh
from household.investments import fund_kinds, views
from household.investments.views import InvestmentProblem
from plaid_double import broker, connected, hold
from protection_tools import PASSWORD, make_profile, sign_in

DAY = date(2027, 1, 10)
NOW = "2027-01-10T15:00:00Z"
LATER = "2027-01-10T19:30:00Z"
INDEX_VALUE = 2969282  # 123.4567 at 200.01 and 25 at 200.01, each rounded to the cent
BOND_VALUE = 507500  # 50 at 101.50
REFUSED = re.escape(fund_kinds.SPLIT_REFUSED)


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _id(profile, ticker: str) -> int:
    with profile.read() as connection:
        found = connection.execute("SELECT id FROM securities WHERE ticker = ?", (ticker,))
        return found.fetchone()[0]


def _brought_in(store, home, double) -> None:
    """The brokerage login, refreshed, with three more securities: a single stock and a
    cash-like mutual fund held today, and a mutual fund of which nothing is held."""
    connected(home, double, broker())
    refresh(home, store, DAY, NOW)
    with home.change() as db:
        brokerage, on = db.execute(
            "SELECT accounts.id, MAX(positions.on_date) FROM accounts JOIN positions"
            " ON positions.account_id = accounts.id WHERE accounts.name = 'Brokerage'"
        ).fetchone()
        for ticker, kind, cash_like, held in (
            ("EXSTK", "equity", 0, True),
            ("EXMMF", "mutual fund", 1, True),
            ("EXOLD", "mutual fund", 0, False),
        ):
            security = db.execute(
                "INSERT INTO securities (source_id, ticker, name, kind, cash_like)"
                " VALUES (?, ?, ?, ?, ?)",
                (f"src-{ticker}", ticker, f"Invented {ticker}", kind, cash_like),
            ).lastrowid
            if held:
                db.execute(
                    "INSERT INTO positions (account_id, security_id, on_date, quantity, price,"
                    " price_on, value_minor, currency)"
                    " VALUES (?, ?, ?, '10', '50', ?, 50000, 'USD')",
                    (brokerage, security, on, on),
                )


def _listed(profile) -> dict[str, dict]:
    return {fund["symbol"]: fund for fund in fund_kinds.funds(profile, DAY)}


def _all_column(profile) -> dict[str, int]:
    column = views.holdings(profile, DAY)["figures"]["what_it_is_in"][0]
    assert column["type"] == "all"
    return {kind["kind"]: kind["value"]["minor"] for kind in column["kinds"]}


# -- requirement 12.60 -----------------------------------------------------------


def test_the_owner_sets_a_funds_kind(store, home, double):
    _brought_in(store, home, double)

    # What is listed: the mutual fund and the ETF, largest first; not the single stock,
    # the cash-like fund, the cash sweep or the fund of which nothing is held.
    listed = fund_kinds.funds(home, DAY)
    assert [fund["symbol"] for fund in listed] == ["EXIDX", "EXBND"]
    index, bond = listed
    assert index["security_id"] == _id(home, "EXIDX")
    assert index["name"] == "Example Index Fund"
    assert index["accounts"] == ["Retirement", "Brokerage"]
    assert index["value"] == {"minor": INDEX_VALUE, "currency": "USD"}
    assert (index["reported"], bond["reported"]) == ("mutual fund", "etf")
    assert bond["accounts"] == ["Retirement"]
    assert (index["kind"], index["split"]) == (None, None)
    assert _all_column(home)["funds"] == INDEX_VALUE + BOND_VALUE

    # Setting a kind: Holdings counts it there, and Settings shows it.
    fund_kinds.set_kind(home, bond["security_id"], "bonds")
    assert _listed(home)["EXBND"]["kind"] == "bonds"
    kinds = _all_column(home)
    assert (kinds["bonds"], kinds["funds"]) == (BOND_VALUE, INDEX_VALUE)

    # A later refresh reports the fund again, still as an ETF: its kind stays.
    refresh(home, store, DAY, LATER)
    assert _listed(home)["EXBND"]["kind"] == "bonds"
    assert _all_column(home)["bonds"] == BOND_VALUE

    # A fund the owner set stays listed when the bank calls it something else.
    with home.change() as db:
        db.execute("UPDATE securities SET kind = 'equity' WHERE ticker = 'EXBND'")
    assert _listed(home)["EXBND"]["reported"] == "equity"
    with home.change() as db:
        db.execute("UPDATE securities SET kind = 'etf' WHERE ticker = 'EXBND'")

    # Back to the bank's kind.
    fund_kinds.set_kind(home, bond["security_id"], None)
    assert (_listed(home)["EXBND"]["kind"], _listed(home)["EXBND"]["split"]) == (None, None)
    assert _all_column(home)["funds"] == INDEX_VALUE + BOND_VALUE

    # Every kind a fund can be set to; a fund is never set to Single stocks or Funds.
    for kind in ("us_stocks", "international_stocks", "bonds", "cash", "other"):
        fund_kinds.set_kind(home, index["security_id"], kind)
        assert _listed(home)["EXIDX"]["kind"] == kind
    for kind in ("single_stocks", "funds", "gold"):
        with pytest.raises(InvestmentProblem) as refused:
            fund_kinds.set_kind(home, index["security_id"], kind)
        assert refused.value.kind == "invalid"
    assert _listed(home)["EXIDX"]["kind"] == "other"

    # Only a fund is set: not a single stock, the cash sweep, or a security that is not there.
    for security_id in (_id(home, "EXSTK"), _id(home, "EXCSH"), 9999):
        with pytest.raises(InvestmentProblem, match="There is no such fund.") as refused:
            fund_kinds.set_kind(home, security_id, "bonds")
        assert refused.value.kind == "missing"


# -- requirement 12.62 -----------------------------------------------------------


def test_a_split_must_add_up_to_100(store, home, double):
    _brought_in(store, home, double)
    bond = _id(home, "EXBND")
    fund_kinds.set_kind(home, bond, "bonds")

    for shares in (
        {"us_stocks": 54, "international_stocks": 36, "bonds": 9},
        {"us_stocks": 87.5, "bonds": 12.5},
        {"us_stocks": 110, "bonds": -10},
        {"us_stocks": 101},
        {"us_stocks": 50, "other": 50},
        {"us_stocks": 50, "gold": 50},
        {},
    ):
        with pytest.raises(InvestmentProblem, match=REFUSED) as refused:
            fund_kinds.set_split(home, bond, shares)
        assert refused.value.kind == "invalid"
        assert (_listed(home)["EXBND"]["kind"], _listed(home)["EXBND"]["split"]) == ("bonds", None)

    # A whole number sent as 60.0 is whole.
    fund_kinds.set_split(home, bond, {"us_stocks": 60.0, "bonds": 40})
    assert _listed(home)["EXBND"]["kind"] is None
    assert _listed(home)["EXBND"]["split"] == {
        "us_stocks": 60,
        "international_stocks": 0,
        "bonds": 40,
        "cash": 0,
    }

    # One kind at 100 is that kind.
    fund_kinds.set_split(
        home, bond, {"us_stocks": 100, "international_stocks": 0, "bonds": 0, "cash": 0}
    )
    assert (_listed(home)["EXBND"]["kind"], _listed(home)["EXBND"]["split"]) == ("us_stocks", None)
    with home.read() as db:
        rows = db.execute("SELECT kind, share FROM fund_kinds").fetchall()
    assert [tuple(row) for row in rows] == [("us_stocks", 100)]


# -- requirement 12.61 -----------------------------------------------------------


def _fund_in(db, account: int, ticker: str, shares: str, price: str) -> int:
    security = db.execute(
        "INSERT INTO securities (source_id, ticker, name, kind) VALUES (?, ?, ?, 'mutual fund')",
        (f"src-{ticker}", ticker, f"Invented {ticker}"),
    ).lastrowid
    return _also_in(db, account, security, shares, price)


def _also_in(db, account: int, security: int, shares: str, price: str) -> int:
    db.execute(
        "INSERT INTO positions (account_id, security_id, on_date, quantity, price, price_on,"
        " value_minor, currency) VALUES (?, ?, '2027-01-08', ?, ?, '2027-01-08', 0, 'USD')",
        (account, security, shares, price),
    )
    return security


def _columns(profile) -> dict[str, dict[str, int]]:
    columns = views.holdings(profile, DAY)["figures"]["what_it_is_in"]
    return {
        column["type"]: {kind["kind"]: kind["value"]["minor"] for kind in column["kinds"]}
        | {"value": column["value"]["minor"]}
        for column in columns
    }


def test_a_split_fund_counts_by_its_shares(home):
    with home.change() as db:
        accounts = {}
        for name, subtype in (("Invented 401k", "401k"), ("Invented Brokerage", "brokerage")):
            accounts[subtype] = db.execute(
                "INSERT INTO accounts (name, kind, currency, reported_subtype)"
                " VALUES (?, 'investment', 'USD', ?)",
                (name, subtype),
            ).lastrowid
        target = _fund_in(db, accounts["401k"], "NFTDF", "100", "142.40")
        cent = _fund_in(db, accounts["brokerage"], "NFCNT", "1", "10.01")
        # A fund held in both accounts, whose parts round differently in each: 7 cents and 5.
        both = _fund_in(db, accounts["401k"], "NFBTH", "7", "0.01")
        _also_in(db, accounts["brokerage"], both, "5", "0.01")

    fund_kinds.set_split(home, target, {"us_stocks": 54, "international_stocks": 36, "bonds": 10})
    fund_kinds.set_split(home, cent, {"us_stocks": 50, "bonds": 50})
    fund_kinds.set_split(home, both, {"us_stocks": 50, "international_stocks": 25, "cash": 25})

    columns = _columns(home)
    assert list(columns) == ["all", "retirement", "brokerage"]
    # 14,240.00 split 54/36/10, and the fund in both: 7 cents as 3.5, 1.75 and 1.75, so 3 + 1 + 1
    # with the 2 cents left over going to the largest remainders, International first on a tie.
    assert columns["retirement"] == {
        "us_stocks": 768960 + 3,
        "international_stocks": 512640 + 2,
        "bonds": 142400,
        "cash": 2,
        "value": 1424007,
    }
    # 10.01 split 50/50: the cent left over goes to US stocks. 5 cents as 3 + 1 + 1.
    assert columns["brokerage"] == {
        "us_stocks": 501 + 3,
        "international_stocks": 1,
        "bonds": 500,
        "cash": 1,
        "value": 1006,
    }
    # All is the sum of the two, kind by kind, and each column adds up to its value.
    for kind in ("us_stocks", "international_stocks", "bonds", "cash", "value"):
        assert columns["all"][kind] == columns["retirement"][kind] + columns["brokerage"][kind]
    for column in columns.values():
        assert sum(minor for kind, minor in column.items() if kind != "value") == column["value"]
    assert columns["all"]["value"] == views.holdings(home, DAY)["figures"]["value"]["minor"]


# -- the two routes (design Decision 5) ---------------------------------------------


@pytest.fixture
def engine(store, double):
    engine = create_app(
        store=store,
        refresher=Refresher(store, today=lambda: DAY, now=lambda: NOW, run=lambda work: work()),
        today=lambda: DAY,
    )
    yield engine
    engine.state.sign_in.lock()


def test_the_fund_routes(engine, store, double):
    make_profile(store, "home")
    hold(double, broker())
    client = enter(engine)
    assert client.get("/api/funds").status_code == 423
    assert client.put("/api/funds/1/kind", json={"kind": None}).status_code == 423
    assert sign_in(client, "home").status_code == 200
    assert client.post("/api/connections/take-over").status_code == 200
    assert client.post("/api/connections/refresh").status_code == 202

    funds = client.get("/api/funds").json()["funds"]
    assert [fund["symbol"] for fund in funds] == ["EXIDX", "EXBND"]
    bond = funds[1]["security_id"]
    path = f"/api/funds/{bond}/kind"

    assert client.put(path, json={"kind": "bonds"}).status_code == 204
    assert client.get("/api/funds").json()["funds"][1]["kind"] == "bonds"

    refused = client.put(path, json={"split": {"us_stocks": 54, "bonds": 45}})
    assert refused.status_code == 400
    assert refused.json()["detail"] == "Shares add up to 100%."
    assert client.get("/api/funds").json()["funds"][1]["kind"] == "bonds"

    assert client.put(path, json={"split": {"us_stocks": 55, "bonds": 45}}).status_code == 204
    shown = client.get("/api/funds").json()["funds"][1]
    assert (shown["kind"], shown["split"]["us_stocks"]) == (None, 55)

    assert client.put(path, json={"kind": None}).status_code == 204
    shown = client.get("/api/funds").json()["funds"][1]
    assert (shown["kind"], shown["split"]) == (None, None)

    assert client.put(path, json={}).status_code == 400
    assert client.put(path, json={"kind": "bonds", "split": {"bonds": 100}}).status_code == 400
    assert client.put("/api/funds/9999/kind", json={"kind": "bonds"}).status_code == 404
