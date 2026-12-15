"""Home values in the refresh: RentCast's estimates (requirements 13.4 to 13.9 and 13.17;
design Decision 1). See docs/assets.md.

RentCast is asked only from a refresh the owner started, for each property valued by
RentCast that holds no estimate for its current address from the last 30 days, oldest
estimate first. The count of requests sent this month is kept per PC in settings.json and
saved before each request, so a crash or a lost answer can only over-count. The app stops
itself at 10 requests a month; RentCast's free tier is 50.

Nothing is stored here: the refresh stores what was read in its one save.
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta

from household.profiles import ProfileStore, SaveFailed
from household.sources import rentcast
from household.sources.base import CouldNotReach, Refused

LIMIT = 10  # requests a month on this PC, the app's own stop
FREE = 50  # RentCast's free requests a month
DUE_DAYS = 30
COUNT_SETTING = "rentcast_requests"


def month_count(profiles: ProfileStore, today: date) -> int:
    """Requests sent to RentCast from this PC in `today`'s month (13.6, 13.7)."""
    counts = profiles.setting(COUNT_SETTING)
    if not isinstance(counts, dict):
        return 0
    found = counts.get(today.strftime("%Y-%m"))
    return found if isinstance(found, int) and found > 0 else 0


def _count_one(profiles: ProfileStore, today: date) -> None:
    """Count a request before it is sent. Months before this one are dropped."""
    month = today.strftime("%Y-%m")
    profiles.set_setting(COUNT_SETTING, {month: month_count(profiles, today) + 1})


def due(connection, today: date) -> list[dict]:
    """The properties to ask RentCast about, oldest estimate first (13.4)."""
    since = (today - timedelta(days=DUE_DAYS)).isoformat()
    found = []
    for row in connection.execute(
        "SELECT id, name, street, city, state, zip, beds, baths, square_feet FROM properties"
        " WHERE value_source = 'rentcast' ORDER BY id"
    ):
        address = rentcast.address_text(row["street"], row["city"], row["state"], row["zip"])
        latest = connection.execute(
            "SELECT MAX(on_date) FROM home_estimates WHERE property_id = ?", (row["id"],)
        ).fetchone()[0]
        recent = connection.execute(
            "SELECT 1 FROM home_estimates WHERE property_id = ? AND address = ? AND on_date >= ?",
            (row["id"], address, since),
        ).fetchone()
        if recent is None:
            details = {
                "beds": row["beds"],
                "baths": row["baths"],
                "square_feet": row["square_feet"],
            }
            found.append(
                {"id": row["id"], "name": row["name"], "address": address,
                 "details": details, "latest": latest or ""}
            )  # fmt: skip
    return sorted(found, key=lambda one: (one["latest"], one["id"]))


def _next_month(today: date) -> str:
    return calendar.month_name[today.month % 12 + 1]


def read_estimates(properties: list[dict], profiles: ProfileStore, today: date) -> dict:
    """Ask RentCast about each property due, within the month's limit.

    Returns {"estimates": [...], "notes": [...]}: each estimate ready to store, and each
    thing not read, in words (13.6, 13.9)."""
    read: dict = {"estimates": [], "notes": []}
    if not properties:
        return read
    key = rentcast.stored_key()
    if key is None:
        read["notes"].append("Home values were not read: no RentCast key is held on this PC.")
        return read
    source = rentcast.RentCastSource(key)
    for place, prop in enumerate(properties):
        if month_count(profiles, today) >= LIMIT:
            left = ", ".join(one["name"] for one in properties[place:])
            read["notes"].append(
                f"The app's limit of {LIMIT} RentCast requests this month is reached;"
                f" {left} will be read in {_next_month(today)}."
            )
            break
        try:
            _count_one(profiles, today)
        except SaveFailed:
            read["notes"].append("RentCast was not asked: its count could not be saved.")
            break
        try:
            estimate = source.fetch_value_estimate(prop["address"], prop["details"])
        except CouldNotReach as error:
            read["notes"].append(str(error))
            break
        except Refused as error:
            if error.code in (rentcast.KEY_REFUSED, rentcast.OVER_LIMIT):
                read["notes"].append(str(error))
                break
            read["notes"].append(f"{error} {prop['name']} was not read.")
            continue
        if estimate is None:
            read["notes"].append(f"RentCast has no estimate for {prop['name']}.")
            continue
        read["estimates"].append(
            {"property_id": prop["id"], "on_date": today.isoformat(),
             "address": prop["address"], **estimate}
        )  # fmt: skip
    return read


def store_estimates(connection, estimates: list[dict]) -> int:
    """Keep each estimate whose property is still there. Returns how many were written."""
    written = 0
    for estimate in estimates:
        still_there = connection.execute(
            "SELECT 1 FROM properties WHERE id = ?", (estimate["property_id"],)
        ).fetchone()
        if still_there is None:
            continue
        connection.execute(
            "INSERT OR REPLACE INTO home_estimates (property_id, on_date, address, value_minor,"
            " low_minor, high_minor, currency) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (estimate["property_id"], estimate["on_date"], estimate["address"],
             estimate["value_minor"], estimate["low_minor"], estimate["high_minor"],
             estimate["currency"]),
        )  # fmt: skip
        written += 1
    return written


def message(read: dict) -> str | None:
    """What the refresh says about home values, or None when nothing was asked."""
    parts = []
    if read["estimates"]:
        count = len(read["estimates"])
        parts.append(f"{count} home value{'s were' if count > 1 else ' was'} read.")
    parts.extend(read["notes"])
    return " ".join(parts) or None
