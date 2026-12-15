"""Adding, changing and removing a property (requirement 13.1; design Decision 8).

Only the owner's own requests write a property; a refresh never does. Each check refuses
the whole record, so nothing is saved by halves.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from household.protection.opened import OpenProfile

NAME_LIMIT = 60
TEXT_LIMIT = 120
USES = ("primary", "second")
VALUE_SOURCES = ("rentcast", "own")
_MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


class RealEstateProblem(Exception):
    """Something the owner asked for could not be done. `kind` names the reason: `invalid`
    or `missing`."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


@dataclass
class PropertyFields:
    name: str
    use: str
    street: str
    city: str
    state: str
    zip: str
    value_source: str
    beds: int | None = None
    baths: str | None = None
    square_feet: int | None = None
    bought_in: str | None = None
    own_value_minor: int | None = None
    loan_account_id: int | None = None


def _text(value: str, what: str, limit: int = TEXT_LIMIT) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise RealEstateProblem("invalid", f"{what} is needed.")
    if len(cleaned) > limit:
        raise RealEstateProblem("invalid", f"{what} can be at most {limit} characters.")
    return cleaned


def _baths(baths: str | None) -> str | None:
    if baths is None or not baths.strip():
        return None
    try:
        number = Decimal(baths.strip())
    except InvalidOperation:
        number = None
    if number is None or not number.is_finite() or number < 0 or number > 99:
        raise RealEstateProblem("invalid", "Baths is a number, such as 2 or 2.5.")
    return format(number.normalize(), "f")


def _checked(connection, fields: PropertyFields) -> PropertyFields:
    """The fields as they are stored, or a refusal naming the first one that is wrong."""
    if fields.use not in USES:
        raise RealEstateProblem("invalid", "A property is a primary residence or a second home.")
    state = fields.state.strip().upper()
    if not re.fullmatch(r"[A-Z]{2}", state):
        raise RealEstateProblem("invalid", "A state is its 2-letter code, such as VT.")
    zip_code = fields.zip.strip()
    if not re.fullmatch(r"\d{5}", zip_code):
        raise RealEstateProblem("invalid", "A ZIP code has 5 digits.")
    for number, what in ((fields.beds, "Beds"), (fields.square_feet, "Square feet")):
        if number is not None and not 0 <= number <= 1_000_000:
            raise RealEstateProblem("invalid", f"{what} is a whole number of 0 or more.")
    if fields.bought_in is not None and not _MONTH.fullmatch(fields.bought_in):
        raise RealEstateProblem("invalid", "The month bought is written as YYYY-MM.")
    if fields.value_source not in VALUE_SOURCES:
        raise RealEstateProblem("invalid", "A value comes from a RentCast estimate or your own.")
    if fields.value_source == "own" and fields.own_value_minor is None:
        raise RealEstateProblem("invalid", "Your own value is needed.")
    if fields.own_value_minor is not None and fields.own_value_minor <= 0:
        raise RealEstateProblem("invalid", "A value is more than 0.")
    if fields.loan_account_id is not None:
        found = connection.execute(
            "SELECT kind FROM accounts WHERE id = ?", (fields.loan_account_id,)
        ).fetchone()
        if found is None or found["kind"] != "loan":
            raise RealEstateProblem("invalid", "A property can be linked only to a loan account.")
    return PropertyFields(
        name=_text(fields.name, "A name", NAME_LIMIT),
        use=fields.use,
        street=_text(fields.street, "A street address"),
        city=_text(fields.city, "A city", NAME_LIMIT),
        state=state,
        zip=zip_code,
        value_source=fields.value_source,
        beds=fields.beds,
        baths=_baths(fields.baths),
        square_feet=fields.square_feet,
        bought_in=fields.bought_in,
        own_value_minor=fields.own_value_minor,
        loan_account_id=fields.loan_account_id,
    )


_COLUMNS = (
    "name",
    "use",
    "street",
    "city",
    "state",
    "zip",
    "beds",
    "baths",
    "square_feet",
    "bought_in",
    "value_source",
    "own_value_minor",
    "loan_account_id",
)


def _values(fields: PropertyFields) -> tuple:
    return tuple(getattr(fields, column) for column in _COLUMNS)


def _exists(connection, property_id: int) -> None:
    found = connection.execute("SELECT 1 FROM properties WHERE id = ?", (property_id,))
    if found.fetchone() is None:
        raise RealEstateProblem("missing", "There is no such property.")


def add_property(profile: OpenProfile, fields: PropertyFields) -> int:
    with profile.change() as connection:
        fields = _checked(connection, fields)
        cursor = connection.execute(
            f"INSERT INTO properties ({', '.join(_COLUMNS)})"  # noqa: S608 - fixed names
            f" VALUES ({', '.join('?' for _ in _COLUMNS)})",
            _values(fields),
        )
        return cursor.lastrowid


def change_property(profile: OpenProfile, property_id: int, fields: PropertyFields) -> None:
    """Replace a property's record. Its estimates are kept; each carries the address it was
    for, so a changed address is asked again at the next refresh (13.4)."""
    with profile.change() as connection:
        _exists(connection, property_id)
        fields = _checked(connection, fields)
        connection.execute(
            f"UPDATE properties SET {', '.join(f'{c} = ?' for c in _COLUMNS)}"  # noqa: S608 - fixed names
            " WHERE id = ?",
            (*_values(fields), property_id),
        )


def remove_property(profile: OpenProfile, property_id: int) -> None:
    """Remove a property and its estimates. A linked loan account is not touched."""
    with profile.change() as connection:
        _exists(connection, property_id)
        connection.execute("DELETE FROM home_estimates WHERE property_id = ?", (property_id,))
        connection.execute("DELETE FROM properties WHERE id = ?", (property_id,))


def loan_choices(connection) -> list[dict]:
    """The loan accounts a property can be linked to."""
    return [
        {"id": row["id"], "name": row["name"]}
        for row in connection.execute(
            "SELECT id, name FROM accounts WHERE kind = 'loan' ORDER BY name COLLATE NOCASE, id"
        )
    ]
