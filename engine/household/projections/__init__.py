"""Projections: where the household is heading (need 14, docs/projections.md).

A usual month and the next 12 months (Projections › Monthly), every part of net worth
carried forward 20 years (Projections › Long term), and the settings both read: each
category's Essential and Everyday flags and the assumptions in Settings › Assumptions.
Nothing here is stored except those settings; every figure is worked out on request.
"""


class ProjectionProblem(Exception):
    """A request about projections that cannot be met, with what to tell the owner."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind  # "invalid", "missing" or "not_built"
