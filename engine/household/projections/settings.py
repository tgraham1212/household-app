"""The settings the projections read (requirements 11.28 and 14.19, docs/projections.md).

Each category's Essential and Everyday flags, and the assumptions of Settings ›
Assumptions. The calculations read them only through `assumptions` and `category_flags`.

Layout 7 stores them in the profile: the flags as two columns of `categories`, started from
the written list below by name, and the assumptions as rows of `settings`. The written list
is kept here as well, so a test can check the starting values against it.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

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


KEYS = {
    "return_low": "projection.return_low",
    "return_expected": "projection.return_expected",
    "return_high": "projection.return_high",
    "raise": "projection.raise",
    "inflation": "projection.inflation",
    "left_over": "projection.left_over",
}
# The accepted range of each percent, and how the owner's view names it (requirement 14.19).
RANGES = {
    "return_low": (Decimal(-20), Decimal(30), "The low return"),
    "return_expected": (Decimal(-20), Decimal(30), "The expected return"),
    "return_high": (Decimal(-20), Decimal(30), "The high return"),
    "raise": (Decimal(-10), Decimal(20), "The income raise"),
    "inflation": (Decimal(0), Decimal(20), "Inflation"),
}
PLACES = Decimal("0.01")


def assumptions(profile: OpenProfile) -> Assumptions:
    """The assumptions the projections use: the owner's, else the defaults."""
    with profile.read() as connection:
        stored = dict(connection.execute("SELECT key, value FROM settings").fetchall())
    found = {}
    for name, field in (
        ("return_low", "return_low"),
        ("return_expected", "return_expected"),
        ("return_high", "return_high"),
        ("raise", "raise_"),
        ("inflation", "inflation"),
    ):
        try:
            found[field] = Decimal(stored[KEYS[name]])
        except (KeyError, InvalidOperation):
            found[field] = getattr(DEFAULTS, field)
    left_over = stored.get(KEYS["left_over"])
    found["left_over"] = left_over if left_over in ("cash", "investments") else DEFAULTS.left_over
    return Assumptions(**found)


def category_flags(profile: OpenProfile) -> dict[int, Flags]:
    """Each category's flags by its id, as the owner set them (requirement 11.28)."""
    with profile.read() as connection:
        rows = connection.execute("SELECT id, essential, everyday FROM categories").fetchall()
    return {
        row["id"]: Flags(essential=bool(row["essential"]), everyday=bool(row["everyday"]))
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


def _percent(name: str, given) -> Decimal:
    low, high, label = RANGES[name]
    plain = f"{label} must be a number from {low} to {high}."
    if isinstance(given, bool) or not isinstance(given, (int, float, str)):
        raise ProjectionProblem("invalid", plain)
    try:
        value = Decimal(str(given))
    except InvalidOperation:
        raise ProjectionProblem("invalid", plain) from None
    if not value.is_finite() or value < low or value > high:
        raise ProjectionProblem("invalid", f"{label} must be from {low} to {high}.")
    if value != value.quantize(PLACES):
        raise ProjectionProblem("invalid", f"{label} has at most 2 decimal places.")
    return value


def set_assumptions(profile: OpenProfile, given: dict) -> dict:
    """PUT /api/settings/assumptions: keep the owner's values, or put back the defaults
    (requirement 14.19). A value left out stays as it is; the tax rates are never touched."""
    if given.get("defaults") is True:
        chosen = DEFAULTS
    else:
        current = assumptions(profile)
        values = {
            "return_low": current.return_low,
            "return_expected": current.return_expected,
            "return_high": current.return_high,
            "raise_": current.raise_,
            "inflation": current.inflation,
            "left_over": current.left_over,
        }
        for name in RANGES:
            if name in given:
                values["raise_" if name == "raise" else name] = _percent(name, given[name])
        if "left_over" in given:
            if given["left_over"] not in ("cash", "investments"):
                raise ProjectionProblem("invalid", "Money left over goes to cash or investments.")
            values["left_over"] = given["left_over"]
        chosen = Assumptions(**values)
        if chosen.return_low > chosen.return_expected:
            raise ProjectionProblem(
                "invalid", "The low return must not be above the expected return."
            )
        if chosen.return_expected > chosen.return_high:
            raise ProjectionProblem(
                "invalid", "The expected return must not be above the high return."
            )
    with profile.change() as connection:
        for name, text in _values(chosen).items():
            connection.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?)"
                " ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                (KEYS[name], text),
            )
    return assumptions_answer(profile)


def set_category_flags(
    profile: OpenProfile, category_id: int, essential: bool | None, everyday: bool | None
) -> None:
    """Keep the owner's change to a category's flags (requirement 11.28). A flag left out
    stays as it is."""
    with profile.change() as connection:
        found = connection.execute(
            "SELECT 1 FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        if found is None:
            raise ProjectionProblem("missing", "That category does not exist.")
        if essential is not None:
            connection.execute(
                "UPDATE categories SET essential = ? WHERE id = ?", (int(essential), category_id)
            )
        if everyday is not None:
            connection.execute(
                "UPDATE categories SET everyday = ? WHERE id = ?", (int(everyday), category_id)
            )
