"""The definition every data source follows (requirement 1.1).

A data source can only fetch. There is no operation here that could change
an account, so no data source can offer one. A check
(tests/test_read_only.py) fails if this definition, or any class built on
it, gains a public operation whose name does not begin with `fetch_`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date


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

    def fetch_prices(self, symbols: list[str], on: date) -> list[dict]:
        """Prices of securities on a date. Sources without prices return none."""
        return []
