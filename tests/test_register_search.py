"""The Register's search, category filter and sort (requirements 11.40 to 11.43, design
Decisions 1 to 3), on a small invented profile."""

from datetime import date

import pytest
from household.cashflow import records, views
from household.cashflow.records import CashFlowProblem
from protection_tools import PASSWORD

TODAY = date(2026, 12, 12)


@pytest.fixture
def profile(store):
    opened, _ = store.create("home", PASSWORD)
    with opened.change() as connection:
        connection.execute(
            "INSERT INTO accounts (id, name, kind, currency)"
            " VALUES (1, 'Rewards Card', 'credit_card', 'USD')"
        )
        connection.execute(
            "INSERT INTO accounts (id, name, kind, currency)"
            " VALUES (2, 'Everyday', 'checking', 'USD')"
        )
    yield opened
    opened.close()


def _add(profile, description, on, minor, account=2, merchant=None) -> int:
    with profile.change() as connection:
        return connection.execute(
            "INSERT INTO transactions (account_id, posted_on, description, merchant,"
            " amount_minor, currency, pending) VALUES (?, ?, ?, ?, ?, 'USD', 0)",
            (account, on.isoformat(), description, merchant, minor),
        ).lastrowid


def _ask(profile, **narrow) -> dict:
    return views.transactions(
        profile,
        narrow.pop("account", None),
        narrow.pop("page", 1),
        narrow.pop("show", "all"),
        TODAY,
        **narrow,
    )


def _ids(profile, **narrow) -> list[int]:
    return [t["id"] for t in _ask(profile, **narrow)["transactions"]]


@pytest.fixture
def shop(profile) -> dict[str, int]:
    return {
        "farm": _add(profile, "Saturday Farmers Market", date(2026, 12, 5), -4833),
        "stall": _add(profile, "FARMERS MARKET STALL", date(2026, 12, 6), 4833),
        "cafe_a": _add(profile, "Corner Cafe", date(2026, 12, 1), -4800),
        "cafe_b": _add(profile, "Corner Cafe", date(2026, 12, 2), 4899),
        "cafe_c": _add(profile, "Corner Cafe", date(2026, 12, 3), -4900),
        "fuel": _add(profile, "SQ *FUEL STOP 7702", date(2026, 12, 4), -2000),
        "rent": _add(profile, "Monthly Rent", date(2026, 12, 7), -120400),
        "hold": _add(profile, "Rent hold", date(2026, 12, 8), None, merchant="Lakeside Bakery"),
    }


def test_search_finds_words_and_amounts(profile, shop):
    def found(text) -> set[str]:
        by_id = {v: k for k, v in shop.items()}
        return {by_id[i] for i in _ids(profile, q=text)}

    # Every word, in any order, case ignored (11.40 "Words").
    assert found("farmers market") == {"farm", "stall"}
    assert found("MARKET Farmers") == {"farm", "stall"}
    assert found("farmers cafe") == set()
    assert found("  farmers   market  ") == {"farm", "stall"}
    # The description as the bank wrote it, the merchant, and the vendor's name.
    assert found("7702") == {"fuel"}
    assert found("sq") == {"fuel"}
    assert found("lakeside") == {"hold"}
    assert found("fuel stop") == {"fuel"}
    # An amount with cents: exactly that amount, the sign ignored.
    assert found("48.33") == {"farm", "stall"}
    assert found("-48.33") == {"farm", "stall"}
    assert found("$48.33") == {"farm", "stall"}
    assert found("48.9") == set()
    # A whole dollar: 48.00 to 48.99, in or out.
    assert found("$48") == {"farm", "stall", "cafe_a", "cafe_b"}
    assert found("48") == {"farm", "stall", "cafe_a", "cafe_b"}
    assert found("cafe 48.99") == {"cafe_b"}
    # A thousands comma reads as a number.
    assert found("1,204") == {"rent"}
    # A transaction with no amount matches by text only.
    assert found("bakery 48") == set()
    assert found("rent") == {"rent", "hold"}
    # No search, or only spaces, is no search.
    assert len(_ids(profile, q="")) == len(shop)
    assert len(_ids(profile, q="   ")) == len(shop)
    # A hundred characters are taken; more are refused.
    assert _ids(profile, q="x" * 100) == []
    with pytest.raises(CashFlowProblem):
        _ask(profile, q="x" * 101)


def test_search_counts_and_pages(profile, shop):
    answer = _ask(profile, q="farmers")
    assert (answer["total"], answer["of"]) == (2, len(shop))
    # The To sort count stays the count before the search.
    assert answer["to_sort"] == len(shop)
    # Of counts what the account and Show hold, before the search.
    assert _ask(profile, account=1, q="farmers")["of"] == 0
    assert _ask(profile, account=2, q="farmers")["of"] == len(shop)
    # More than a page of matches pages through all of them, 100 to a page.
    for i in range(230):
        _add(profile, "Weekly Market", date(2026, 1, 1), -100 - i, account=1)
    first = _ask(profile, q="market")
    assert (first["total"], first["pages"], len(first["transactions"])) == (232, 3, 100)
    third = _ask(profile, q="market", page=3)
    assert len(third["transactions"]) == 32
    seen = [t["id"] for p in (1, 2, 3) for t in _ask(profile, q="market", page=p)["transactions"]]
    assert len(set(seen)) == 232


@pytest.fixture
def sorted_up(profile) -> dict[str, int]:
    """Two groups, the first added second in the owner's order, with categories whose
    order differs from their names; one transaction in each category and one to sort."""
    first = records.add_group(profile, "Zeta Home", "spending")
    second = records.add_group(profile, "Alpha Fun", "spending")
    ids = {
        "utilities": records.add_category(profile, first, "Utilities Test"),
        "repairs": records.add_category(profile, first, "Repairs Test"),
        "games": records.add_category(profile, second, "Games Test"),
    }
    made = {
        "u": _add(profile, "Power bill", date(2026, 12, 1), -9000, account=1),
        "r": _add(profile, "Roof patch", date(2026, 12, 2), -30000, account=2),
        "g": _add(profile, "Game store", date(2026, 12, 3), -2500, account=1),
        "n": _add(profile, "Mystery", date(2026, 12, 4), -700, account=2),
        "g2": _add(profile, "Game store", date(2026, 12, 9), 1500, account=2),
    }
    for key, category in (("u", "utilities"), ("r", "repairs"), ("g", "games"), ("g2", "games")):
        records.set_transaction_category(profile, made[key], ids[category], False, TODAY)
    return {**made, **{f"cat_{k}": v for k, v in ids.items()}}


def test_category_heading(profile, sorted_up):
    made = sorted_up
    # Sorted by group, then category, in the owner's order, newest first within a category,
    # and what is still to sort last.
    answer = _ask(profile, sort="category", order="asc")
    assert [t["id"] for t in answer["transactions"]] == [
        made["u"],  # Zeta Home was added first, so it comes first; Utilities before Repairs
        made["r"],
        made["g2"],  # Alpha Fun, newest first within Games
        made["g"],
        made["n"],
    ]
    # A category's transactions only; to-sort ones are kept only when none is chosen.
    only = _ids(profile, categories=str(made["cat_games"]))
    assert only == [made["g2"], made["g"]]
    both = _ids(profile, categories=f"{made['cat_utilities']},{made['cat_games']}")
    assert set(both) == {made["u"], made["g"], made["g2"]}
    assert made["n"] in _ids(profile)
    # Of counts before the categories; total counts the matches; To sort stays.
    answer = _ask(profile, categories=str(made["cat_games"]))
    assert (answer["total"], answer["of"], answer["to_sort"]) == (2, 5, 1)
    # Search and categories work together.
    assert _ids(profile, q="game", categories=str(made["cat_utilities"])) == []
    # A category that is not the profile's is refused.
    with pytest.raises(CashFlowProblem):
        _ask(profile, categories="9999")
    with pytest.raises(CashFlowProblem):
        _ask(profile, categories=f"{made['cat_games']},9999")


def test_sort_by_category_follows_the_owner_moving_a_group(profile, sorted_up):
    records.change_group(profile, _group_of(profile, "Alpha Fun"), position=1)
    answer = _ask(profile, sort="category")
    assert [t["category"]["name"] if t["category"] else None for t in answer["transactions"]] == [
        "Games Test",
        "Games Test",
        "Utilities Test",
        "Repairs Test",
        None,
    ]


def _group_of(profile, name) -> int:
    with profile.read() as connection:
        return connection.execute(
            "SELECT id FROM category_groups WHERE name = ?", (name,)
        ).fetchone()[0]


def test_sort_by_column(profile, sorted_up):
    made = sorted_up
    # Date: newest first by default, oldest first when turned around; ties by id.
    assert _ids(profile) == [made["g2"], made["n"], made["g"], made["r"], made["u"]]
    assert _ids(profile, sort="date", order="asc") == [
        made["u"],
        made["r"],
        made["g"],
        made["n"],
        made["g2"],
    ]
    same_day = [_add(profile, "Same day", date(2026, 12, 10), -100) for _ in range(3)]
    assert _ids(profile)[:3] == same_day[::-1]
    assert _ids(profile, sort="date", order="asc")[-3:] == same_day
    # Account: by the account's name, then newest first within an account.
    by_account = _ask(profile, sort="account")["transactions"]
    assert [t["account"] for t in by_account] == ["Everyday"] * 6 + ["Rewards Card"] * 2
    assert [t["id"] for t in by_account if t["account"] == "Rewards Card"] == [made["g"], made["u"]]
    assert [t["account"] for t in _ask(profile, sort="account", order="desc")["transactions"]][
        0
    ] == "Rewards Card"
    # Description: the vendor's name, case ignored; equal names newest first.
    names = [t["vendor"] for t in _ask(profile, sort="description")["transactions"]]
    assert names == sorted(names, key=str.casefold)
    games = [
        t["id"]
        for t in _ask(profile, sort="description")["transactions"]
        if t["vendor"] == "Game store"
    ]
    assert games == [made["g2"], made["g"]]
    descending = [
        t["vendor"] for t in _ask(profile, sort="description", order="desc")["transactions"]
    ]
    assert descending == sorted(descending, key=str.casefold, reverse=True)
    # Amount: out first by default (the largest amount out), in first when turned around.
    amounts = [t["amount"]["minor"] for t in _ask(profile, sort="amount")["transactions"]]
    assert amounts == sorted(amounts)
    assert amounts[0] == -30000
    amounts = [
        t["amount"]["minor"] for t in _ask(profile, sort="amount", order="desc")["transactions"]
    ]
    assert amounts == sorted(amounts, reverse=True)
    assert amounts[0] == 1500
    # Equal values stay newest first whichever way the column runs.
    for order in ("asc", "desc"):
        listed = _ask(profile, sort="amount", order=order)["transactions"]
        equal = [t["id"] for t in listed if t["amount"]["minor"] == -100]
        assert equal == same_day[::-1]
    # A transaction with no amount is listed last either way.
    blank = _add(profile, "Waiting", date(2026, 12, 11), None)
    assert _ids(profile, sort="amount")[-1] == blank
    assert _ids(profile, sort="amount", order="desc")[-1] == blank
