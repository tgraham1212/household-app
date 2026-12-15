"""A stand-in for Zillow's two national files. No test reaches the real service.

It serves small files with Zillow's real columns, in the shape Zillow publishes them: the ZIP
code file names metro areas in full ("Springfield-Example Valley, IL-MO"), the metro file
briefly ("Springfield, IL"), and its first row is the United States. All places, ZIP codes
and values are invented.

    zillow = ZillowDouble()
    zillow.zip_row("00000", "Springfield", "IL", "Springfield-Example Valley, IL-MO",
                   zillow.months("2000-01", "2026-11", start=100000, step=500))
    zillow.metro_row("Springfield, IL", {...})

Every request is recorded in `zillow.requests` as (url, headers).
"""

from __future__ import annotations

import calendar
import csv
import io
from urllib.parse import urlsplit

from household import net

HOST = "files.zillowstatic.com"
ZIP_PATH = "/research/public_csvs/zhvi/Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
METRO_PATH = "/research/public_csvs/zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"

ZIP_COLUMNS = [
    "RegionID",
    "SizeRank",
    "RegionName",
    "RegionType",
    "StateName",
    "State",
    "City",
    "Metro",
    "CountyName",
]
METRO_COLUMNS = ["RegionID", "SizeRank", "RegionName", "RegionType", "StateName"]


def month_end(month: str) -> str:
    year, number = (int(part) for part in month.split("-"))
    return f"{year:04d}-{number:02d}-{calendar.monthrange(year, number)[1]:02d}"


class ZillowDouble:
    def __init__(self) -> None:
        self.zip_rows: list[dict] = []
        self.metro_rows: list[dict] = [
            {"RegionName": "United States", "RegionType": "country", "values": {}}
        ]
        self.requests: list[tuple[str, dict]] = []
        self.offline = False
        self.missing = False  # answer 404, as when Zillow moves its files

    # -- setting the scene ------------------------------------------------------

    @staticmethod
    def months(first: str, last: str, start: float, step: float) -> dict[str, str]:
        """Invented values for each month end from `first` to `last` ("YYYY-MM")."""
        values, (year, month), number = {}, (int(p) for p in first.split("-")), 0
        while f"{year:04d}-{month:02d}" <= last:
            values[month_end(f"{year:04d}-{month:02d}")] = f"{start + step * number:.4f}"
            number += 1
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
        return values

    def zip_row(self, code: str, city: str, state: str, metro: str, values: dict) -> None:
        self.zip_rows.append(
            {
                "RegionName": code,
                "RegionType": "zip",
                "StateName": state,
                "State": state,
                "City": city,
                "Metro": metro,
                "CountyName": "Example County",
                "values": values,
            }
        )

    def metro_row(self, name: str, values: dict) -> None:
        self.metro_rows.append({"RegionName": name, "RegionType": "msa", "values": values})

    def paths_asked(self) -> list[str]:
        return [urlsplit(url).path for url, _ in self.requests]

    # -- answering --------------------------------------------------------------

    @staticmethod
    def _file(columns: list[str], rows: list[dict]) -> str:
        months = sorted({month for row in rows for month in row["values"]})
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(columns + months)
        for number, row in enumerate(rows):
            fixed = [str(number + 1), str(number)] + [row.get(name, "") for name in columns[2:]]
            writer.writerow(fixed + [row["values"].get(month, "") for month in months])
        return out.getvalue()

    def open_stream(self, request, timeout: float):
        """Takes the place of household.net.open_stream for requests to Zillow."""
        parts = urlsplit(request.full_url)
        assert parts.scheme == "https" and parts.hostname == HOST, request.full_url
        assert request.get_method() == "GET" and request.data is None
        headers = {name.lower(): value for name, value in request.header_items()}
        self.requests.append((request.full_url, headers))
        if self.offline:
            raise net.Unreachable("no connection to the internet")
        if self.missing or parts.path not in (ZIP_PATH, METRO_PATH):
            raise net.HttpError(404, b"<Error><Code>NoSuchKey</Code></Error>")
        if parts.path == ZIP_PATH:
            text = self._file(ZIP_COLUMNS, self.zip_rows)
        else:
            text = self._file(METRO_COLUMNS, self.metro_rows)
        # Served with a byte-order mark and CRLF line ends, so the reader copes with both.
        data = ("﻿" + text.replace("\n", "\r\n")).encode("utf-8")
        yield from io.BytesIO(data)
