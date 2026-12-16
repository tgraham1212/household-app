"""The answers for Projections › Monthly and Long term (docs/projections.md).

Each is worked out on request from what the open profile holds, and nothing is stored
(requirement 14.20). The answer shapes are design Decision 7 of change projections, the
same as `Monthly` and `LongTerm` in ui/src/api/client.ts.
"""

from __future__ import annotations

from datetime import date

from household.projections import ProjectionProblem
from household.protection.opened import OpenProfile


def monthly(profile: OpenProfile, today: date) -> dict:
    """GET /api/projections/monthly (Calc 18). Built by piece B."""
    raise ProjectionProblem("not_built", "Projections › Monthly is not built yet.")


def long_term(profile: OpenProfile, today: date) -> dict:
    """GET /api/projections/long-term (Calc 19). Built by piece C."""
    raise ProjectionProblem("not_built", "Projections › Long term is not built yet.")
