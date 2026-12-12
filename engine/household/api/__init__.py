"""The local API: the requests the screen can make of the engine.

Every request is listed in docs/local-api.md. Requests that change something
change only the owner's local records, never a financial account
(requirement 5.3). Only the window or browser tab this engine was started for
gets an answer (requirements 5.8 and 5.9; see session.py).
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import RedirectResponse, Response

from household import APP_NAME, __version__, config
from household.api import session as session_key
from household.profiles import ProfileError, ProfileStore

_STATUS_FOR = {"invalid": 400, "exists": 409, "missing": 404}


class ProfileName(BaseModel):
    name: str


class Status(BaseModel):
    app: str
    version: str
    profile: str | None


class ProfileList(BaseModel):
    profiles: list[str]
    open: str | None


def _built_screen() -> Path | None:
    root = config.project_root()
    if root is None:
        return None
    built = root / "ui" / "dist"
    return built if (built / "index.html").is_file() else None


def create_app(data_dir: Path | None = None, start_key: str | None = None) -> FastAPI:
    """The engine's app. With no start-up key given, it makes its own."""
    app = FastAPI(title=APP_NAME, version=__version__, docs_url=None, redoc_url=None)
    session = session_key.Session(start_key)
    app.state.session = session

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

    def store() -> ProfileStore:
        return ProfileStore(data_dir)

    def listing() -> ProfileList:
        profiles = store()
        return ProfileList(profiles=profiles.list(), open=profiles.open_name())

    def refuse(error: ProfileError) -> HTTPException:
        return HTTPException(status_code=_STATUS_FOR[error.kind], detail=str(error))

    @app.get(session_key.ENTER_PATH, response_model=None)
    def enter(key: str = "") -> Response:
        issued = session.enter(key)
        if issued is None:
            return session_key.refusal()
        response = RedirectResponse("/", status_code=303)
        # No expiry date: the cookie lasts as long as the window. HttpOnly keeps
        # it from page scripts; SameSite=Strict keeps it from other sites' requests.
        response.set_cookie(
            session_key.COOKIE, issued, httponly=True, samesite="strict", path="/"
        )
        return response

    @app.get("/api/status")
    def status() -> Status:
        return Status(app=APP_NAME, version=__version__, profile=store().open_name())

    @app.get("/api/profiles")
    def list_profiles() -> ProfileList:
        return listing()

    @app.post("/api/profiles", status_code=201)
    def create_profile(body: ProfileName) -> ProfileList:
        try:
            store().create(body.name)
        except ProfileError as error:
            raise refuse(error) from error
        return listing()

    @app.put("/api/profiles/open")
    def open_profile(body: ProfileName) -> ProfileList:
        try:
            store().switch(body.name)
        except ProfileError as error:
            raise refuse(error) from error
        return listing()

    built = _built_screen()
    if built is not None:
        app.mount("/", StaticFiles(directory=built, html=True), name="screen")

    return app
