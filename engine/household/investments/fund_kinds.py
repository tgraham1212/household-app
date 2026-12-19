"""The owner's kind for each fund (requirements 12.60 to 12.62, docs/investments.md).

The bank connection says only that a security is a mutual fund or an ETF, not what it holds.
Settings › Account kinds lists each fund held today, and the owner sets its kind, splits it by
shares, or puts it back to the bank's kind. Holdings then counts each fund by that choice
(investments/views.py). The choice is kept in the profile's `fund_kinds` table, which no
refresh writes, so every later refresh keeps it.
"""

from __future__ import annotations

from datetime import date

from household.investments import views
from household.investments.views import FUND_KINDS, SPLIT_KINDS, InvestmentProblem
from household.protection.opened import OpenProfile

SPLIT_REFUSED = "Shares add up to 100%."
NO_SUCH_FUND = "There is no such fund."


def funds(profile: OpenProfile, today: date) -> list[dict]:
    """Each fund held today, largest first: one the bank calls a mutual fund or an ETF, or
    one the owner has set, never a cash-like one (design Decision 2)."""
    held, rows = views.every_holding(profile, today)
    listed = []
    for row in rows:
        security_id = row["security_id"]
        security = held.securities[security_id]
        chosen = held.fund_kinds.get(security_id, {})
        if security["cash_like"] or not (views.is_fund(security) or chosen):
            continue
        listed.append(
            {
                "security_id": security_id,
                "symbol": row["symbol"],
                "name": row["name"],
                "accounts": [account["name"] for account in row["accounts"]],
                "value": row["value"],
                # The bank's own word for it, such as "mutual fund" or "etf".
                "reported": security["kind"],
                # The owner's choice: one kind, or a split's shares, or neither.
                "kind": next(iter(chosen)) if len(chosen) == 1 else None,
                "split": {kind: chosen.get(kind, 0) for kind in SPLIT_KINDS}
                if len(chosen) > 1
                else None,
            }
        )
    return listed


def set_kind(profile: OpenProfile, security_id: int, kind: str | None) -> None:
    """Set a fund to one kind, or with nothing given, back to the bank's kind (12.60)."""
    if kind is not None and kind not in FUND_KINDS:
        raise InvestmentProblem("invalid", f"{kind!r} is not a kind a fund is set to.")
    _keep(profile, security_id, {kind: 100} if kind else {})


def set_split(profile: OpenProfile, security_id: int, shares: dict) -> None:
    """Split a fund by whole-number shares of US stocks, International stocks, Bonds and Cash
    that add up to 100 (12.61), or refuse it and keep the fund's earlier kind (12.62). A split
    with one share of 100 is stored as that kind."""
    whole = _whole(shares)
    _keep(profile, security_id, {kind: share for kind, share in whole.items() if share})


def _whole(shares: dict) -> dict[str, int]:
    if not isinstance(shares, dict) or any(kind not in SPLIT_KINDS for kind in shares):
        raise InvestmentProblem("invalid", SPLIT_REFUSED)
    whole = {}
    for kind in SPLIT_KINDS:
        share = shares.get(kind, 0)
        if isinstance(share, float) and share.is_integer():
            share = int(share)
        if isinstance(share, bool) or not isinstance(share, int) or not 0 <= share <= 100:
            raise InvestmentProblem("invalid", SPLIT_REFUSED)
        whole[kind] = share
    if sum(whole.values()) != 100:
        raise InvestmentProblem("invalid", SPLIT_REFUSED)
    return whole


def _keep(profile: OpenProfile, security_id: int, chosen: dict[str, int]) -> None:
    """Replace the fund's rows with the choice given: none follows the bank's kind."""
    with profile.change() as connection:
        security = connection.execute(
            "SELECT kind, cash_like FROM securities WHERE id = ?", (security_id,)
        ).fetchone()
        set_before = connection.execute(
            "SELECT 1 FROM fund_kinds WHERE security_id = ?", (security_id,)
        ).fetchone()
        if security is None or security["cash_like"] or not (
            views.is_fund(dict(security)) or set_before
        ):
            raise InvestmentProblem("missing", NO_SUCH_FUND)
        connection.execute("DELETE FROM fund_kinds WHERE security_id = ?", (security_id,))
        connection.executemany(
            "INSERT INTO fund_kinds (security_id, kind, share) VALUES (?, ?, ?)",
            [(security_id, kind, share) for kind, share in chosen.items()],
        )
