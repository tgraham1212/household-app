"""Connecting a new institution, and renewing a connection (requirements 10.3, 10.12).

Both run on Plaid's own page in the owner's default browser. The app never
shows that page and never sees a bank password:

1. the engine asks Plaid for a linking page and opens its address in the browser;
2. a background worker asks Plaid every few seconds whether the page was finished;
3. when it was, a new connection's access token goes to Credential Manager and
   its row into the profile; a renewal stores only the new permission date.

One linking page is waited for at a time. The wait ends after 30 minutes, or
as soon as the profile is closed (lock, sleep, sign-out).
"""

from __future__ import annotations

import threading
import time
import webbrowser
from collections.abc import Callable
from urllib.parse import urlsplit

from household.connections import store
from household.connections.store import ConnectionProblem
from household.protection import ProtectionError
from household.protection.opened import OpenProfile
from household.sources import plaid
from household.sources.base import SourceError
from household.sources.plaid import Keys, PlaidSource

CLIENT_NAME = "Personal finance app"
DAYS_OF_HISTORY = 730  # Plaid's most; it cannot be raised after linking
POLL_SECONDS = 5.0
LIMIT_SECONDS = 30 * 60.0
# The page must be Plaid's own, over https, before the browser is sent to it.
_PAGE_HOST_ENDING = ".plaid.com"

NOTHING_CONNECTED = "No institution was connected."


def _run_in_thread(work: Callable[[], None]) -> None:
    threading.Thread(target=work, name="linking", daemon=True).start()


class Linking:
    """The one linking page being waited for, if any."""

    def __init__(
        self,
        open_browser: Callable[[str], object] = webbrowser.open,
        clock: Callable[[], float] = time.monotonic,
        wait: Callable[[float], object] = time.sleep,
        run: Callable[[Callable[[], None]], None] = _run_in_thread,
    ) -> None:
        self._open_browser = open_browser
        self._clock = clock
        self._wait = wait
        self._run = run
        self._lock = threading.Lock()
        self._state: dict = {"state": "idle"}

    def state(self) -> dict:
        """idle; waiting (with what for); or finished (with whether it worked, and a message)."""
        with self._lock:
            return dict(self._state)

    def _set(self, **state: object) -> None:
        with self._lock:
            self._state = state

    # -- starting ---------------------------------------------------------------

    def _start(self, profile: OpenProfile, keys: Keys, what: str, row: dict | None) -> None:
        with self._lock:
            if self._state.get("state") == "waiting":
                raise ConnectionProblem(
                    "busy", "Plaid's page is already open in your browser. Finish it first."
                )
            self._state = {"state": "waiting", "what": what}
        try:
            body: dict = {
                "client_name": CLIENT_NAME,
                "language": "en",
                "country_codes": ["US"],
                "user": {"client_user_id": store.user_label()},
                "hosted_link": {},
            }
            if row is None:
                body["products"] = ["transactions"]
                body["additional_consented_products"] = ["investments", "liabilities"]
                body["transactions"] = {"days_requested": DAYS_OF_HISTORY}
            else:
                # With the login's own token Plaid renews that login and makes no new one.
                body["access_token"] = store.token_for(row["login_id"])
            answer = plaid.call(keys, "/link/token/create", body)
            link_token, page = answer.get("link_token"), answer.get("hosted_link_url")
            parts = urlsplit(page) if isinstance(page, str) else None
            if (
                not isinstance(link_token, str)
                or parts is None
                or parts.scheme != "https"
                or not (parts.hostname or "").endswith(_PAGE_HOST_ENDING)
            ):
                raise ConnectionProblem("plaid", "Plaid did not give a linking page.")
            self._open_browser(page)
        except SourceError as error:
            self._set(state="idle")
            raise ConnectionProblem("plaid", str(error)) from error
        except BaseException:
            self._set(state="idle")
            raise
        started = self._clock()
        self._run(lambda: self._follow(profile, keys, link_token, what, row, started))

    def connect(self, profile: OpenProfile) -> None:
        """Open Plaid's page for a new institution. Finishing it uses 1 of Plaid's 10 logins."""
        store.may_connect(profile)
        self._start(profile, store.keys(), "connect", None)

    def renew(self, profile: OpenProfile, connection_id: int) -> None:
        """Open Plaid's page to renew a connection, with the login it already has."""
        store.may_connect(profile)
        with profile.read() as connection:
            found = connection.execute(
                "SELECT id, login_id, institution FROM connections WHERE id = ?", (connection_id,)
            ).fetchone()
        if found is None:
            raise ConnectionProblem("missing", "There is no such connection.")
        row = dict(found)
        if store.token_for(row["login_id"]) is None:
            raise ConnectionProblem(
                "not_here", f"{row['institution']} is not connected on this PC."
            )
        self._start(profile, store.keys(), "renew", row)

    # -- waiting ----------------------------------------------------------------

    def _finish(self, ok: bool, message: str) -> None:
        self._set(state="finished", ok=ok, message=message)

    def _follow(
        self,
        profile: OpenProfile,
        keys: Keys,
        link_token: str,
        what: str,
        row: dict | None,
        started: float,
    ) -> None:
        try:
            while True:
                if profile.closed:
                    return self._finish(False, f"The profile was locked. {NOTHING_CONNECTED}")
                if self._clock() - started >= LIMIT_SECONDS:
                    return self._finish(
                        False, f"Plaid's page was not finished in 30 minutes. {NOTHING_CONNECTED}"
                    )
                answer = plaid.call(keys, "/link/token/get", {"link_token": link_token})
                results, left = [], False
                for session in answer.get("link_sessions") or []:
                    if not isinstance(session, dict):
                        continue
                    added = (session.get("results") or {}).get("item_add_results") or []
                    results += [one for one in added if isinstance(one, dict)]
                    left = left or session.get("exit") is not None
                if results:
                    if row is None:
                        return self._connected(profile, keys, results)
                    return self._renewed(profile, keys, row)
                if left:
                    return self._finish(False, NOTHING_CONNECTED)
                self._wait(POLL_SECONDS)
        except (SourceError, ConnectionProblem, ProtectionError) as error:
            self._finish(False, f"{error} {NOTHING_CONNECTED}" if row is None else str(error))
        except Exception:  # noqa: BLE001 - a worker must always leave a final state
            self._finish(False, "Something went wrong while waiting for Plaid's page.")

    def _connected(self, profile: OpenProfile, keys: Keys, results: list[dict]) -> None:
        names = []
        for result in results:
            exchanged = plaid.call(
                keys, "/item/public_token/exchange", {"public_token": result.get("public_token")}
            )
            token = exchanged.get("access_token")
            if not isinstance(token, str) or not token:
                raise ConnectionProblem("plaid", "Plaid did not give the login.")
            login = PlaidSource(keys, token).fetch_login()
            # Checked before anything is kept: a login that is not read-only leaves no token.
            store.check_read_only(login)
            store.remember_login(login["login_id"], token)
            with profile.change() as connection:
                store.add(connection, login)
            names.append(login["institution"])
        self._finish(True, f"Connected {', '.join(names)}.")

    def _renewed(self, profile: OpenProfile, keys: Keys, row: dict) -> None:
        token = store.token_for(row["login_id"])
        login = PlaidSource(keys, token).fetch_login()  # type: ignore[arg-type]
        store.check_read_only(login)
        with profile.change() as connection:
            connection.execute(
                "UPDATE connections SET permission_ends_on = ?, outcome = NULL,"
                " outcome_code = NULL WHERE id = ?",
                (login["permission_ends_on"], row["id"]),
            )
        self._finish(True, f"Renewed {row['institution']}.")
