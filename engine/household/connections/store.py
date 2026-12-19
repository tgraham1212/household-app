"""The connections of a profile, and the logins held on this PC.

A connection is one login at Plaid: one sign-in at one institution. The
profile holds a row for it in `connections`. The login's access token is not
in the profile: it stays in Windows Credential Manager (requirement 2.13), so
a copy of the profile carries no credential.

Credential Manager holds, under the app's service name:

    plaid-client-id, plaid-secret   the app's own keys at Plaid
    plaid-user-id                   a random label Plaid requires for the user
    plaid-items                     the ids of the logins held on this PC
    plaid-access:<login id>         one access token per login

Nothing here removes a login or a token. Plaid's free plan allows 10 logins
for the life of the account, and a removed login does not give its place back.
"""

from __future__ import annotations

import json
import uuid
from datetime import date

from household import secrets
from household.demo import DEMO_NAME
from household.protection.opened import OpenProfile
from household.sources import plaid
from household.sources.base import SourceError
from household.sources.plaid import Keys, PlaidSource

ITEMS_NAME = "plaid-items"
USER_ID_NAME = "plaid-user-id"
TOKEN_PREFIX = "plaid-access:"  # noqa: S105 - the start of an entry's name, not a secret
# What a login may carry and still be read-only (requirement 1.3).
READ_PRODUCTS = {"transactions", "investments", "liabilities"}
# Plaid's free plan: logins for the life of the account.
LOGIN_LIMIT = 10
SOON_DAYS = 30


class ConnectionProblem(Exception):
    """Something the owner asked for could not be done. `kind` names the reason."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


# -- Credential Manager ---------------------------------------------------------


def token_name(login_id: str) -> str:
    return f"{TOKEN_PREFIX}{login_id}"


def token_for(login_id: str) -> str | None:
    return secrets.get_secret(token_name(login_id))


def held_logins() -> list[str]:
    """Ids of the logins held on this PC, oldest first."""
    try:
        listed = json.loads(secrets.get_secret(ITEMS_NAME) or "[]")
    except ValueError:
        return []
    if not isinstance(listed, list):
        return []
    return [login_id for login_id in listed if isinstance(login_id, str) and login_id]


def remember_login(login_id: str, token: str) -> None:
    """Keep a new login's token on this PC and add the login to the list."""
    secrets.set_secret(token_name(login_id), token)
    listed = held_logins()
    if login_id not in listed:
        secrets.set_secret(ITEMS_NAME, json.dumps([*listed, login_id]))


def user_label() -> str:
    """The random label Plaid requires for the user. It says nothing about the owner."""
    label = secrets.get_secret(USER_ID_NAME)
    if not label:
        label = uuid.uuid4().hex
        secrets.set_secret(USER_ID_NAME, label)
    return label


def keys() -> Keys:
    found = plaid.stored_keys()
    if found is None:
        raise ConnectionProblem(
            "no_keys",
            "Plaid's keys are not in Windows Credential Manager on this PC "
            f"({plaid.CLIENT_ID_NAME} and {plaid.SECRET_NAME}).",
        )
    return found


# -- the read-only check (requirement 1.3) --------------------------------------


def other_products(login: dict) -> list[str]:
    """Products of a login that are outside the three read products."""
    return sorted(set(login["products"]) - READ_PRODUCTS)


def check_read_only(login: dict) -> None:
    """Refuse a login that carries anything beyond transactions, investments, liabilities."""
    extra = other_products(login)
    if extra:
        raise ConnectionProblem(
            "not_read_only",
            f"The login at {login['institution']} was refused: it carries "
            f"{', '.join(extra)}, and only read access is accepted.",
        )


# -- the profile's list ---------------------------------------------------------


def may_connect(profile: OpenProfile) -> None:
    """The demo profile holds invented data only, so it never takes a connection."""
    if profile.name.lower() == DEMO_NAME:
        raise ConnectionProblem(
            "demo", "The demo profile holds invented data only. Open your own profile to connect."
        )


def _attention(row: dict, today: date) -> list[str]:
    """What the owner should know about a connection, in plain words (requirement 10.11)."""
    notes = []
    if not row["connected_here"]:
        notes.append("Not connected on this PC")
    ends = row["permission_ends_on"]
    if ends:
        days = (date.fromisoformat(ends) - today).days
        if days < 0:
            notes.append(f"Permission ended on {ends}. Renew it")
        elif days <= SOON_DAYS:
            unit = "day" if days == 1 else "days"
            notes.append(f"Permission ends in {days} {unit}, on {ends}. Renew it")
    outcome, code = row["outcome"], row["outcome_code"]
    if outcome == "needs_sign_in":
        notes.append("The institution asks for a new sign-in. Renew it")
    elif outcome == "not_read_only":
        notes.append(f"Not read: the login now carries {code}, and only read access is accepted")
    elif outcome == "refused":
        notes.append(f"Refused at the last refresh ({code})")
    elif outcome == "unreachable":
        notes.append("Plaid could not be reached at the last refresh")
    return notes


def listed(profile: OpenProfile, today: date) -> list[dict]:
    """The profile's connections, each with what needs attention."""
    with profile.read() as connection:
        rows = [
            dict(row)
            for row in connection.execute(
                "SELECT id, login_id, institution, permission_ends_on, refreshed_at, tried_at,"
                " outcome, outcome_code FROM connections ORDER BY institution, id"
            )
        ]
    for row in rows:
        row["connected_here"] = token_for(row["login_id"]) is not None
        row["attention"] = _attention(row, today)
    return rows


def has_connections(profile: OpenProfile) -> bool:
    """Whether the profile has a connection to refresh. Asks nothing of Credential Manager."""
    with profile.read() as connection:
        return connection.execute("SELECT 1 FROM connections LIMIT 1").fetchone() is not None


def waiting(profile: OpenProfile) -> list[str]:
    """Logins held on this PC that the open profile does not have yet."""
    if profile.name.lower() == DEMO_NAME:
        return []
    with profile.read() as connection:
        have = {row["login_id"] for row in connection.execute("SELECT login_id FROM connections")}
    return [
        login_id
        for login_id in held_logins()
        if login_id not in have and token_for(login_id) is not None
    ]


def add(connection, login: dict) -> None:
    """Add a row for a login that passed the read-only check. Called inside `change()`."""
    connection.execute(
        "INSERT INTO connections (login_id, institution, permission_ends_on) VALUES (?, ?, ?)",
        (login["login_id"], login["institution"], login["permission_ends_on"]),
    )


def take_over(profile: OpenProfile) -> dict:
    """Attach the logins held on this PC to the open profile (requirement 10.2).

    Each login is read once at Plaid, to learn its institution and to check
    that it is read-only. No login is created: nothing is sent to a linking
    address. Returns the institutions taken over and the logins refused.
    """
    may_connect(profile)
    login_ids = waiting(profile)
    if not login_ids:
        raise ConnectionProblem("nothing", "There is nothing to take over.")
    plaid_keys = keys()
    accepted: list[dict] = []
    refused: list[str] = []
    for login_id in login_ids:
        source = PlaidSource(plaid_keys, token_for(login_id))  # type: ignore[arg-type]
        try:
            login = source.fetch_login()
        except SourceError as error:
            raise ConnectionProblem(
                "plaid", f"Nothing was taken over: {error} Try again later."
            ) from error
        if login["login_id"] != login_id:
            refused.append("A login was refused: Plaid knows it under another id.")
            continue
        try:
            check_read_only(login)
        except ConnectionProblem as problem:
            refused.append(str(problem))
            continue
        accepted.append(login)
    if accepted:
        with profile.change() as connection:
            for login in accepted:
                add(connection, login)
    return {"taken": [login["institution"] for login in accepted], "refused": refused}
