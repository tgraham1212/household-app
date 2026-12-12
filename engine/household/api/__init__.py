"""The local API: the requests the screen can make of the engine.

Every request is listed in docs/local-api.md. Requests that change something
change only the owner's local records, never a financial account
(requirement 5.3).
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from household import APP_NAME, __version__, config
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


def create_app(data_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title=APP_NAME, version=__version__, docs_url=None, redoc_url=None)
    # Answer only requests addressed to this PC, whatever name a web page used.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    def store() -> ProfileStore:
        return ProfileStore(data_dir)

    def listing() -> ProfileList:
        profiles = store()
        return ProfileList(profiles=profiles.list(), open=profiles.open_name())

    def refuse(error: ProfileError) -> HTTPException:
        return HTTPException(status_code=_STATUS_FOR[error.kind], detail=str(error))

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
