"""Zillow's public home value index as an index source (Calc 16).

Zillow publishes the typical home value (ZHVI) of every ZIP code and metro area in the
country, month by month, as two national files. The app downloads a whole file with a plain
HTTP GET through net.get_lines to files.zillowstatic.com, which is on the allow list
(engine/household/allowed_hosts.py). The request carries no query, no key and nothing about
the owner, so Zillow cannot tell which rows the app keeps (requirement 13.10). The file is
read a line at a time and only the rows asked for are kept (13.12); it is never held whole.
See docs/assets.md.
"""

from __future__ import annotations

import csv
import re
from decimal import Decimal, InvalidOperation

from household import net
from household.sources.base import CouldNotReach, IndexSource, Refused

_FOLDER = "https://files.zillowstatic.com/research/public_csvs/zhvi"
ZIP_URL = f"{_FOLDER}/Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
METRO_URL = f"{_FOLDER}/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"

NOT_FOUND = "NOT_FOUND"

_MONTH = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _row(line: str) -> list[str]:
    return next(csv.reader([line]))


def _values(header: list[str], row: list[str]) -> dict[str, str]:
    """The month columns that hold a number, as exact decimal text (13.13)."""
    values = {}
    for name, cell in zip(header, row, strict=False):
        cell = cell.strip()
        if not cell or not _MONTH.match(name):
            continue
        try:
            number = Decimal(cell)
        except InvalidOperation:
            continue
        if number.is_finite():
            values[name] = cell
    return values


def metro_matches(full_name: str, short_name: str) -> bool:
    """Whether the metro file's short name ("Houston, TX") is the ZIP file's full one
    ("Houston-The Woodlands-Sugar Land, TX"): the short city begins the full city part, up
    to a "-" or its end, and the short state is the full name's first state."""
    full_city, _, full_states = full_name.rpartition(", ")
    short_city, _, short_state = short_name.rpartition(", ")
    if not full_city or not short_city:
        return False
    first_state = full_states.split("-")[0].strip()
    same_city = full_city == short_city or full_city.startswith(short_city + "-")
    return same_city and first_state == short_state.strip()


class ZillowSource(IndexSource):
    """Zillow's two national files. It can only fetch."""

    def _lines(self, url: str):
        try:
            yield from net.get_lines(url, timeout=120.0)
        except net.Unreachable as error:
            raise CouldNotReach("Zillow could not be reached.") from error
        except net.HttpError as error:
            if error.status == 404:
                raise Refused("Zillow's file was not found.", NOT_FOUND) from None
            raise Refused(f"Refused by Zillow ({error.status}).", f"HTTP_{error.status}") from None

    def fetch_zip_index(self, zips: set[str], places: set[tuple[str, str]]) -> dict:
        wanted = {code.strip().zfill(5) for code in zips}
        cities = {city for city, _ in places}
        found: dict[str, dict] = {}
        place_metros: dict[tuple[str, str], str] = {}
        lines = self._lines(ZIP_URL)
        header = _row(next(lines, ""))
        at = {name: number for number, name in enumerate(header)}
        if not {"RegionName", "State", "City", "Metro"} <= set(at):
            raise Refused("Zillow's file could not be read.", "UNREADABLE_FILE")
        for line in lines:
            # Most lines are of no interest: a quick look first, the full reading after.
            if not any(code in line for code in wanted) and not any(c in line for c in cities):
                continue
            row = _row(line)
            if len(row) < len(header):
                continue
            code = row[at["RegionName"]].strip().zfill(5)
            place = (row[at["City"]].strip(), row[at["State"]].strip())
            metro = row[at["Metro"]].strip() or None
            if code in wanted:
                found[code] = {"metro": metro, "values": _values(header, row)}
            if place in places and metro and place not in place_metros:
                place_metros[place] = metro
        months = [name for name in header if _MONTH.match(name)]
        first_month = min(months) if months else None
        return {"zips": found, "place_metros": place_metros, "first_month": first_month}

    def fetch_metro_index(self, names: set[str]) -> dict:
        found: dict[str, dict] = {}
        lines = self._lines(METRO_URL)
        header = _row(next(lines, ""))
        at = {name: number for number, name in enumerate(header)}
        if "RegionName" not in at:
            raise Refused("Zillow's file could not be read.", "UNREADABLE_FILE")
        for line in lines:
            row = _row(line)
            if len(row) < len(header):
                continue
            short = row[at["RegionName"]].strip()
            for name in names:
                matched = found.get(name)
                # The longest short name that matches wins ("Winston-Salem" over "Winston").
                if metro_matches(name, short) and (
                    matched is None or len(short) > len(matched["metro"])
                ):
                    found[name] = {"metro": short, "values": _values(header, row)}
        return found
