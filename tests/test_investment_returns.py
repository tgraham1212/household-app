"""Requirements 12.8 to 12.18: what the investment accounts held, and how they did."""

import re
from datetime import date
from pathlib import Path

import pytest
from household.connections import views
from household.connections.refresh import refresh
from household.investments import accounts as investment_accounts
from plaid_double import Login, account, connected
from protection_tools import PASSWORD

DAY = date(2027, 1, 10)
NOW = "2027-01-10T15:00:00Z"
DOC = Path(__file__).resolve().parents[1] / "docs" / "investments.md"


@pytest.fixture
def home(store):
    profile, _ = store.create("home", PASSWORD)
    yield profile
    profile.close()


def _documented_subtypes() -> set[str]:
    text = DOC.read_text(encoding="utf-8")
    listed = text.split("<!-- retirement-subtypes")[1].split("<!-- end of retirement-subtypes")[0]
    return {name.lower() for name in re.findall(r"`([^`]+)`", listed)}


def _types(profile) -> dict[str, tuple[str | None, bool]]:
    return {
        one["name"]: (one["investment_type"], one["investment_type_set_by_owner"])
        for one in views.accounts(profile)
    }


# -- requirement 12.8 -----------------------------------------------------------


def test_retirement_or_brokerage(store, home, double):
    login = Login(
        "Example Brokerage",
        accounts=[
            account("k1-ira-0001", "Rollover IRA", "investment", "ira", 1000.0),
            account("k1-401-0002", "Work 401k", "investment", "401k", 2000.0),
            account("k1-brk-0003", "Taxable", "investment", "brokerage", 3000.0),
            account("k1-chk-0004", "Sweep Checking", "depository", "checking", 40.0),
        ],
        products=["investments"],
    )
    connected(home, double, login)
    refresh(home, store, DAY, NOW)

    # Reported subtypes: ira and 401k are Retirement, brokerage is Brokerage.
    assert _types(home) == {
        "Rollover IRA": ("retirement", False),
        "Work 401k": ("retirement", False),
        "Taxable": ("brokerage", False),
        "Sweep Checking": (None, False),
    }

    # The owner's choice is kept by a later refresh.
    taxable = next(one["id"] for one in views.accounts(home) if one["name"] == "Taxable")
    investment_accounts.set_type(home, taxable, "retirement")
    refresh(home, store, DAY, "2027-01-10T18:00:00Z")
    assert _types(home)["Taxable"] == ("retirement", True)
    # And given back, it follows its subtype again.
    investment_accounts.set_type(home, taxable, None)
    assert _types(home)["Taxable"] == ("brokerage", False)

    # Every subtype in docs/investments.md is Retirement, and the code holds no other.
    documented = _documented_subtypes()
    assert len(documented) == 33
    assert documented == investment_accounts.RETIREMENT_SUBTYPES
    for subtype in documented:
        assert investment_accounts.type_of(subtype) == "retirement", subtype
        assert investment_accounts.type_of(subtype.upper()) == "retirement", subtype
    for other in ("brokerage", "cash management", "mutual fund", "trust", "", None):
        assert investment_accounts.type_of(other) == "brokerage", other
