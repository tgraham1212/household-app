"""Plaid as a data source: reads one login's accounts and what is in them.

Every call is an HTTP POST to one of the nine addresses on the written list
(engine/household/allowed_hosts.py), sent through net.post_listed, which
refuses any other address. The records returned are the app's own
(connections/convert.py, Calc 3); nothing above this module knows Plaid's
field names. See docs/connected-accounts.md.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date

from household import net, secrets
from household.connections import convert
from household.connections.convert import ConvertError
from household.sources.base import (
    CouldNotReach,
    DataSource,
    NeedsSignIn,
    NotReady,
    Refused,
)

BASE = "https://production.plaid.com"
CLIENT_ID_NAME = "plaid-client-id"
SECRET_NAME = "plaid-secret"  # noqa: S105 - the name of an entry, not a secret
PAGE = 500

# Plaid's codes that mean: the owner must sign in at the institution again.
SIGN_IN_CODES = {
    "ITEM_LOGIN_REQUIRED",
    "PENDING_DISCONNECT",
    "USER_PERMISSION_REVOKED",
    "ACCESS_NOT_GRANTED",
    "ITEM_LOCKED",
    "INVALID_CREDENTIALS",
    "INVALID_MFA",
    "INSUFFICIENT_CREDENTIALS",
    "USER_SETUP_REQUIRED",
}
NOT_READY_CODES = {"PRODUCT_NOT_READY"}
_CHANGED_WHILE_READING = "TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION"


@dataclass(frozen=True)
class Keys:
    """The app's own keys at Plaid. Held in memory only while a request is made."""

    client_id: str
    secret: str


def stored_keys() -> Keys | None:
    """The keys from Windows Credential Manager, or None when they are not there."""
    client_id = secrets.get_secret(CLIENT_ID_NAME)
    secret = secrets.get_secret(SECRET_NAME)
    if not client_id or not secret:
        return None
    return Keys(client_id, secret)


def _code_of(body: bytes) -> str:
    """Plaid's code for an error. Its free text is never used: it may hold anything."""
    try:
        code = json.loads(body).get("error_code")
    except (ValueError, AttributeError):
        code = None
    return code if isinstance(code, str) and code else "UNKNOWN"


def call(keys: Keys, path: str, body: dict) -> dict:
    """Ask Plaid one thing. `path` must be on the written list or the request is refused."""
    headers = {"PLAID-CLIENT-ID": keys.client_id, "PLAID-SECRET": keys.secret}
    try:
        raw = net.post_listed(BASE + path, body, headers)
    except net.Unreachable as error:
        raise CouldNotReach("Plaid could not be reached.") from error
    except net.HttpError as error:
        code = _code_of(error.body)
        if code in SIGN_IN_CODES:
            raise NeedsSignIn("The institution asks for a new sign-in.", code) from None
        if code in NOT_READY_CODES:
            raise NotReady("Plaid is still collecting this.", code) from None
        raise Refused(f"Plaid refused the request ({code}).", code) from None
    try:
        answer = json.loads(raw)
    except ValueError:
        raise Refused("Plaid's answer could not be read.", "UNREADABLE_ANSWER") from None
    if not isinstance(answer, dict):
        raise Refused("Plaid's answer could not be read.", "UNREADABLE_ANSWER")
    return answer


def _list(answer: dict, key: str) -> list:
    value = answer.get(key)
    return value if isinstance(value, list) else []


class PlaidSource(DataSource):
    """One login at Plaid. It can only fetch."""

    def __init__(self, keys: Keys, access_token: str) -> None:
        self._keys = keys
        self._token = access_token
        self._accounts: list[dict] | None = None
        # Records whose shape could not be read. They are skipped, never guessed at.
        self.skipped = 0

    def _ask(self, path: str, **body: object) -> dict:
        return call(self._keys, path, {"access_token": self._token, **body})

    def _each(self, records: list, make) -> list[dict]:
        made = []
        for record in records:
            try:
                if not isinstance(record, dict):
                    raise ConvertError("not a record")
                made.append(make(record))
            except ConvertError:
                self.skipped += 1
        return made

    # -- the login itself -------------------------------------------------------

    def fetch_login(self) -> dict:
        """The login's id, institution, products, permission date and any standing error."""
        item = self._ask("/item/get").get("item")
        if not isinstance(item, dict) or not isinstance(item.get("item_id"), str):
            raise Refused("Plaid's answer could not be read.", "UNREADABLE_ANSWER")
        products: set[str] = set()
        for key in ("products", "billed_products"):
            products.update(name for name in _list(item, key) if isinstance(name, str))
        error = item.get("error")
        try:
            ends_on = convert.day(item.get("consent_expiration_time"))
        except ConvertError:
            ends_on = None
        name = item.get("institution_name")
        return {
            "login_id": item["item_id"],
            "institution": name if isinstance(name, str) and name else "Unnamed institution",
            "products": sorted(products),
            "permission_ends_on": ends_on,
            "error_code": error.get("error_code") if isinstance(error, dict) else None,
        }

    # -- accounts and balances --------------------------------------------------

    def fetch_accounts(self) -> list[dict]:
        if self._accounts is None:
            answer = self._ask("/accounts/get")
            self._accounts = self._each(_list(answer, "accounts"), convert.account)
        return self._accounts

    def fetch_balances(self) -> list[dict]:
        return [
            {
                "account_source_id": account["source_id"],
                "current_minor": account["current_minor"],
                "available_minor": account["available_minor"],
                "limit_minor": account["limit_minor"],
                "currency": account["currency"],
            }
            for account in self.fetch_accounts()
        ]

    # -- bank and card transactions ---------------------------------------------

    def _changes_from(self, bookmark: str | None) -> dict:
        added: list[dict] = []
        changed: list[dict] = []
        withdrawn: list[str] = []
        status = None
        cursor = bookmark
        while True:
            body: dict = {"count": PAGE}
            if cursor:
                body["cursor"] = cursor
            answer = self._ask("/transactions/sync", **body)
            added += self._each(_list(answer, "added"), convert.transaction)
            changed += self._each(_list(answer, "modified"), convert.transaction)
            withdrawn += self._each(_list(answer, "removed"), convert.withdrawn)
            status = answer.get("transactions_update_status", status)
            next_cursor = answer.get("next_cursor")
            if not isinstance(next_cursor, str):
                raise Refused("Plaid's answer could not be read.", "UNREADABLE_ANSWER")
            if not answer.get("has_more") or next_cursor == cursor:
                break
            cursor = next_cursor
        return {
            "added": added,
            "changed": changed,
            "withdrawn": withdrawn,
            "bookmark": next_cursor,
            # False while Plaid is still fetching older history from the institution.
            "complete": status == "HISTORICAL_UPDATE_COMPLETE",
        }

    def fetch_transaction_changes(self, bookmark: str | None) -> dict:
        skipped = self.skipped
        try:
            return self._changes_from(bookmark)
        except Refused as error:
            if error.code != _CHANGED_WHILE_READING:
                raise
        # The institution's data changed between two pages: read again from the bookmark.
        self.skipped = skipped
        return self._changes_from(bookmark)

    def fetch_transactions(self, start: date, end: date) -> list[dict]:
        changes = self._changes_from(None)
        latest = {record["source_id"]: record for record in changes["added"]}
        latest.update({record["source_id"]: record for record in changes["changed"]})
        for source_id in changes["withdrawn"]:
            latest.pop(source_id, None)
        first, last = start.isoformat(), end.isoformat()
        return sorted(
            (record for record in latest.values() if first <= record["posted_on"] <= last),
            key=lambda record: (record["posted_on"], record["source_id"]),
        )

    # -- investments ------------------------------------------------------------

    def _securities(self, answer: dict) -> dict[str, dict]:
        made = self._each(_list(answer, "securities"), convert.security)
        return {record["source_id"]: record for record in made}

    def fetch_holdings(self) -> list[dict]:
        """Positions, each with its security under "security"."""
        answer = self._ask("/investments/holdings/get")
        securities = self._securities(answer)
        positions = []
        for position in self._each(_list(answer, "holdings"), convert.position):
            security = securities.get(position["security_source_id"])
            if security is None:
                self.skipped += 1
                continue
            positions.append({**position, "security": security})
        return positions

    def fetch_investment_activity(self, start: date, end: date) -> list[dict]:
        """Activity items, each with its security (or None) under "security"."""
        items: list[dict] = []
        offset = 0
        while True:
            answer = self._ask(
                "/investments/transactions/get",
                start_date=start.isoformat(),
                end_date=end.isoformat(),
                options={"count": PAGE, "offset": offset},
            )
            page = _list(answer, "investment_transactions")
            securities = self._securities(answer)
            for item in self._each(page, convert.activity):
                items.append({**item, "security": securities.get(item["security_source_id"])})
            offset += len(page)
            total = answer.get("total_investment_transactions")
            if not page or not isinstance(total, int) or offset >= total:
                break
        return items

    # -- cards and loans --------------------------------------------------------

    def fetch_liabilities(self) -> list[dict]:
        """Card and loan details, each marked "card" or "loan" under "details_of"."""
        answer = self._ask("/liabilities/get")
        currencies = {
            account["source_id"]: account["currency"]
            for account in self._each(_list(answer, "accounts"), convert.account)
        }
        groups = answer.get("liabilities")
        groups = groups if isinstance(groups, dict) else {}

        def details(group: str, make, details_of: str) -> list[dict]:
            def one(record: dict) -> dict:
                currency = currencies.get(record.get("account_id"))
                return {"details_of": details_of, **make(record, currency)}

            return self._each(_list(groups, group), one)

        return (
            details("credit", convert.card_details, "card")
            + details("mortgage", convert.loan_details, "loan")
            + details("student", convert.loan_details, "loan")
        )
