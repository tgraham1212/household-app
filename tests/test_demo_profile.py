"""Requirements 3.5 and 8.15: the demo profile is synthetic, repeatable, and opens with a
published password."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from household import demo
from household.calculations import categories, home_values, lots, prices, recurring, taxes
from household.calculations import holdings_history as hh
from household.calculations import net_worth_history as nw
from household.calculations.recurring import Visit
from household.cashflow import records
from household.connections.refresh import refresh
from household.protection import WrongSecret, format

TABLES = (
    "accounts",
    "transactions",
    "balances",
    "securities",
    "positions",
    "investment_activity",
    "card_details",
    "loan_details",
    "connections",
    "properties",
    "home_estimates",
    "home_index",
    "zip_metros",
    "imports",
)


def _contents(store) -> dict[str, list[tuple]]:
    """Every row of every table, in a fixed order."""
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        with profile.read() as connection:
            found = {}
            for table in TABLES:
                columns = len(connection.execute(f"SELECT * FROM {table} LIMIT 0").description)  # noqa: S608
                order = ", ".join(str(number) for number in range(1, min(columns, 3) + 1))
                rows = connection.execute(f"SELECT * FROM {table} ORDER BY {order}")  # noqa: S608
                found[table] = [tuple(row) for row in rows]
            return found
    finally:
        profile.close()


def test_seed_is_repeatable(store):
    demo.build(store, seed=1)
    first = _contents(store)
    demo.build(store, seed=1)
    second = _contents(store)
    assert first == second

    assert first["positions"] and first["balances"] and first["investment_activity"]

    demo.build(store, seed=2)
    other = _contents(store)
    for table in ("transactions", "balances", "positions", "investment_activity"):
        assert other[table] != first[table], f"a different seed gives different {table}"


def _months(days) -> set[tuple[int, int]]:
    return {(day.year, day.month) for day in map(date.fromisoformat, days)}


def test_demo_has_accounts_and_history(store):
    demo.build(store)
    held = _contents(store)
    accounts, transactions = held["accounts"], held["transactions"]
    kinds = [row[2] for row in accounts]
    assert len(accounts) >= 5
    assert kinds.count("investment") == 2 and kinds.count("loan") == 1
    assert held["connections"] == [], "the demo is connected to nothing"

    dates = [row[2] for row in transactions]
    assert len(_months(dates)) >= 12
    assert max(dates) <= demo.LAST_DAY.isoformat()
    assert all(isinstance(row[4], int) for row in transactions)
    assert {row[5] for row in transactions} == {"USD"}
    # Every transaction from Plaid has a bank label; the import's rows have none (a file
    # gives none), so they take their vendor's usual category instead.
    assert all(row[10] for row in transactions if row[-1] is None), "every label is there"

    # At least 12 months of balance records, for every account.
    balances = held["balances"]
    for account in accounts:
        own = [row for row in balances if row[0] == account[0]]
        assert len(_months(row[1] for row in own)) >= 12, account[1]
        assert all(isinstance(row[2], int) and row[2] >= 0 for row in own), account[1]
    # A mortgage that is paid down, month by month.
    owed = [row[2] for row in balances if row[0] == demo.LOAN]
    assert owed == sorted(owed, reverse=True) and owed[0] > owed[-1]

    # Each investment account: at least 4 positions on its latest day, which add up to its
    # balance, and a year of positions behind them.
    positions = held["positions"]
    assert {row[0] for row in positions} == {demo.INVESTMENT, demo.BROKERAGE}
    latest = max(row[2] for row in positions)
    for account in (demo.INVESTMENT, demo.BROKERAGE):
        own = [row for row in positions if row[0] == account]
        today = [row for row in own if row[2] == latest]
        assert len(today) >= 4
        assert len(_months(row[2] for row in own)) >= 12
        (balance,) = [row for row in balances if row[0] == account and row[1] == latest]
        assert sum(row[6] for row in today) == balance[2]
        for _, _, _, quantity, price, _, value, cost, _ in today:
            assert abs(float(quantity) * float(price) * 100 - value) <= 1
            assert isinstance(cost, int) and cost > 0
    assert len(held["securities"]) == len(demo._SECURITIES)
    assert len(held["investment_activity"]) >= 12 * 4
    # The investment accounts are reported as a retirement and a brokerage account.
    reported = [row[-2:] for row in demo.generate()["accounts"] if row[2] == "investment"]
    assert reported == [("investment", "ira"), ("investment", "brokerage")]
    assert len(held["card_details"]) == 2 and len(held["loan_details"]) == 1
    assert len({row[4] for row in held["card_details"]}) == 2, "two cards, two due dates"


def test_demo_has_an_import(store):
    """Statement import design Decision 9: Everyday Checking has 6 months from a file before
    its own, each row taking its vendor's usual category; the other accounts have none."""
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as connection:
        choices = records.read_choices(connection)
        (made,) = connection.execute("SELECT * FROM imports").fetchall()
        rows = connection.execute("SELECT * FROM transactions WHERE import_id = 1").fetchall()
        plaid_from = connection.execute(
            "SELECT MIN(posted_on) FROM transactions WHERE account_id = ? AND import_id IS NULL",
            (demo.CHECKING,)).fetchone()[0]
    profile.close()
    assert made["account_id"] == demo.CHECKING and made["transactions"] == len(rows) > 0
    assert {row["account_id"] for row in rows} == {demo.CHECKING}
    assert made["last_day"] < plaid_from
    assert len(_months([made["first_day"], made["last_day"]])) == 2
    assert len(_months(row["posted_on"] for row in rows)) == demo.IMPORT_MONTHS
    assert all(row["source_id"].startswith("ofx:demo-") for row in rows)
    sorted_ = [categories.sort(row, choices) for row in rows]
    assert {found.source for found in sorted_} == {categories.USUAL}

    # Worked back from its first recorded balance, checking stays above zero all the way.
    made_rows = demo.generate()
    (anchor_on, anchor) = min((b[1], b[2]) for b in made_rows["balances"] if b[0] == demo.CHECKING)
    moves = sorted([(t[2], t[4]) for t in made_rows["transactions"]
                    if t[1] == demo.CHECKING and t[2] <= anchor_on]
                   + [(t[1], t[3]) for t in made_rows["imported"]])
    balance = anchor
    for _, amount in reversed(moves):
        balance -= amount
        assert balance > 0


def test_demo_card_is_paid_in_full(store):
    """Card spending and card payments cancel out in every month before the current one, so
    the generator's sums are exact; this month's payment is still to come."""
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as connection:
        before, this_month = connection.execute(
            "SELECT SUM(CASE WHEN posted_on < '2026-12-01' THEN amount_minor ELSE 0 END),"
            " SUM(CASE WHEN posted_on >= '2026-12-01' THEN amount_minor ELSE 0 END)"
            " FROM transactions WHERE account_id = 3"
        ).fetchone()
        owed = connection.execute(
            "SELECT current_minor FROM balances WHERE account_id = 3 ORDER BY on_date DESC"
        ).fetchone()[0]
    profile.close()
    assert before == 0
    assert this_month < 0 and owed == -this_month


def test_demo_shows_cash_flow(store):
    """The demo has data for each cash flow view on its last day, which the engine takes as
    today for the demo alone (design Decision 6)."""
    assert demo.LAST_DAY == date(2026, 12, 13)
    assert demo.today_for("demo", date(2027, 5, 1)) == demo.LAST_DAY
    assert demo.today_for("home", date(2027, 5, 1)) == date(2027, 5, 1)

    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    with profile.read() as connection:
        choices = records.read_choices(connection)
        rows = connection.execute("SELECT * FROM transactions WHERE NOT pending").fetchall()
    profile.close()
    assert "2026-12-10" <= max(row["posted_on"] for row in rows) <= "2026-12-13"

    sorted_rows = [(row, categories.sort(row, choices)) for row in rows]
    visits = [
        Visit(row["id"], found.vendor, date.fromisoformat(row["posted_on"]), row["amount_minor"])
        for row, found in sorted_rows
    ]
    found = recurring.find(visits, {}, demo.LAST_DAY)
    rhythms = {item.rhythm for item in found.recurring}
    assert {"monthly", "twice_monthly"} <= rhythms
    assert "Saturday Farmers Market" in [item.vendor for item in found.to_sort]
    # Fit Club is a gym, on a fixed day: recurring every month.
    (gym,) = [item for item in found.recurring if item.vendor == "Fit Club"]
    assert gym.rhythm == "monthly" and gym.amount_minor == 3900
    gym_row = next(found for row, found in sorted_rows if row["description"] == "Fit Club")
    assert gym_row.category.name == "Gym"
    # Shops have their own labels; the superstore waits in "To sort".
    shops = {row["description"]: found for row, found in sorted_rows}
    assert shops["Pine & Oak Hardware"].category.name == "Maintenance & repairs"
    assert shops["Lantern Books"].category.name == "Books"
    assert shops["Northside Pharmacy"].category.name == "Pharmacy"
    assert shops["Trail Outfitters"].category.name == "Sports"
    assert shops["Bigbox Superstore"].category is None
    # Bills still to come this month after the last day.
    coming = [item for item in found.recurring if item.next_on.month == 12]
    assert any(item.next_on > demo.LAST_DAY for item in coming)


def test_demo_has_homes(store, rentcast, zillow):
    """Design Decision 10: Home and Cabin in an invented ZIP code, with an index long enough
    for 10-year stretches, and a refresh that sends nothing (13.8)."""
    demo.build(store)
    held = _contents(store)
    assert {row[6] for row in held["properties"]} == {"00000"}, "no real ZIP code"
    assert {row[5] for row in held["properties"]} == {"ZZ"}, "no real state"
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        with profile.read() as connection:
            _, homes = nw.load(connection, {})
        assert [(home.name, home.bought_in) for home in homes] == [
            ("Home", "2018-05"),
            ("Cabin", "2026-03"),
        ]
        assert all(home.today_minor for home in homes), "each property has a value"
        (index,) = {tuple(home.index) for home in homes}
        assert len(index) > 120 and index[0] == "2014-11-30"
        assert home_values.growth(homes[0].index) is not None

        result = refresh(profile, store, demo.LAST_DAY, "2026-12-13T15:00:00Z")
        assert result["message"] == "There are no connections to refresh."
        assert (rentcast.requests, zillow.requests) == ([], [])
    finally:
        profile.close()
    assert _contents(store) == held


def test_demo_opens_with_the_published_password(store, credentials):
    demo.build(store)
    assert demo.DEMO_PASSWORD == "household-demo"
    assert store.list() == ["demo"]
    assert sorted(path.name for path in store.folder.iterdir()) == ["demo.household"]

    profile = store.open("demo", "household-demo")
    with profile.read() as connection:
        assert connection.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 7
    profile.close()
    with pytest.raises(WrongSecret):
        store.open("demo", "household-demo ")

    # Its lock is the light one, and it has no Windows lock, so building it leaves
    # nothing in Credential Manager however often it is rebuilt.
    header = format.read(store.path("demo").read_bytes()).header
    lock = header["locks"]["password"]
    assert (lock["memory_kib"], lock["passes"]) == (19_456, 2)
    assert header["locks"]["windows"] is None
    assert credentials == {}

    # A demo from before profiles were encrypted is removed when the demo is rebuilt;
    # any other old database file is left alone.
    (store.folder / "demo.db").write_bytes(b"SQLite format 3\x00 the earlier demo")
    (store.folder / "old.db").write_bytes(b"SQLite format 3\x00 something else")
    demo.build(store)
    assert sorted(path.name for path in store.folder.iterdir()) == ["demo.household", "old.db"]
    store.open("demo", "household-demo").close()


def test_demo_has_trades_for_every_investment_view(store):
    """Decision 9: sales in both accounts, both terms, gains and losses in 2025 and 2026, a
    sale spanning two lots, a "before" lot in each account, a lot turning long term within
    90 days, a split, and past values that agree with every recorded balance."""
    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        with profile.read() as connection:
            book = prices.load(connection)
            accounts = hh.load(connection)
            symbols = {row[0] for row in connection.execute("SELECT DISTINCT symbol FROM prices")}
    finally:
        profile.close()
    assert set(accounts) == {demo.INVESTMENT, demo.BROKERAGE}
    held = {ticker for ticker, *_ in demo._SECURITIES if ticker != "NFMMX"}
    assert symbols == held | {"SPY"}
    assert book.splits == {"GRNS": {"2026-04-15": 3}}
    first = (demo.LAST_DAY - timedelta(days=demo.PRICE_DAYS)).isoformat()

    trades, open_lots = [], []
    for account_id, rows in accounts.items():
        history = hh.rebuild(rows, book, first, demo.LAST_DAY.isoformat())
        assert history.mismatches == [], f"account {account_id} agrees with its balances"
        assert history.unlisted == []
        assert all(value is not None for value in history.values)
        taxed = account_id == demo.BROKERAGE
        matched = lots.match(rows, history, book, taxed=taxed)
        trades += matched.trades
        open_lots += matched.lots
        assert any(lot.before for lot in matched.lots), f"account {account_id} has a before lot"

    assert {trade.taxed for trade in trades} == {True, False}, "sales in both accounts"
    assert {trade.term for trade in trades} >= {"long", "short", "unknown"}
    for year in ("2025", "2026"):
        gains = [trade.gain for trade in trades if trade.sold.startswith(year) and trade.taxed]
        assert any(gain > 0 for gain in gains) and any(gain < 0 for gain in gains), year
    sales = {}
    for trade in trades:
        sales.setdefault((trade.account_id, trade.security_id, trade.sold), []).append(trade)
    assert any(len(parts) == 2 for parts in sales.values()), "a sale spans two lots"
    assert len([key for key in sales if key[0] == demo.BROKERAGE]) == 14
    assert {trade.security_id for trade in trades if trade.taxed} >= {
        demo._SECURITY_ID["NFTSX"]
    } and demo._SECURITY_ID["NFTSX"] in {
        lot.security_id for lot in open_lots if lot.account_id == demo.INVESTMENT
    }, "NFTSX is in both accounts"

    rates = taxes.Rates(Decimal(22), Decimal(15), Decimal(5))
    brokerage = [lot for lot in open_lots if lot.account_id == demo.BROKERAGE]
    tickers = {number: ticker for ticker, number in demo._SECURITY_ID.items()}
    soon = taxes.long_term_soon(brokerage, tickers, book, rates, demo.LAST_DAY)
    assert soon, "a lot turns long term within 90 days"
    assert any(lot.cost is None for lot in open_lots), "shares moved in keep no cost"


def test_demo_has_a_crowded_august(store):
    """Design Decision 6 of chart-fixes: a yearly tuition bill falls in August beside the
    cabin, so the Monthly cash chart has a month with two bills beyond the usual (14.21) and
    the overlap check guards their names."""
    from household.projections import views as projection_views

    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        with profile.read() as connection:
            choices = records.read_choices(connection)
            rows = connection.execute("SELECT * FROM transactions WHERE NOT pending").fetchall()
        sorted_rows = [(row, categories.sort(row, choices)) for row in rows]
        tuition = [
            row for row, _ in sorted_rows if row["description"] == "Northfield Tuition Payment"
        ]
        assert [(row["posted_on"][5:], row["amount_minor"]) for row in tuition] == [
            ("08-20", -320000),
            ("08-20", -320000),
        ]
        found_by_row = {row["description"]: found for row, found in sorted_rows}
        assert found_by_row["Northfield Tuition Payment"].category.name == "Tuition & school fees"
        visits = [
            Visit(row["id"], f.vendor, date.fromisoformat(row["posted_on"]), row["amount_minor"])
            for row, f in sorted_rows
        ]
        found = recurring.find(visits, {}, demo.LAST_DAY)
        (bill,) = [item for item in found.recurring if item.vendor == "Northfield Tuition Payment"]
        assert bill.rhythm == "yearly" and bill.amount_minor == 320000

        ahead = projection_views.monthly(profile, demo.LAST_DAY)["cash_ahead"]
        (august,) = [point for point in ahead if point["on"] == "2027-08-31"]
        names = {bill["name"] for bill in august["bills"]}
        assert {"Northfield Tuition Payment", "Lakeview Cabin Rentals"} <= names
    finally:
        profile.close()


def test_demo_funds_have_their_kinds(store):
    """Design Decision 8 of fund-kinds: the demo's four funds are set, so Holdings shows the
    finer kinds, by account type."""
    from household.investments import fund_kinds, views

    demo.build(store)
    profile = store.open(demo.DEMO_NAME, demo.DEMO_PASSWORD)
    try:
        listed = {fund["symbol"]: fund["kind"] for fund in fund_kinds.funds(profile, demo.LAST_DAY)}
        columns = views.holdings(profile, demo.LAST_DAY)["figures"]["what_it_is_in"]
    finally:
        profile.close()
    assert listed == {
        "NFTSX": "us_stocks",
        "NFINX": "international_stocks",
        "NFBND": "bonds",
        "NFSCV": "us_stocks",
    }
    assert [column["type"] for column in columns] == ["all", "retirement", "brokerage"]
    kinds = {kind["kind"] for kind in columns[0]["kinds"]}
    assert {"cash", "us_stocks", "international_stocks", "bonds", "single_stocks"} <= kinds
    assert "funds" not in kinds
