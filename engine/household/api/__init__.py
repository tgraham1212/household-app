"""The local API: the requests the screen can make of the engine.

Every request is listed in docs/local-api.md. Requests that change something
change only the owner's local records, never a financial account
(requirement 5.3). Only the window or browser tab this engine was started for
gets an answer (requirements 5.8 and 5.9; see session.py), and a profile's
data is served only after that profile has been opened with its password
(requirement 8.3; see household/protection/signin.py).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictBool, StrictFloat, StrictInt, StrictStr
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, RedirectResponse, Response

from household import APP_NAME, __version__, config, demo
from household.api import session as session_key
from household.cashflow import records
from household.cashflow import views as cash_views
from household.cashflow.records import CashFlowProblem
from household.connections import store as connection_store
from household.connections import views
from household.connections.linking import Linking
from household.connections.refresh import Refresher, kept_result
from household.connections.store import ConnectionProblem
from household.imports import ImportProblem, file_bytes
from household.imports import history as import_history
from household.investments import accounts as investment_accounts
from household.investments import fund_kinds
from household.investments import views as investment_views
from household.investments.views import InvestmentProblem
from household.profiles import ProfileError, ProfileStore
from household.projections import ProjectionProblem
from household.projections import settings as projection_settings
from household.projections import views as projection_views
from household.protection import ProtectionError, clipboard
from household.protection.signin import SignIn
from household.real_estate import reading as home_reading
from household.real_estate import records as real_estate
from household.real_estate import views as asset_views
from household.real_estate.records import RealEstateProblem

_PROFILE_REFUSALS = {"invalid": 400, "exists": 409, "missing": 404}
_PROTECTION_REFUSALS = {
    "invalid": 400,  # a new password shorter than 12 characters
    "invalid_key": 400,  # not 8 groups of 4
    "wrong": 403,  # a wrong password or recovery key
    "declined": 403,  # Windows did not confirm the person
    "unavailable": 403,  # this PC's Windows account cannot open the profile
    "in_use": 409,  # open in another copy of the app
    "damaged": 422,
    "unknown_format": 422,
    "not_open": 423,
    "wait": 429,
    "save_failed": 503,
}
_CONNECTION_REFUSALS = {
    "invalid": 400,  # not a kind of account
    "demo": 403,  # the demo profile takes no connection
    "not_read_only": 403,
    "missing": 404,
    "nothing": 409,  # nothing to take over
    "busy": 409,  # a refresh, or Plaid's page, is already under way
    "no_keys": 409,  # Plaid's keys are not in Credential Manager
    "not_here": 409,  # the connection's token is not on this PC
    "no_browser": 409,
    "plaid": 502,  # Plaid refused, or could not be reached
}
_CASH_FLOW_REFUSALS = {"invalid": 400, "missing": 404, "exists": 409}
_INVESTMENT_REFUSALS = {"invalid": 400, "missing": 404}
_REAL_ESTATE_REFUSALS = {"invalid": 400, "missing": 404}
_PROJECTION_REFUSALS = {"invalid": 400, "missing": 404, "not_built": 501}
_IMPORT_REFUSALS = {"invalid": 422, "too_large": 413, "missing": 404, "not_built": 501}
# The standard answer to a badly formed request repeats what was sent, which for
# these requests could be a password. This sentence is sent instead.
NOT_UNDERSTOOD = "The request was not understood."


class SignInRequest(BaseModel):
    name: StrictStr
    password: StrictStr


class NewProfile(BaseModel):
    name: StrictStr
    password: StrictStr


class NewPassword(BaseModel):
    new_password: StrictStr
    recovery_key: StrictStr | None = None
    windows_account: StrictBool = False


class BackupStatus(BaseModel):
    """One or the other: when the newest backup copy was made (UTC), or why this
    sign-in made none."""

    newest: str | None
    missed: str | None


class RentCastCount(BaseModel):
    # Requests sent to RentCast from this PC this month (requirement 13.7).
    this_month: int
    free: int
    stop_at: int


class Status(BaseModel):
    app: str
    version: str
    profile: str | None
    locked: str | None
    recovery_key_waiting: bool
    backup: BackupStatus | None
    rentcast: RentCastCount


class DemoHint(BaseModel):
    name: str
    password: str


class ProfileList(BaseModel):
    profiles: list[str]
    last_used: str | None
    demo: DemoHint


class NewKind(BaseModel):
    # One of the app's kinds of account, or nothing: follow what the institution reports.
    kind: StrictStr | None


class NewInvestmentType(BaseModel):
    # retirement, brokerage, or nothing: follow the account's reported subtype.
    type: StrictStr | None


class NewFundKind(BaseModel):
    # One kind, or nothing: follow the bank's kind. Or a split: whole-number shares of US
    # stocks, International stocks, Bonds and Cash adding up to 100 (requirements 12.60-12.62).
    kind: StrictStr | None = None
    split: dict[StrictStr, StrictInt | StrictFloat] | None = None


class NewTaxRates(BaseModel):
    # Percentages from 0 to 60 with at most 2 decimals, or defaults: true to put them back.
    income: StrictInt | StrictFloat | StrictStr | None = None
    long_term: StrictInt | StrictFloat | StrictStr | None = None
    state: StrictInt | StrictFloat | StrictStr | None = None
    defaults: StrictBool | None = None


class Created(BaseModel):
    name: str
    recovery_key: str


class NewGroup(BaseModel):
    name: StrictStr
    counts_as: StrictStr


class GroupChange(BaseModel):
    name: StrictStr | None = None
    counts_as: StrictStr | None = None
    position: StrictInt | None = None


class PropertyRecord(BaseModel):
    # Requirement 13.1; the engine checks each field (design Decision 8).
    name: StrictStr
    use: StrictStr  # primary or second
    street: StrictStr
    city: StrictStr
    state: StrictStr
    zip: StrictStr
    value_source: StrictStr  # rentcast or own
    beds: StrictInt | None = None
    baths: StrictStr | None = None
    square_feet: StrictInt | None = None
    bought_in: StrictStr | None = None  # YYYY-MM
    own_value_minor: StrictInt | None = None
    loan_account_id: StrictInt | None = None


class NewCategory(BaseModel):
    group_id: StrictInt
    name: StrictStr


class CategoryChange(BaseModel):
    # Any of: a new name, Essential (true) or Discretionary (false), Everyday or not.
    name: StrictStr | None = None
    essential: StrictBool | None = None
    everyday: StrictBool | None = None


class NewAssumptions(BaseModel):
    # Percentages a year with at most 2 decimals, where money left over goes, or
    # defaults: true to put them back (requirement 14.19).
    return_low: StrictInt | StrictFloat | StrictStr | None = None
    return_expected: StrictInt | StrictFloat | StrictStr | None = None
    return_high: StrictInt | StrictFloat | StrictStr | None = None
    raise_: StrictInt | StrictFloat | StrictStr | None = Field(default=None, alias="raise")
    inflation: StrictInt | StrictFloat | StrictStr | None = None
    left_over: StrictStr | None = None
    defaults: StrictBool | None = None


class TransactionCategory(BaseModel):
    # A category, or nothing: clear the owner's change to this one transaction.
    category_id: StrictInt | None
    every_time: StrictBool = False


class LabelMatch(BaseModel):
    # A category, or nothing: the label waits in "To sort".
    category_id: StrictInt | None


class StatementFile(BaseModel):
    # The bytes of a bank's OFX file, in base64. Its size is checked by file_bytes, so that
    # a file too large is refused with its own message (413).
    file: StrictStr


class VendorMark(BaseModel):
    vendor: StrictStr
    # recurring, one_time (or one-time), or nothing: forget the owner's mark.
    decision: StrictStr | None


def _built_screen() -> Path | None:
    root = config.project_root()
    if root is None:
        return None
    built = root / "ui" / "dist"
    return built if (built / "index.html").is_file() else None


def refusal(code: int, message: str, wait_seconds: int | None = None) -> JSONResponse:
    content: dict = {"detail": message}
    if wait_seconds is not None:
        content["wait_seconds"] = wait_seconds
    return JSONResponse(content, status_code=code)


def create_app(
    data_dir: Path | None = None,
    start_key: str | None = None,
    store: ProfileStore | None = None,
    copy_to_clipboard: Callable[[str], None] = clipboard.copy_secret,
    confirm_windows: Callable[[str], bool] | None = None,
    open_browser: Callable[[str], object] | None = None,
    refresher: Refresher | None = None,
    linking: Linking | None = None,
    today: Callable[[], date] = date.today,
) -> FastAPI:
    """The engine's app. With no start-up key given, it makes its own.

    `store` is for tests, which hand in one with a lighter password setting.
    `confirm_windows` asks Windows to confirm the person before a reset through the
    Windows account (requirement 8.11). The launcher hands in the real prompt; with
    none given every such reset is declined, so no test can put a prompt on the screen.
    `open_browser` opens Plaid's linking page in the owner's browser. The launcher hands
    in the real one; with none given, connecting and renewing are refused, so no test
    can open a browser. `refresher`, `linking` and `today` are for tests as well.
    """
    app = FastAPI(title=APP_NAME, version=__version__, docs_url=None, redoc_url=None)
    session = session_key.Session(start_key)
    app.state.session = session
    profiles = store if store is not None else ProfileStore(data_dir)
    refresher = refresher if refresher is not None else Refresher(profiles, today=today)

    def refresh_on_open(profile) -> None:
        """A refresh of each profile opened, if it has a connection (requirement 10.30)."""
        if not connection_store.has_connections(profile):
            return
        working_for["refresh"] = profile
        refresher.start_after(profile)

    sign_in = SignIn(profiles, copy_to_clipboard, confirm_windows, on_open=refresh_on_open)
    app.state.sign_in = sign_in
    if linking is None and open_browser is not None:
        linking = Linking(open_browser=open_browser)
    # A refresh or a linking page belongs to the profile it was started for. This is that
    # profile; another profile is told nothing of it.
    working_for: dict[str, object] = {"refresh": None, "linking": None}

    # Answer only requests that carry this start's session key. The one way in
    # without it is /enter, which exchanges the start-up key for it, once.
    @app.middleware("http")
    async def session_only(request: Request, call_next) -> Response:
        path = request.url.path
        if path == session_key.ENTER_PATH or session.allows(
            request.cookies.get(session_key.COOKIE)
        ):
            response = await call_next(request)
        else:
            response = session_key.refusal()
        return session_key.protect(response, path)

    # Answer only requests addressed to this PC, whatever name a web page used.
    # Added last, so it is checked first.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.exception_handler(RequestValidationError)
    async def badly_formed(request: Request, error: RequestValidationError) -> JSONResponse:
        return refusal(400, NOT_UNDERSTOOD)

    @app.exception_handler(ProfileError)
    async def profile_refused(request: Request, error: ProfileError) -> JSONResponse:
        return refusal(_PROFILE_REFUSALS[error.kind], str(error))

    @app.exception_handler(ProtectionError)
    async def protection_refused(request: Request, error: ProtectionError) -> JSONResponse:
        return refusal(_PROTECTION_REFUSALS.get(error.kind, 500), str(error), error.wait_seconds)

    @app.exception_handler(ConnectionProblem)
    async def connection_refused(request: Request, error: ConnectionProblem) -> JSONResponse:
        return refusal(_CONNECTION_REFUSALS.get(error.kind, 500), str(error))

    @app.exception_handler(CashFlowProblem)
    async def cash_flow_refused(request: Request, error: CashFlowProblem) -> JSONResponse:
        return refusal(_CASH_FLOW_REFUSALS.get(error.kind, 500), str(error))

    @app.exception_handler(InvestmentProblem)
    async def investment_refused(request: Request, error: InvestmentProblem) -> JSONResponse:
        return refusal(_INVESTMENT_REFUSALS.get(error.kind, 500), str(error))

    @app.exception_handler(RealEstateProblem)
    async def real_estate_refused(request: Request, error: RealEstateProblem) -> JSONResponse:
        return refusal(_REAL_ESTATE_REFUSALS.get(error.kind, 500), str(error))

    @app.exception_handler(ImportProblem)
    async def import_refused(request: Request, error: ImportProblem) -> JSONResponse:
        return refusal(_IMPORT_REFUSALS.get(error.kind, 500), str(error))

    @app.exception_handler(ProjectionProblem)
    async def projection_refused(request: Request, error: ProjectionProblem) -> JSONResponse:
        return refusal(_PROJECTION_REFUSALS.get(error.kind, 500), str(error))

    @app.exception_handler(clipboard.ClipboardError)
    async def clipboard_refused(request: Request, error: clipboard.ClipboardError) -> JSONResponse:
        return refusal(503, str(error))

    def backup_now() -> BackupStatus | None:
        outcome = sign_in.backup_outcome
        if outcome is None:
            return None
        newest = outcome.newest.strftime("%Y-%m-%dT%H:%M:%SZ") if outcome.newest else None
        return BackupStatus(newest=newest, missed=outcome.missed)

    def status_now() -> Status:
        return Status(
            app=APP_NAME,
            version=__version__,
            profile=sign_in.open_name,
            locked=sign_in.locked_name,
            recovery_key_waiting=sign_in.recovery_key_waiting,
            backup=backup_now(),
            # From this PC's settings, so it shows signed out too, whatever the profile.
            rentcast=RentCastCount(
                this_month=home_reading.month_count(profiles, today()),
                free=home_reading.FREE,
                stop_at=home_reading.LIMIT,
            ),
        )

    @app.get(session_key.ENTER_PATH, response_model=None)
    def enter(key: str = "") -> Response:
        issued = session.enter(key)
        if issued is None:
            return session_key.refusal()
        response = RedirectResponse("/", status_code=303)
        # No expiry date: the cookie lasts as long as the window. HttpOnly keeps
        # it from page scripts; SameSite=Strict keeps it from other sites' requests.
        response.set_cookie(session_key.COOKIE, issued, httponly=True, samesite="strict", path="/")
        return response

    @app.get("/api/status")
    def status() -> Status:
        return status_now()

    @app.get("/api/profiles")
    def list_profiles() -> ProfileList:
        return ProfileList(
            profiles=profiles.list(),
            last_used=profiles.last_used(),
            demo=DemoHint(name=demo.DEMO_NAME, password=demo.DEMO_PASSWORD),
        )

    @app.post("/api/profiles", status_code=201)
    def create_profile(body: NewProfile) -> Created:
        recovery_key = sign_in.create(body.name, body.password)
        return Created(name=sign_in.opened().name, recovery_key=recovery_key)

    @app.put("/api/profiles/open")
    def open_profile(body: SignInRequest) -> Status:
        sign_in.open(body.name, body.password)
        return status_now()

    @app.delete("/api/profiles/open")
    def lock_profile() -> Status:
        sign_in.lock()
        return status_now()

    @app.post("/api/profiles/open/recovery-key/copy", status_code=204)
    def copy_recovery_key() -> None:
        sign_in.copy_recovery_key()

    @app.delete("/api/profiles/open/recovery-key", status_code=204)
    def forget_recovery_key() -> None:
        sign_in.forget_recovery_key()

    @app.post("/api/profiles/{name}/password")
    def set_new_password(name: str, body: NewPassword) -> Status:
        sign_in.reset(
            name,
            body.new_password,
            recovery_key=body.recovery_key,
            windows_account=body.windows_account,
        )
        return status_now()

    # -- accounts and what is in them (docs/connected-accounts.md) ----------------

    @app.get("/api/accounts")
    def list_accounts() -> dict:
        profile = sign_in.opened()
        return {"accounts": views.accounts(profile, day_for(profile))}

    @app.put("/api/accounts/{account_id}/kind", status_code=204)
    def set_account_kind(account_id: int, body: NewKind) -> None:
        views.set_kind(sign_in.opened(), account_id, body.kind)

    @app.put("/api/accounts/{account_id}/investment-type", status_code=204)
    def set_investment_type(account_id: int, body: NewInvestmentType) -> None:
        investment_accounts.set_type(sign_in.opened(), account_id, body.type)

    # -- each fund's kind, set by the owner (docs/investments.md) --------------------

    @app.get("/api/funds")
    def list_funds() -> dict:
        profile = sign_in.opened()
        return {"funds": fund_kinds.funds(profile, day_for(profile))}

    @app.put("/api/funds/{security_id}/kind", status_code=204)
    def set_fund_kind(security_id: int, body: NewFundKind) -> None:
        profile = sign_in.opened()
        given = body.model_fields_set
        if given == {"kind"}:
            fund_kinds.set_kind(profile, security_id, body.kind)
        elif given == {"split"} and body.split is not None:
            fund_kinds.set_split(profile, security_id, body.split)
        else:
            raise InvestmentProblem("invalid", "Send a kind or a split, not both.")

    def day_for(profile) -> date:
        """Today, or for the demo profile its own last day (design Decision 6)."""
        return demo.today_for(profile.name.lower(), today())

    # -- older history from a bank's file (docs/statement-import.md) -----------------

    @app.get("/api/accounts/history")
    def account_history() -> dict:
        profile = sign_in.opened()
        return import_history.history(profile, day_for(profile))

    @app.post("/api/accounts/history/imports")
    def import_statement(body: StatementFile) -> dict:
        profile = sign_in.opened()
        return import_history.import_file(
            profile, file_bytes(body.file), day_for(profile), profiles
        )

    @app.delete("/api/accounts/history/imports/{import_id}", status_code=204)
    def remove_import(import_id: int) -> None:
        import_history.remove(sign_in.opened(), import_id, profiles)

    @app.get("/api/accounts/{account_id}/months")
    def account_months(account_id: int) -> dict:
        profile = sign_in.opened()
        return views.account_months(profile, account_id, day_for(profile))

    @app.get("/api/accounts/{account_id}/transactions")
    def list_transactions(
        account_id: int,
        page: int = 1,
        show: str = "all",
        vendor: str | None = None,
        direction: str | None = None,
        q: str | None = None,
        categories: str | None = None,
        sort: str = "date",
        order: str | None = None,
    ) -> dict:
        profile = sign_in.opened()
        return cash_views.transactions(
            profile,
            account_id,
            page,
            show,
            day_for(profile),
            vendor,
            direction,
            q,
            categories,
            sort,
            order,
        )

    @app.get("/api/transactions")
    def list_all_transactions(
        page: int = 1,
        show: str = "all",
        vendor: str | None = None,
        direction: str | None = None,
        q: str | None = None,
        categories: str | None = None,
        sort: str = "date",
        order: str | None = None,
    ) -> dict:
        profile = sign_in.opened()
        return cash_views.transactions(
            profile,
            None,
            page,
            show,
            day_for(profile),
            vendor,
            direction,
            q,
            categories,
            sort,
            order,
        )

    @app.get("/api/transactions/{transaction_id}/vendor")
    def show_vendor(transaction_id: int) -> dict:
        profile = sign_in.opened()
        return cash_views.vendor_history(profile, transaction_id, day_for(profile))

    @app.get("/api/holdings")
    def list_holdings() -> dict:
        return {"accounts": views.holdings(sign_in.opened())}

    # -- investments (docs/investments.md) ------------------------------------------

    @app.get("/api/investments/holdings")
    def show_holdings(accounts: str = "all", by: str = "holding") -> dict:
        profile = sign_in.opened()
        return investment_views.holdings(profile, day_for(profile), accounts, by)

    @app.get("/api/investments/holdings/{security_id}")
    def show_holding(security_id: int, accounts: str = "all") -> dict:
        profile = sign_in.opened()
        return investment_views.holding(profile, day_for(profile), security_id, accounts)

    @app.get("/api/investments/performance")
    def show_performance(period: str = "2Y", accounts: str = "all") -> dict:
        profile = sign_in.opened()
        return investment_views.performance(profile, day_for(profile), period, accounts)

    @app.get("/api/investments/trades")
    def show_trades(
        accounts: str = "all",
        term: str = "any",
        sold: str = "last-2-years",
        q: str = "",
        gain: str = "any",
    ) -> dict:
        profile = sign_in.opened()
        return investment_views.trades(profile, day_for(profile), accounts, term, sold, q, gain)

    @app.get("/api/settings/tax-rates")
    def show_tax_rates() -> dict:
        return investment_views.tax_rates(sign_in.opened())

    @app.put("/api/settings/tax-rates")
    def set_tax_rates(body: NewTaxRates) -> dict:
        given = body.model_dump(exclude_none=True)
        return investment_views.set_tax_rates(sign_in.opened(), given)

    # -- overview and cash flow (docs/cash-flow.md) --------------------------------

    @app.get("/api/overview")
    def show_overview(period: str = "mtd") -> dict:
        profile = sign_in.opened()
        return cash_views.overview(profile, period, day_for(profile))

    @app.get("/api/cash-flow/year-grid")
    def show_year_grid() -> dict:
        profile = sign_in.opened()
        return cash_views.year_grid(profile, day_for(profile))

    @app.get("/api/cash-flow/calendar")
    def show_calendar(month: str | None = None) -> dict:
        profile = sign_in.opened()
        return cash_views.calendar(profile, month, day_for(profile))

    @app.get("/api/cash-flow/by-category")
    def show_by_category(group: int | None = None, category: int | None = None) -> dict:
        profile = sign_in.opened()
        return cash_views.by_category(profile, day_for(profile), group, category)

    @app.get("/api/cash-flow/income")
    def show_income() -> dict:
        profile = sign_in.opened()
        return cash_views.income(profile, day_for(profile))

    @app.get("/api/cash-flow/recurring")
    def show_recurring() -> dict:
        profile = sign_in.opened()
        return cash_views.recurring_view(profile, day_for(profile))

    # -- the owner's categories: local records only (requirement 11.8) --------------

    @app.get("/api/categories")
    def list_categories() -> dict:
        profile = sign_in.opened()
        return cash_views.categories_view(profile, day_for(profile))

    @app.get("/api/categories/transactions/{transaction_id}/reach")
    def rule_reach(transaction_id: int, category: int) -> dict:
        moved = records.rule_reach(sign_in.opened(), transaction_id, category)
        return {"others": moved}

    @app.post("/api/categories/groups", status_code=201)
    def add_group(body: NewGroup) -> dict:
        return {"id": records.add_group(sign_in.opened(), body.name, body.counts_as)}

    @app.put("/api/categories/groups/{group_id}", status_code=204)
    def change_group(group_id: int, body: GroupChange) -> None:
        records.change_group(
            sign_in.opened(),
            group_id,
            name=body.name,
            counts_as=body.counts_as,
            position=body.position,
        )

    @app.post("/api/categories", status_code=201)
    def add_category(body: NewCategory) -> dict:
        return {"id": records.add_category(sign_in.opened(), body.group_id, body.name)}

    @app.put("/api/categories/{category_id}", status_code=204)
    def change_category(category_id: int, body: CategoryChange) -> None:
        profile = sign_in.opened()
        if body.name is not None:
            records.rename_category(profile, category_id, body.name)
        if body.essential is not None or body.everyday is not None:
            projection_settings.set_category_flags(
                profile, category_id, body.essential, body.everyday
            )

    @app.put("/api/categories/transactions/{transaction_id}", status_code=204)
    def set_transaction_category(transaction_id: int, body: TransactionCategory) -> None:
        profile = sign_in.opened()
        records.set_transaction_category(
            profile, transaction_id, body.category_id, body.every_time, day_for(profile)
        )

    @app.delete("/api/categories/vendor-rules/{rule_id}", status_code=204)
    def remove_vendor_rule(rule_id: int) -> None:
        records.remove_vendor_rule(sign_in.opened(), rule_id)

    @app.put("/api/categories/bank-labels/{label}", status_code=204)
    def match_bank_label(label: str, body: LabelMatch) -> None:
        records.match_label(sign_in.opened(), label, body.category_id)

    @app.put("/api/recurring/vendors", status_code=204)
    def mark_vendor(body: VendorMark) -> None:
        profile = sign_in.opened()
        decision = body.decision.replace("-", "_") if body.decision else None
        records.mark_vendor(profile, body.vendor, decision, day_for(profile))

    # -- projections (docs/projections.md) -------------------------------------------

    @app.get("/api/projections/monthly")
    def show_monthly() -> dict:
        profile = sign_in.opened()
        return projection_views.monthly(profile, day_for(profile))

    @app.get("/api/projections/long-term")
    def show_long_term() -> dict:
        profile = sign_in.opened()
        return projection_views.long_term(profile, day_for(profile))

    @app.get("/api/settings/assumptions")
    def show_assumptions() -> dict:
        return projection_settings.assumptions_answer(sign_in.opened())

    @app.put("/api/settings/assumptions")
    def set_assumptions(body: NewAssumptions) -> dict:
        given = body.model_dump(exclude_none=True, by_alias=True)
        return projection_settings.set_assumptions(sign_in.opened(), given)

    # -- real estate --------------------------------------------------------------

    @app.get("/api/assets/net-worth")
    def show_net_worth(period: str = asset_views.DEFAULT_PERIOD) -> dict:
        profile = sign_in.opened()
        return asset_views.net_worth(profile, day_for(profile), period)

    @app.get("/api/assets/debts")
    def show_debts() -> dict:
        return asset_views.debts(sign_in.opened())

    @app.get("/api/properties")
    def show_properties() -> dict:
        return asset_views.properties(sign_in.opened())

    @app.post("/api/properties", status_code=201)
    def add_property(body: PropertyRecord) -> dict:
        fields = real_estate.PropertyFields(**body.model_dump())
        return {"id": real_estate.add_property(sign_in.opened(), fields)}

    @app.put("/api/properties/{property_id}", status_code=204)
    def change_property(property_id: int, body: PropertyRecord) -> None:
        fields = real_estate.PropertyFields(**body.model_dump())
        real_estate.change_property(sign_in.opened(), property_id, fields)

    @app.delete("/api/properties/{property_id}", status_code=204)
    def remove_property(property_id: int) -> None:
        real_estate.remove_property(sign_in.opened(), property_id)

    # -- connections --------------------------------------------------------------

    def refresh_now(profile) -> dict:
        """This profile's refresh: the one under way or just ended, else the one kept in
        the profile from before (requirement 10.29), else none."""
        if working_for["refresh"] is profile:
            return refresher.state()
        kept = kept_result(profile)
        return {"state": "finished", "result": kept} if kept is not None else {"state": "idle"}

    def connections_now() -> dict:
        profile = sign_in.opened()
        idle = {"state": "idle"}
        # The demo takes no connection, so it never asks Credential Manager about logins.
        is_demo = profile.name.lower() == demo.DEMO_NAME
        return {
            "connections": [
                {
                    "id": row["id"],
                    "institution": row["institution"],
                    "refreshed_at": row["refreshed_at"],
                    "tried_at": row["tried_at"],
                    "permission_ends_on": row["permission_ends_on"],
                    "connected_here": row["connected_here"],
                    "attention": row["attention"],
                }
                for row in connection_store.listed(profile, today())
            ],
            # Logins held on this PC that this profile does not have yet.
            "waiting": len(connection_store.waiting(profile)),
            "logins_used": 0 if is_demo else len(connection_store.held_logins()),
            "login_limit": connection_store.LOGIN_LIMIT,
            "can_connect": not is_demo,
            "refresh": refresh_now(profile),
            "linking": (
                linking.state()
                if linking is not None and working_for["linking"] is profile
                else idle
            ),
        }

    def the_browser() -> Linking:
        if linking is None:
            raise ConnectionProblem("no_browser", "This copy of the app cannot open a browser.")
        return linking

    @app.get("/api/connections")
    def list_connections() -> dict:
        return connections_now()

    @app.post("/api/connections/take-over")
    def take_over_connections() -> dict:
        taken = connection_store.take_over(sign_in.opened())
        return {**taken, **connections_now()}

    @app.post("/api/connections", status_code=202)
    def connect_institution() -> dict:
        profile = sign_in.opened()
        the_browser().connect(profile)
        working_for["linking"] = profile
        return connections_now()

    @app.post("/api/connections/{connection_id}/renewal", status_code=202)
    def renew_connection(connection_id: int) -> dict:
        profile = sign_in.opened()
        the_browser().renew(profile, connection_id)
        working_for["linking"] = profile
        return connections_now()

    @app.post("/api/connections/refresh", status_code=202)
    def refresh_connections() -> dict:
        profile = sign_in.opened()
        refresher.start(profile)
        working_for["refresh"] = profile
        return connections_now()

    built = _built_screen()
    if built is not None:
        app.mount("/", StaticFiles(directory=built, html=True), name="screen")

    return app
