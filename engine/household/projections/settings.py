"""The settings the projections read (requirements 11.28 and 14.19, docs/projections.md).

Each category's Essential and Everyday flags, and the assumptions of Settings ›
Assumptions. The calculations read them only through `assumptions` and `category_flags`.

Until layout 7 (piece A of change projections) stores them, these answer the defaults: the
flags from the written list below, matched by category name, and the default assumptions.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from household.projections import ProjectionProblem
from household.protection.opened import OpenProfile


@dataclass(frozen=True)
class Assumptions:
    """Percent a year, as exact decimals (4.5 means 4.5%), and where money left over goes."""

    return_low: Decimal
    return_expected: Decimal
    return_high: Decimal
    raise_: Decimal
    inflation: Decimal
    left_over: str  # "cash" or "investments"


DEFAULTS = Assumptions(
    return_low=Decimal("4.5"),
    return_expected=Decimal("7.5"),
    return_high=Decimal("9.5"),
    raise_=Decimal("3.5"),
    inflation=Decimal("2.5"),
    left_over="cash",
)


@dataclass(frozen=True)
class Flags:
    essential: bool
    everyday: bool


# The written list of requirement 11.28 (design Decision 2): the starting spending
# categories that are Essential, and those that are Everyday. Every other category is
# Discretionary and not Everyday.
ESSENTIAL = frozenset(
    {
        "Mortgage/rent", "Property taxes", "HOA/common charges", "Home insurance",
        "Maintenance & repairs",
        "Electricity", "Gas/oil", "Water & sewer", "Trash", "Phone", "Internet",
        "Groceries",
        "Car payment/lease", "Fuel", "Auto insurance", "Repairs", "Parking & tolls",
        "Public transit", "Registration & fees", "Tickets",
        "Health insurance", "Doctor & dentist", "Pharmacy", "Life insurance",
        "Personal supplies",
        "Childcare & babysitting", "Tuition & school fees", "School supplies",
        "Pet supplies", "Vet",
        "Federal tax", "State & local tax", "Lawyer", "Accountant & tax prep",
        "Student loan", "Personal loan",
        "Bank fees", "Postage",
    }
)  # fmt: skip
EVERYDAY = frozenset(
    {
        "Groceries", "Dining out", "Fast food & coffee",
        "Fuel", "Parking & tolls", "Public transit", "Taxi & rideshare",
        "Pharmacy", "Personal supplies", "Pet supplies",
    }
)  # fmt: skip


def assumptions(profile: OpenProfile) -> Assumptions:
    """The assumptions the projections use. Piece A reads them from the profile."""
    return DEFAULTS


def category_flags(profile: OpenProfile) -> dict[int, Flags]:
    """Each category's flags by its id. Piece A reads them from the profile's columns."""
    with profile.read() as connection:
        rows = connection.execute("SELECT id, name FROM categories").fetchall()
    return {
        row["id"]: Flags(essential=row["name"] in ESSENTIAL, everyday=row["name"] in EVERYDAY)
        for row in rows
    }


def _text(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _values(chosen: Assumptions) -> dict:
    return {
        "return_low": _text(chosen.return_low),
        "return_expected": _text(chosen.return_expected),
        "return_high": _text(chosen.return_high),
        "raise": _text(chosen.raise_),
        "inflation": _text(chosen.inflation),
        "left_over": chosen.left_over,
    }


def shown(chosen: Assumptions) -> dict:
    """The assumptions as the screen reads them: exact percent text."""
    return _values(chosen)


def assumptions_answer(profile: OpenProfile) -> dict:
    """GET /api/settings/assumptions: the assumptions and their defaults."""
    return {**_values(assumptions(profile)), "defaults": _values(DEFAULTS)}


def set_assumptions(profile: OpenProfile, given: dict) -> dict:
    """PUT /api/settings/assumptions. Piece A keeps them (requirement 14.19)."""
    raise ProjectionProblem("not_built", "Keeping the assumptions is not built yet.")


def set_category_flags(
    profile: OpenProfile, category_id: int, essential: bool | None, everyday: bool | None
) -> None:
    """Keep the owner's change to a category's flags. Piece A keeps them (requirement 11.28)."""
    raise ProjectionProblem("not_built", "Keeping a category's settings is not built yet.")
