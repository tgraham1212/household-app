"""Each holding's weekly 2-year line and its kind, and the value by kind (requirements 12.47
and 12.49, Calc 10 and 13). Written by the Holdings piece."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from household.investments import fund_kinds, views
from protection_tools import PASSWORD

TODAY = date(2026, 12, 13)  # a Sunday: the latest close is Friday 11 December


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _account(db, name="Invented", subtype=None) -> int:
    return db.execute(
        "INSERT INTO accounts (name, kind, currency, reported_subtype)"
        " VALUES (?, 'investment', 'USD', ?)",
        (name, subtype),
    ).lastrowid


def _security(db, ticker, kind, cash_like=0, name=None) -> int:
    return db.execute(
        "INSERT INTO securities (source_id, ticker, name, kind, cash_like)"
        " VALUES (?, ?, ?, ?, ?)",
        (f"src-{ticker}", ticker, name or f"Invented {ticker}", kind, cash_like),
    ).lastrowid


def _hold(db, account, security, shares, price, on="2026-12-11") -> None:
    value = int(Decimal(shares) * Decimal(price) * 100)
    db.execute(
        "INSERT INTO positions (account_id, security_id, on_date, quantity, price, price_on,"
        " value_minor, currency) VALUES (?, ?, ?, ?, ?, ?, ?, 'USD')",
        (account, security, on, shares, price, on, value),
    )


def _cash(db, account, minor) -> None:
    """`minor` held as cash: a position in a cash-like money market fund, as the bank gives it."""
    security = _security(db, f"CASH{account}", "cash", cash_like=1)
    db.execute(
        "INSERT INTO positions (account_id, security_id, on_date, quantity, price, price_on,"
        " value_minor, currency) VALUES (?, ?, '2026-12-11', ?, '1', '2026-12-11', ?, 'USD')",
        (account, security, str(Decimal(minor) / 100), minor),
    )


def _weekdays(first: date, last: date):
    day = first
    while day <= last:
        if day.weekday() < 5:
            yield day
        day += timedelta(days=1)


def _priced(db, ticker, closes) -> None:
    for on, close in closes:
        db.execute(
            "INSERT INTO prices (symbol, on_date, close, adj_close, split_factor)"
            " VALUES (?, ?, ?, ?, 1)",
            (ticker, on.isoformat(), close, close),
        )


def _rows(profile, **choice):
    answer = views.holdings(profile, TODAY, **choice)
    return {row["symbol"]: row for row in answer["rows"]}, answer


def _columns(answer) -> list[dict]:
    return answer["figures"]["what_it_is_in"]


def _kinds(column) -> list[tuple[str, int, float]]:
    return [(k["kind"], k["value"]["minor"], k["share"]) for k in column["kinds"]]


def test_a_line_is_the_last_close_of_each_week_over_two_years(home):
    days = list(_weekdays(date(2024, 6, 3), date(2026, 12, 11)))
    with home.change() as db:
        account = _account(db)
        security = _security(db, "LINE", "equity")
        _hold(db, account, security, "10", "100.00")
        _priced(db, "LINE", [(day, f"{100 + index}.5") for index, day in enumerate(days)])
    rows, _ = _rows(home)
    line = rows["LINE"]["line"]
    assert 104 <= len(line) <= 106
    assert [p["on"] for p in line] == sorted(p["on"] for p in line)
    assert line[-1] == {"on": "2026-12-11", "close": f"{100 + len(days) - 1}.5"}
    assert line[0]["on"] >= (TODAY - timedelta(days=730)).isoformat()
    # One point a week, each the last trading day of its week.
    weeks = {date.fromisoformat(p["on"]).isocalendar()[:2] for p in line}
    assert len(weeks) == len(line)
    assert all(date.fromisoformat(p["on"]).weekday() == 4 for p in line)
    assert isinstance(line[0]["close"], str)


def test_a_week_ending_early_uses_its_last_trading_day(home):
    with home.change() as db:
        account = _account(db)
        security = _security(db, "HOLI", "equity")
        _hold(db, account, security, "1", "10.00")
        # The week of 22 Sep ends on Thursday (a holiday Friday), the next on Friday.
        _priced(
            db,
            "HOLI",
            [
                (date(2026, 9, 21), "1.1"),
                (date(2026, 9, 24), "1.2"),
                (date(2026, 9, 28), "2.1"),
                (date(2026, 10, 2), "2.2"),
                (date(2026, 12, 11), "9.9"),
            ],
        )
    line = _rows(home)[0]["HOLI"]["line"]
    assert [p["on"] for p in line][:2] == ["2026-09-24", "2026-10-02"]
    assert line[-1]["close"] == "9.9"


def test_a_security_with_no_prices_has_an_empty_line(home):
    with home.change() as db:
        account = _account(db)
        security = _security(db, "NONE", "equity")
        db.execute(  # the bank gave no price either
            "INSERT INTO positions (account_id, security_id, on_date, quantity, value_minor,"
            " currency) VALUES (?, ?, '2026-12-11', '5', 10000, 'USD')",
            (account, security),
        )
    rows, _ = _rows(home)
    assert rows["NONE"]["line"] == []


def _a_mix(home):
    """A mutual fund worth 31,229.00, an ETF 4,185.00 and 54,961.00 in cash."""
    with home.change() as db:
        account = _account(db)
        fund = _security(db, "FUND", "mutual fund")
        etf = _security(db, "ETFX", "etf")
        _hold(db, account, fund, "100", "312.29")
        _hold(db, account, etf, "50", "83.70")
        _cash(db, account, 5496100)


def test_a_fund_and_an_etf_are_both_funds_and_cash_is_cash(home):
    _a_mix(home)
    rows, answer = _rows(home)
    assert rows["FUND"]["kind"] == rows["ETFX"]["kind"] == "funds"
    (column,) = _columns(answer)
    kinds = {k["kind"]: k for k in column["kinds"]}
    assert [k["kind"] for k in column["kinds"]] == ["cash", "funds"]
    assert kinds["funds"]["value"] == {"minor": 3541400, "currency": "USD"}
    assert kinds["cash"]["value"] == {"minor": 5496100, "currency": "USD"}
    assert kinds["funds"]["share"] == 39.2 and kinds["cash"]["share"] == 60.8


def test_every_bank_kind_has_its_kind_and_the_largest_comes_first(home):
    with home.change() as db:
        account = _account(db)
        for ticker, kind, cash_like in (
            ("EQTY", "equity", 0),
            ("BOND", "fixed income", 0),
            ("CRYP", "cryptocurrency", 0),
            ("DRVT", "derivative", 0),
            ("MMKT", "cash", 0),
            ("MMLK", "equity", 1),
        ):
            _hold(db, account, _security(db, ticker, kind, cash_like), "10", "10.00")
        _cash(db, account, 600000)
    rows, answer = _rows(home)
    assert rows["EQTY"]["kind"] == "single_stocks"
    assert rows["BOND"]["kind"] == "bonds"
    assert rows["CRYP"]["kind"] == rows["DRVT"]["kind"] == "other"
    assert rows["MMKT"]["kind"] == "cash"
    # Cash 6,200.00 (the money market fund and the cash-like holding included), Other 200.00,
    # then Single stocks and Bonds at 100.00 each, in the fixed order on a tie.
    (column,) = _columns(answer)
    assert [k["kind"] for k in column["kinds"]] == ["cash", "other", "single_stocks", "bonds"]


def test_a_cash_like_security_is_counted_once(home):
    with home.change() as db:
        account = _account(db)
        _hold(db, account, _security(db, "MMLK", "mutual fund", 1), "1000", "1.00")
        _hold(db, account, _security(db, "FUND", "mutual fund"), "10", "100.00")
    rows, answer = _rows(home)
    value = answer["figures"]["value"]["minor"]
    kinds = {k["kind"]: k for k in _columns(answer)[0]["kinds"]}
    assert sum(k["value"]["minor"] for k in kinds.values()) == value == 200000
    assert "MMLK" not in rows or rows["MMLK"]["kind"] == "cash"
    assert kinds["cash"]["value"]["minor"] == 100000 and kinds["funds"]["value"]["minor"] == 100000


def test_shares_add_up_to_a_hundred_within_rounding(home):
    with home.change() as db:
        account = _account(db)
        for ticker, kind, price in (
            ("EQ1", "equity", "11.11"),
            ("BN1", "fixed income", "22.22"),
            ("FD1", "mutual fund", "33.33"),
            ("OT1", "warrant", "7.77"),
        ):
            _hold(db, account, _security(db, ticker, kind), "3", price)
        _cash(db, account, 123457)
    for choice in ({"accounts": "all"}, {"accounts": "brokerage"}, {"by": "account"}):
        _, answer = _rows(home, **choice)
        for column in _columns(answer):
            total = sum(k["share"] for k in column["kinds"])
            assert abs(total - 100) <= 0.1 * len(column["kinds"])


def test_the_kinds_cover_only_the_accounts_chosen(home):
    with home.change() as db:
        retirement = _account(db, "Retire", "401k")
        brokerage = _account(db, "Broker", "brokerage")
        _hold(db, retirement, _security(db, "FUND", "mutual fund"), "10", "100.00")
        _hold(db, brokerage, _security(db, "EQTY", "equity"), "10", "50.00")
    _, answer = _rows(home, accounts="brokerage")
    (column,) = _columns(answer)
    assert column["type"] == "brokerage"
    assert _kinds(column) == [("single_stocks", 50000, 100.0)]


def test_what_it_is_in_by_account_type(home):
    with home.change() as db:
        retirement = _account(db, "Retire", "401k")
        brokerage = _account(db, "Broker", "brokerage")
        bonds = _security(db, "NFBND", "mutual fund")
        _hold(db, retirement, bonds, "100", "115.61")
        _cash(db, retirement, 296000)
        _cash(db, brokerage, 5200100)
    fund_kinds.set_kind(home, bonds, "bonds")

    # All chosen, accounts of both types: All, Retirement, Brokerage, each kind in All's order.
    _, answer = _rows(home)
    columns = _columns(answer)
    assert [(c["type"], c["value"]["minor"]) for c in columns] == [
        ("all", 6652200),
        ("retirement", 1452100),
        ("brokerage", 5200100),
    ]
    assert _kinds(columns[0]) == [("cash", 5496100, 82.6), ("bonds", 1156100, 17.4)]
    assert _kinds(columns[1]) == [("cash", 296000, 20.4), ("bonds", 1156100, 79.6)]
    # Nothing in Brokerage's Bonds: the kind is left out of that column only.
    assert _kinds(columns[2]) == [("cash", 5200100, 100.0)]
    assert columns[0]["value"] == answer["figures"]["value"]

    # One type chosen: that column alone, its kinds in its own order.
    _, answer = _rows(home, accounts="retirement")
    (column,) = _columns(answer)
    assert column["type"] == "retirement"
    assert _kinds(column) == [("bonds", 1156100, 79.6), ("cash", 296000, 20.4)]

    # The by-account view has the same columns.
    _, answer = _rows(home, by="account")
    assert [c["type"] for c in _columns(answer)] == ["all", "retirement", "brokerage"]


def test_funds_of_two_kinds_in_accounts_of_one_type(home):
    with home.change() as db:
        account = _account(db, "Broker", "brokerage")
        stocks = _security(db, "NFTSX", "mutual fund")
        _hold(db, account, stocks, "100", "312.29")
        _hold(db, account, _security(db, "NFSCV", "etf"), "10", "418.50")
        _cash(db, account, 5496100)
    fund_kinds.set_kind(home, stocks, "us_stocks")

    # Every account is Brokerage: All alone. Bonds and the rest, empty, are left out.
    _, answer = _rows(home)
    (column,) = _columns(answer)
    assert column["type"] == "all"
    assert _kinds(column) == [
        ("cash", 5496100, 60.8),
        ("us_stocks", 3122900, 34.6),
        ("funds", 418500, 4.6),
    ]
