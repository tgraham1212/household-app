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
from household.sources import rentcast, zillow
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
            if error.code in (rentcast.KEY_REFUSED, rentcast.PLAN_INACTIVE, rentcast.OVER_LIMIT):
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


def message(read: dict, index: dict | None = None) -> str | None:
    """What the refresh says about home values, or None when there is nothing to say."""
    parts = []
    if read["estimates"]:
        count = len(read["estimates"])
        parts.append(f"{count} home value{'s were' if count > 1 else ' was'} read.")
    parts.extend(read["notes"])
    if index is not None:
        parts.extend(index["notes"])
    return " ".join(parts) or None


# -- Zillow's index (requirements 13.10 to 13.13; design Decision 2) ------------

READ_ON_SETTING = "zillow.read_on"
UPDATE_DAY = 17  # Zillow adds the previous month around the 16th; a day is left for it


def _previous_month_end(today: date) -> str:
    return (today.replace(day=1) - timedelta(days=1)).isoformat()


def index_wanted(connection, today: date) -> dict | None:
    """The ZIP codes and places to read Zillow's file for, or None when it is not time: no
    property, already read today, or every ZIP code held and Zillow's update not yet due."""
    rows = connection.execute("SELECT zip, city, state FROM properties").fetchall()
    if not rows:
        return None
    read_on = connection.execute(
        "SELECT value FROM settings WHERE key = ?", (READ_ON_SETTING,)
    ).fetchone()
    if read_on is not None and read_on["value"] == today.isoformat():
        return None
    places = {row["zip"]: (row["city"], row["state"]) for row in rows}
    held = {
        row[0]
        for row in connection.execute(
            "SELECT region FROM home_index WHERE area = 'zip' UNION SELECT zip FROM zip_metros"
        )
    }
    newest = connection.execute("SELECT MAX(month_end) FROM home_index").fetchone()[0]
    due = today.day >= UPDATE_DAY and (newest is None or newest < _previous_month_end(today))
    if set(places) <= held and not due:
        return None
    return {"places": places}


def read_index(wanted: dict | None, step=lambda text: None) -> dict:
    """Read Zillow's ZIP code file, and its metro file when a ZIP code is missing from the
    file or lacks months (13.12). Returns what to store and, in words, what was not read."""
    read: dict = {"read": False, "zips": {}, "metros": {}, "zip_metros": {}, "notes": []}
    if wanted is None:
        return read
    step("Reading Zillow's home values")
    places = wanted["places"]
    source = zillow.ZillowSource()
    try:
        found = source.fetch_zip_index(set(places), set(places.values()))
    except (CouldNotReach, Refused) as error:
        read["notes"].append(str(error))
        return read
    read["read"] = True
    metro_for: dict[str, str] = {}
    for code, place in places.items():
        row = found["zips"].get(code)
        if row is not None and row["values"]:
            read["zips"][code] = row["values"]
            lacks = found["first_month"] is not None and min(row["values"]) > found["first_month"]
            if lacks and row["metro"]:
                metro_for[code] = row["metro"]
        elif found["place_metros"].get(place):
            metro_for[code] = found["place_metros"][place]
    if metro_for:
        try:
            metros = source.fetch_metro_index(set(metro_for.values()))
        except (CouldNotReach, Refused) as error:
            read["notes"].append(str(error))
            metros = {}
        for code, name in metro_for.items():
            if name in metros and metros[name]["values"]:
                read["metros"][name] = metros[name]["values"]
                read["zip_metros"][code] = name
    return read


def store_index(connection, read: dict, today: date) -> int:
    """Keep the values read, one record per area per month with the later figure (13.13),
    and only for the properties' ZIP codes and their metro areas. Returns how many records
    changed; the day of the read is kept apart from that count."""
    if not read["read"]:
        return 0
    changed = 0
    series = [("zip", code, values) for code, values in read["zips"].items()]
    series += [("metro", name, values) for name, values in read["metros"].items()]
    for area, region, values in series:
        for month_end, value in values.items():
            changed += connection.execute(
                "INSERT INTO home_index (area, region, month_end, value) VALUES (?, ?, ?, ?)"
                " ON CONFLICT (area, region, month_end) DO UPDATE SET value = excluded.value"
                " WHERE value <> excluded.value",
                (area, region, month_end, value),
            ).rowcount
    for code, name in read["zip_metros"].items():
        changed += connection.execute(
            "INSERT INTO zip_metros (zip, metro) VALUES (?, ?)"
            " ON CONFLICT (zip) DO UPDATE SET metro = excluded.metro WHERE metro <> excluded.metro",
            (code, name),
        ).rowcount
    # Areas no property is in any more are not kept.
    changed += connection.execute(
        "DELETE FROM zip_metros WHERE zip NOT IN (SELECT zip FROM properties)"
    ).rowcount
    changed += connection.execute(
        "DELETE FROM home_index WHERE (area = 'zip' AND region NOT IN (SELECT zip FROM properties))"
        " OR (area = 'metro' AND region NOT IN (SELECT metro FROM zip_metros))"
    ).rowcount
    connection.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?)"
        " ON CONFLICT (key) DO UPDATE SET value = excluded.value",
        (READ_ON_SETTING, today.isoformat()),
    )
    return changed
