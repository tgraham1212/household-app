"""Whether an investment account is Retirement or Brokerage (requirement 12.8, Decision 4).

An account counts as Retirement when the owner says so, or, when the owner has not
chosen, when its reported subtype is one of the tax-sheltered subtypes below. Every
other investment account counts as Brokerage. The list is also in docs/investments.md,
and the test checks the two agree.
"""

from __future__ import annotations

from household.connections.store import ConnectionProblem
from household.protection.opened import OpenProfile

RETIREMENT = "retirement"
BROKERAGE = "brokerage"
TYPES = (RETIREMENT, BROKERAGE)

# Plaid's tax-sheltered subtypes, with the Canadian and British ones (Decision 4).
RETIREMENT_SUBTYPES = frozenset(
    {
        "401a", "401k", "403b", "457b", "529", "education savings account",
        "health reimbursement arrangement", "hsa", "ira", "keogh",
        "non-taxable brokerage account", "pension", "profit sharing plan", "retirement",
        "roth", "roth 401k", "sarsep", "sep ira", "simple ira", "thrift savings plan",
        "lif", "lira", "lrif", "lrsp", "prif", "rdsp", "resp", "rlif", "rrif", "rrsp",
        "sipp", "tfsa", "isa",
    }
)  # fmt: skip


def type_of(reported_subtype: str | None, chosen: str | None = None) -> str:
    """Retirement or Brokerage: the owner's choice, else what the subtype says."""
    if chosen in TYPES:
        return chosen
    subtype = (reported_subtype or "").strip().lower()
    return RETIREMENT if subtype in RETIREMENT_SUBTYPES else BROKERAGE


def set_type(profile: OpenProfile, account_id: int, chosen: str | None) -> None:
    """The owner sets an investment account to Retirement or Brokerage, which later
    refreshes keep. With nothing given, the account goes back to following its subtype."""
    if chosen is not None and chosen not in TYPES:
        raise ConnectionProblem("invalid", f"{chosen!r} is not retirement or brokerage.")
    with profile.change() as connection:
        row = connection.execute("SELECT kind FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if row is None:
            raise ConnectionProblem("missing", "There is no such account.")
        if row["kind"] != "investment":
            raise ConnectionProblem(
                "invalid", "Only an investment account is Retirement or Brokerage."
            )
        connection.execute(
            "UPDATE accounts SET investment_type = ? WHERE id = ?", (chosen, account_id)
        )
