"""Net worth over time (requirements 13.18, 13.19, 13.24, 13.25 and 13.28; Calc 17)."""

from dataclasses import dataclass, field
from decimal import Decimal

from household.calculations import net_worth_history as nw
from protection_tools import PASSWORD


@dataclass
class _History:
    """A stand-in for an investment account's rebuilt history (Calc 11)."""

    values: dict[str, int]
    put_in: dict[str, int] = field(default_factory=dict)
    estimated: set[str] = field(default_factory=set)

    def value_on(self, day: str) -> int | None:
        return self.values.get(day)


def _transaction(connection, account_id, on, amount, pending=0):
    connection.execute(
        "INSERT INTO transactions (account_id, posted_on, description, amount_minor, currency,"
        " pending) VALUES (?, ?, 'SOME SHOP', ?, 'USD', ?)",
        (account_id, on, amount, pending),
    )


def _account(connection, name, kind, balances):
    account_id = connection.execute(
        "INSERT INTO accounts (name, kind, currency) VALUES (?, ?, 'USD')", (name, kind)
    ).lastrowid
    for on, minor in balances.items():
        connection.execute(
            "INSERT INTO balances (account_id, on_date, current_minor, currency)"
            " VALUES (?, ?, ?, 'USD')",
            (account_id, on, minor),
        )
    return account_id


def test_balances_are_worked_back(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.change() as connection:
        checking = _account(connection, "Everyday", "checking", {"2026-12-13": 200000})
        _transaction(connection, checking, "2026-01-05", -2500)  # the history starts here
        _transaction(connection, checking, "2026-12-10", -5000)
        _transaction(connection, checking, "2026-12-11", -77700, pending=1)  # left out
        _transaction(connection, checking, "2026-12-12", 100000)
        card = _account(connection, "Card", "credit_card", {"2026-12-13": 120000})
        _transaction(connection, card, "2026-01-07", -1500)
        _transaction(connection, card, "2026-12-05", -30000)
        _transaction(connection, card, "2026-12-08", 50000)
    with profile.read() as connection:
        accounts, properties = nw.load(connection, {})
    profile.close()
    by_name = {account.name: account for account in accounts}
    assert properties == []
    assert nw.bank_balance(by_name["Everyday"], "2026-11-30") == nw.Part(105000)
    assert nw.bank_balance(by_name["Card"], "2026-11-30") == nw.Part(140000)
    # After its last recorded day an account keeps its last balance.
    assert nw.bank_balance(by_name["Everyday"], "2026-12-31") == nw.Part(200000)


def test_before_the_earliest_transaction():
    savings = nw.Account(
        1,
        "Savings",
        "savings",
        {"2026-12-13": 1000000},
        [("2025-12-15", 20000), ("2026-06-10", 60000), ("2026-11-02", 40000)],
    )
    for day in ("2024-12-31", "2025-06-30", "2025-11-30"):
        assert nw.bank_balance(savings, day) == nw.Part(900000, held=True)
    assert nw.bank_balance(savings, "2025-12-31") == nw.Part(900000)
    assert nw.bank_balance(savings, "2026-06-30") == nw.Part(960000)
    days = ["2025-10-31", "2025-11-30", "2025-12-31", "2026-01-31"]
    assert nw.held_parts([savings], [], days) == [nw.Held("Savings", "account", "2025-12-15")]

    # A 401(k) whose only fund is valued at its first known price before 2025-12-15: its
    # rebuilt value counts, but it is held, and named from that day (13.28).
    estimated = {"2025-10-31", "2025-11-30", "2025-12-14"}
    history = _History(
        {"2025-10-31": 140000, "2025-11-30": 150000, "2025-12-31": 180000, "2026-01-31": 190000},
        estimated=estimated,
    )
    plan = nw.Account(2, "401(k)", "investment", {"2026-12-13": 9000000}, history=history)
    assert nw.investment_value(plan, "2025-10-31") == nw.Part(140000, held=True)
    assert nw.investment_value(plan, "2025-12-31") == nw.Part(180000)
    assert nw.held_parts([plan], [], days) == [nw.Held("401(k)", "investment", "2025-12-15")]


def test_net_worth_at_month_ends():
    day = "2026-11-30"
    accounts = [
        nw.Account(1, "Everyday", "checking", {day: 2500000}),
        nw.Account(2, "Brokerage", "investment", history=_History({day: 26200000})),
        nw.Account(3, "Card", "credit_card", {day: 160000}),
        nw.Account(4, "Mortgage", "loan", {day: 18600000}),
    ]
    home = nw.Property(1, "Home", 42000000, {day: Decimal("350000")}, "2019-06", 4)
    end = nw.month_end(accounts, [home], day)
    assert end.total_minor == 51940000
    assert (end.bank_minor, end.investments_minor, end.cards_minor) == (2500000, 26200000, 160000)
    assert end.properties == {1: 42000000}
    assert end.loans == {4: 18600000}

    # An investment account with no rebuilt value counts at its earliest recorded balance.
    ira = nw.Account(
        5,
        "IRA",
        "investment",
        {"2026-11-30": 26000000, "2026-12-13": 26500000},
        history=_History({}),
    )
    assert nw.investment_value(ira, "2026-10-31") == nw.Part(26000000, held=True)
    assert nw.month_end([ira], [], "2026-10-31").total_minor == 26000000


def test_what_moved_net_worth():
    brokerage = nw.Account(
        1, "Brokerage", "investment", history=_History({}, {"2026-11-15": 149500})
    )
    before = nw.MonthEnd("2026-10-31", 1000000, 10000000, 0, {1: 40000000}, {}, 51000000)
    after = nw.MonthEnd("2026-11-30", 1190000, 10500000, 0, {1: 40100000}, {}, 51640500)
    (month,) = nw.what_moved([brokerage], [before, after])
    assert month == nw.Moved("2026-11-30", 640500, 190000, 350500, 100000)

    # A property bought in the month counts in saved, not in home values.
    cabin = nw.Property(2, "Cabin", 40000000, {}, "2026-11")
    ends = nw.month_ends([], [cabin], ["2026-10-31", "2026-11-30"])
    assert ends[0].properties == {2: None}
    (month,) = nw.what_moved([], ends)
    assert month == nw.Moved("2026-11-30", 40000000, 40000000, 0, 0)


def test_an_empty_investment_account_counts_as_0(store):
    profile, _ = store.create("home", PASSWORD)
    with profile.change() as connection:
        # Never held anything, no activity, every balance 0.00: exactly 0, never held (13.31).
        _account(connection, "Unused Brokerage", "investment", {"2026-11-20": 0, "2026-12-13": 0})
        # A zero balance with a holding recorded is not empty.
        sold = _account(connection, "Sold Out", "investment", {"2026-12-13": 0})
        security = connection.execute(
            "INSERT INTO securities (source_id, ticker, name, kind, cash_like)"
            " VALUES ('src-x', NULL, 'Invented Fund', 'mutual fund', 0)"
        ).lastrowid
        connection.execute(
            "INSERT INTO positions (account_id, security_id, on_date, quantity, currency)"
            " VALUES (?, ?, '2026-11-20', '0', 'USD')",
            (sold, security),
        )
    with profile.read() as connection:
        accounts, _ = nw.load(connection, {})
    profile.close()
    by_name = {account.name: account for account in accounts}
    empty = by_name["Unused Brokerage"]
    for day in ("2024-12-31", "2026-11-30", "2026-12-31"):
        assert nw.investment_value(empty, day) == nw.Part(0)
    days = ["2025-11-30", "2026-11-30"]
    assert nw.month_end([empty], [], "2025-11-30").total_minor == 0
    assert nw.held_parts([empty, by_name["Sold Out"]], [], days) == [
        nw.Held("Sold Out", "investment", None)
    ]
