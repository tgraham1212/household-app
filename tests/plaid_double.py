"""A stand-in for Plaid. No test reaches the real service.

It answers the nine addresses the app may use, with invented data in the shapes
Plaid's documents give, and can be told to play the awkward cases: a pending
payment that posts, a withdrawn transaction, a missing balance, a missing cost
basis, a security without a ticker, a login that needs renewal, an error from
one institution, history that is "not ready", a login carrying a forbidden
product, and no internet at all.

    double = PlaidDouble()
    monkeypatch.setattr(net, "send", double.send)
    login = double.add(bank("First Example Bank"))

Every request is recorded in `double.requests` as (path, body).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from household import net

CLIENT_ID = "test-client-id"
SECRET = "test-secret-not-a-real-one"  # noqa: S105 - invented
HOST = "production.plaid.com"
LINKING_PATHS = {"/link/token/create", "/link/token/get", "/item/public_token/exchange"}


class PlaidRefusal(Exception):
    def __init__(self, code: str, kind: str = "ITEM_ERROR") -> None:
        super().__init__(code)
        self.code, self.kind = code, kind


@dataclass
class Login:
    """One login at the stand-in: an institution and what it would answer."""

    institution: str
    accounts: list[dict] = field(default_factory=list)
    # Each batch is one page of /transactions/sync: {"added": [], "modified": [], "removed": []}
    batches: list[dict] = field(default_factory=list)
    holdings: list[dict] = field(default_factory=list)
    securities: list[dict] = field(default_factory=list)
    activity: list[dict] = field(default_factory=list)
    liabilities: dict = field(default_factory=dict)
    products: list[str] = field(default_factory=lambda: ["transactions"])
    permission_ends: str | None = "2027-12-08T00:00:00Z"
    history_complete: bool = True
    # Switches for the awkward cases.
    error: str | None = None  # every read of data is refused with this code
    item_error: str | None = None  # /item/get shows this standing error
    activity_not_ready: bool = False
    refuse: dict = field(default_factory=dict)  # path -> code, for one part only
    change_once_while_reading: bool = False
    item_id: str = ""
    token: str = ""

    def batch(self, added=(), modified=(), removed=()) -> None:
        self.batches.append(
            {
                "added": list(added),
                "modified": list(modified),
                "removed": [{"transaction_id": one, "account_id": None} for one in removed],
            }
        )


class PlaidDouble:
    def __init__(self) -> None:
        self.logins: dict[str, Login] = {}  # by access token
        self.requests: list[tuple[str, dict]] = []
        self.offline = False
        self.links: dict[str, dict] = {}  # by link token
        self._public: dict[str, Login] = {}
        self._count = 0

    # -- setting the scene ------------------------------------------------------

    def add(self, login: Login) -> Login:
        self._count += 1
        login.item_id = login.item_id or f"item-{self._count}"
        login.token = login.token or f"access-test-{self._count}-token"
        self.logins[login.token] = login
        return login

    def paths(self) -> list[str]:
        return [path for path, _ in self.requests]

    def linking_requests(self) -> list[str]:
        return [path for path in self.paths() if path in LINKING_PATHS]

    def finish_link(self, login: Login | None = None) -> None:
        """The owner completes the newest linking page. `login` is the new institution."""
        link_token, link = list(self.links.items())[-1]
        if link["renews"] is not None:
            target = link["renews"]
            target.error = target.item_error = None
        else:
            target = self.add(login)
        self._count += 1
        public = f"public-test-{self._count}"
        self._public[public] = target
        link["sessions"].append(
            {
                "link_session_id": f"session-{self._count}",
                "finished_at": "2027-01-10T12:00:00Z",
                "results": {
                    "item_add_results": [
                        {
                            "public_token": public,
                            "institution": {"name": target.institution, "institution_id": "ins_x"},
                            "accounts": [],
                        }
                    ]
                },
            }
        )

    def abandon_link(self) -> None:
        """The owner closes the newest linking page without finishing."""
        link = list(self.links.values())[-1]
        link["sessions"].append(
            {
                "link_session_id": "session-left",
                "finished_at": "2027-01-10T12:00:00Z",
                "exit": {"error": None, "metadata": {"status": "institution_not_found"}},
                "results": {"item_add_results": []},
            }
        )

    # -- answering --------------------------------------------------------------

    def send(self, request, timeout: float) -> bytes:
        """Takes the place of household.net.send."""
        parts = urlsplit(request.full_url)
        assert parts.scheme == "https" and parts.hostname == HOST, request.full_url
        assert request.get_method() == "POST"
        body = json.loads(request.data)
        self.requests.append((parts.path, body))
        if self.offline:
            raise net.Unreachable("no connection to the internet")
        headers = {name.lower(): value for name, value in request.header_items()}
        try:
            if headers.get("plaid-client-id") != CLIENT_ID or headers.get("plaid-secret") != SECRET:
                raise PlaidRefusal("INVALID_API_KEYS", "INVALID_INPUT")
            answer = self._answer(parts.path, body)
        except PlaidRefusal as refusal:
            problem = {
                "error_type": refusal.kind,
                "error_code": refusal.code,
                "error_message": "free text that the app must never show or store",
                "request_id": "req-test",
            }
            raise net.HttpError(400, json.dumps(problem).encode()) from None
        return json.dumps({**answer, "request_id": "req-test"}).encode()

    def _login(self, body: dict) -> Login:
        login = self.logins.get(body.get("access_token"))
        if login is None:
            raise PlaidRefusal("INVALID_ACCESS_TOKEN", "INVALID_INPUT")
        return login

    def _item(self, login: Login) -> dict:
        return {
            "item_id": login.item_id,
            "institution_id": "ins_x",
            "institution_name": login.institution,
            "products": list(login.products),
            "billed_products": [],
            "available_products": ["balance", "identity"],
            "consented_products": ["transactions", "investments", "liabilities"],
            "consent_expiration_time": login.permission_ends,
            "error": (
                {"error_code": login.item_error, "error_message": "free text"}
                if login.item_error
                else None
            ),
        }

    def _answer(self, path: str, body: dict) -> dict:
        if path == "/link/token/create":
            return self._link_create(body)
        if path == "/link/token/get":
            link = self.links.get(body.get("link_token"))
            if link is None:
                raise PlaidRefusal("INVALID_LINK_TOKEN", "INVALID_INPUT")
            return {"link_token": body["link_token"], "link_sessions": list(link["sessions"])}
        if path == "/item/public_token/exchange":
            login = self._public.get(body.get("public_token"))
            if login is None:
                raise PlaidRefusal("INVALID_PUBLIC_TOKEN", "INVALID_INPUT")
            return {"access_token": login.token, "item_id": login.item_id}

        login = self._login(body)
        if path == "/item/get":
            return {"item": self._item(login), "status": {}}
        if login.error:
            raise PlaidRefusal(login.error)
        if path in login.refuse:
            raise PlaidRefusal(login.refuse[path])
        if path == "/accounts/get":
            return {"accounts": login.accounts, "item": self._item(login)}
        if path == "/transactions/sync":
            return self._sync(login, body)
        if path == "/investments/holdings/get":
            return {
                "accounts": login.accounts,
                "holdings": login.holdings,
                "securities": login.securities,
            }
        if path == "/investments/transactions/get":
            if login.activity_not_ready:
                raise PlaidRefusal("PRODUCT_NOT_READY")
            within = [
                item
                for item in login.activity
                if not isinstance(item, dict)
                or body["start_date"] <= item.get("date", "") <= body["end_date"]
            ]
            offset = body["options"]["offset"]
            page = within[offset : offset + min(body["options"]["count"], self.page_size)]
            return {
                "investment_transactions": page,
                "securities": login.securities,
                "total_investment_transactions": len(within),
            }
        if path == "/liabilities/get":
            return {"accounts": login.accounts, "liabilities": login.liabilities}
        raise AssertionError(f"The app asked for {path}, which is not one of the nine addresses.")

    page_size = 500

    def _sync(self, login: Login, body: dict) -> dict:
        cursor = body.get("cursor") or "cursor-0"
        at = int(cursor.rsplit("-", 1)[1])
        if login.change_once_while_reading and at > 0:
            login.change_once_while_reading = False
            raise PlaidRefusal("TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION", "TRANSACTIONS_ERROR")
        if at >= len(login.batches):
            page = {"added": [], "modified": [], "removed": []}
            following = at
        else:
            page = login.batches[at]
            following = at + 1
        return {
            **page,
            "next_cursor": f"cursor-{following}",
            "has_more": following < len(login.batches),
            "transactions_update_status": (
                "HISTORICAL_UPDATE_COMPLETE"
                if login.history_complete
                else "INITIAL_UPDATE_COMPLETE"
            ),
        }

    def _link_create(self, body: dict) -> dict:
        assert body.get("hosted_link") == {}, "linking runs on Plaid's hosted page"
        assert "redirect_uri" not in body and "webhook" not in body
        renews = None
        if "access_token" in body:
            renews = self._login(body)
        else:
            assert body["products"] == ["transactions"]
            assert body["additional_consented_products"] == ["investments", "liabilities"]
            assert body["transactions"] == {"days_requested": 730}
        self._count += 1
        token = f"link-test-{self._count}"
        self.links[token] = {"renews": renews, "sessions": [], "request": body}
        return {
            "link_token": token,
            "hosted_link_url": f"https://secure.plaid.com/hl/test-{self._count}",
            "expiration": "2027-01-10T16:00:00Z",
        }


# -- invented institutions -------------------------------------------------------


def account(account_id, name, kind, subtype, current=None, available=None, limit=None, **more):
    return {
        "account_id": account_id,
        "name": name,
        "official_name": f"Example {name}",
        "mask": account_id[-4:].rjust(4, "0"),
        "type": kind,
        "subtype": subtype,
        "balances": {
            "current": current,
            "available": available,
            "limit": limit,
            "iso_currency_code": "USD",
            "unofficial_currency_code": None,
        },
        **more,
    }


def spend(transaction_id, account_id, amount, on, name, pending=False, replaces=None, **more):
    """A bank or card transaction. `amount` is as Plaid writes it: positive is money out."""
    return {
        "transaction_id": transaction_id,
        "account_id": account_id,
        "amount": amount,
        "iso_currency_code": "USD",
        "date": on,
        "authorized_date": on,
        "name": name,
        "merchant_name": None,
        "pending": pending,
        "pending_transaction_id": replaces,
        "personal_finance_category": {"primary": "GENERAL_MERCHANDISE", "detailed": "OTHER"},
        "payment_channel": "in store",
        **more,
    }


def bank(institution="First Example Bank", prefix="b1") -> Login:
    """A checking and a savings account with a few transactions."""
    checking, savings = f"{prefix}-chk-0001", f"{prefix}-sav-0002"
    login = Login(
        institution,
        accounts=[
            account(checking, "Everyday Checking", "depository", "checking", 1520.33, 1490.33),
            account(savings, "Rainy Day Savings", "depository", "savings", 8200.0, 8200.0),
        ],
    )
    login.batch(
        added=[
            spend(f"{prefix}-t1", checking, 19.99, "2027-01-04", "MAPLE ST MARKET #12",
                  merchant_name="Maple Street Market"),
            spend(f"{prefix}-t2", checking, -2850, "2027-01-05", "Paycheck - Brightwater Design"),
            spend(f"{prefix}-t3", savings, -400, "2027-01-06", "Transfer from checking"),
        ]
    )
    return login


def broker(institution="Example Brokerage", prefix="k1") -> Login:
    """An IRA and a brokerage account with positions and activity."""
    ira, taxable = f"{prefix}-ira-0003", f"{prefix}-brk-0004"
    index, bond, cash = f"{prefix}-sec-index", f"{prefix}-sec-bond", f"{prefix}-sec-cash"

    def security(security_id, ticker, name, kind, cash_like=False):
        return {"security_id": security_id, "ticker_symbol": ticker, "name": name, "type": kind,
                "is_cash_equivalent": cash_like, "iso_currency_code": "USD"}

    def holding(account_id, security_id, quantity, price, value, cost):
        return {"account_id": account_id, "security_id": security_id, "quantity": quantity,
                "institution_price": price, "institution_price_as_of": "2027-01-08",
                "institution_value": value, "cost_basis": cost, "iso_currency_code": "USD"}

    def item(item_id, account_id, security_id, on, name, kind, subtype, quantity, price, amount):
        return {"investment_transaction_id": item_id, "account_id": account_id,
                "security_id": security_id, "date": on, "name": name, "type": kind,
                "subtype": subtype, "quantity": quantity, "price": price, "amount": amount,
                "fees": 0, "iso_currency_code": "USD"}

    return Login(
        institution,
        accounts=[
            account(ira, "Retirement", "investment", "ira", 30370.37),
            account(taxable, "Brokerage", "investment", "brokerage", 5250.0),
        ],
        securities=[
            security(index, "EXIDX", "Example Index Fund", "mutual fund"),
            security(bond, "EXBND", "Example Bond Fund", "etf"),
            security(cash, "EXCSH", "Example Cash Sweep", "cash", cash_like=True),
        ],
        holdings=[
            holding(ira, index, 123.4567, 200.01, 24692.57, 18000.0),
            holding(ira, bond, 50, 101.5, 5075.0, 5100.25),
            holding(ira, cash, 602.8, 1, 602.8, 602.8),
            holding(taxable, index, 25, 200.01, 5000.25, 4100.0),
            holding(taxable, cash, 249.75, 1, 249.75, 249.75),
        ],
        activity=[
            item(f"{prefix}-i1", ira, index, "2027-01-04", "BUY EXAMPLE INDEX FUND", "buy", "buy",
                 2.5, 200.0, 500.0),
            item(f"{prefix}-i2", ira, None, "2027-01-05", "DIVIDEND", "cash", "dividend",
                 0, 0, -12.34),
            item(f"{prefix}-i3", taxable, bond, "2026-12-20", "SELL EXAMPLE BOND FUND", "sell",
                 "sell", -3, 101.0, -303.0),
        ],
    )


def card_and_mortgage(institution="Example Credit Union", prefix="c1") -> Login:
    """A credit card and a mortgage, with their details."""
    card, mortgage = f"{prefix}-crd-0005", f"{prefix}-mtg-0006"
    login = Login(
        institution,
        accounts=[
            account(card, "Rewards Card", "credit", "credit card", 412.5, 4587.5, 5000),
            account(mortgage, "Home Loan", "loan", "mortgage", 251300.12),
        ],
        liabilities={
            "credit": [
                {"account_id": card, "last_statement_balance": 388.1,
                 "last_statement_issue_date": "2027-01-02", "minimum_payment_amount": 35,
                 "next_payment_due_date": "2027-01-28", "last_payment_amount": 402.77,
                 "last_payment_date": "2026-12-27", "is_overdue": False,
                 "aprs": [{"apr_type": "purchase_apr", "apr_percentage": 21.24}]}
            ],
            "mortgage": [
                {"account_id": mortgage, "interest_rate": {"percentage": 3.375, "type": "fixed"},
                 "next_monthly_payment": 1830.55, "next_payment_due_date": "2027-02-01",
                 "maturity_date": "2051-06-01", "last_payment_amount": 1830.55,
                 "last_payment_date": "2027-01-01", "origination_principal_amount": 330000,
                 "loan_term": "30 year"}
            ],
            "student": [],
        },
    )
    login.batch(added=[spend(f"{prefix}-t1", card, 64.2, "2027-01-07", "PINE & OAK HARDWARE")])
    return login


# -- helpers for tests of connections --------------------------------------------


def hold(double: PlaidDouble, *logins: Login) -> list[Login]:
    """Put logins at the stand-in and their tokens on "this PC", as the trial left them."""
    from household.connections import store

    for login in logins:
        double.add(login)
        store.remember_login(login.item_id, login.token)
    return list(logins)


def connected(profile, double: PlaidDouble, *logins: Login) -> list[Login]:
    """Hold the logins on this PC and take them over into the open profile."""
    from household.connections import store

    hold(double, *logins)
    store.take_over(profile)
    return list(logins)


def count(profile, table: str, where: str = "1") -> int:
    with profile.read() as connection:
        return connection.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]  # noqa: S608
