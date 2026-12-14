"""The definitions every data source follows (requirement 1.1).

A data source can only fetch. There is no operation here that could change
an account, so no data source can offer one. `DataSource` is a place accounts
are read from; `PriceSource` is a place market prices are read from. A check
(tests/test_read_only.py) fails if either definition, or any class built on
one, gains a public operation whose name does not begin with `fetch_`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date


class SourceError(Exception):
    """A source could not give what was asked. `code` is the outside service's own code."""

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


class NeedsSignIn(SourceError):
    """The institution wants the owner to sign in again before it gives more."""


class NotReady(SourceError):
    """The outside service is still collecting this; a later read will have it."""


class Refused(SourceError):
    """The outside service refused the request."""


class CouldNotReach(SourceError):
    """The outside service could not be reached."""


class DataSource(ABC):
    """A place financial data is read from: a file, or a read-only aggregator."""

    @abstractmethod
    def fetch_accounts(self) -> list[dict]:
        """The accounts this source knows about."""

    @abstractmethod
    def fetch_balances(self) -> list[dict]:
        """The latest balance of each account."""

    @abstractmethod
    def fetch_transactions(self, start: date, end: date) -> list[dict]:
        """Transactions posted from `start` to `end`, both included."""

    def fetch_holdings(self) -> list[dict]:
        """Investment positions. Sources without investments return none."""
        return []

    def fetch_transaction_changes(self, bookmark: str | None) -> dict | None:
        """Transactions added, changed and withdrawn since a bookmark, and the next bookmark.

        Sources that cannot read changes return nothing.
        """
        return None

    def fetch_investment_activity(self, start: date, end: date) -> list[dict]:
        """Buys, sales, dividends and the like from `start` to `end`, both included."""
        return []

    def fetch_liabilities(self) -> list[dict]:
        """Card and loan details. Sources without them return none."""
        return []


class PriceSource(ABC):
    """A place market prices are read from. Like a data source, it can only fetch."""

    @abstractmethod
    def fetch_daily_prices(self, symbol: str, start: date, end: date) -> list[dict]:
        """End-of-day prices of one symbol from `start` to `end`, both included.

        Each record is {"on": ISO date, "close", "adj_close", "split_factor"}, the last three
        as exact decimal text.
        """
