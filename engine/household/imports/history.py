"""Importing a bank's file into the open profile, listing the imports and removing one
(docs/statement-import.md; requirements 10.18 to 10.26 and 9.4).

An import and a removal each change the profile in one block, after a safety copy. The
answer shapes are design Decision 7 of change statement-import, the same as `History` and
`ImportResult` in ui/src/api/client.ts.
"""

from __future__ import annotations

from datetime import date

from household.imports import ImportProblem
from household.protection.opened import OpenProfile


def history(profile: OpenProfile, today: date) -> dict:
    """GET /api/accounts/history. Built by piece B."""
    raise ImportProblem("not_built", "Settings › History is not built yet.")


def import_file(profile: OpenProfile, data: bytes, today: date) -> dict:
    """POST /api/accounts/history/imports. Built by piece B."""
    raise ImportProblem("not_built", "Importing a bank's file is not built yet.")


def remove(profile: OpenProfile, import_id: int) -> None:
    """DELETE /api/accounts/history/imports/{id}. Built by piece B."""
    raise ImportProblem("not_built", "Removing an import is not built yet.")
