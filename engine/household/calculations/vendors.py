"""Vendor names (Calc 4 in docs/calculations.md; requirement 11.5).

A transaction's vendor is the merchant name the bank gives, or else its description
cleaned of the parts that change from visit to visit: a card processor's tag in front,
store numbers and other runs of 3 or more digits, and trailing punctuation. Rules and
recurring items are kept by the vendor's key, its name folded to lower case, so that
`CORNER MARKET #0412` and `Corner Market #0388` are one vendor.
"""

from __future__ import annotations

import re

# Tags card processors put in front of the shop's own name.
_PROCESSOR = re.compile(r"^\s*(?:SQ\s*\*|TST\s*\*|PAYPAL\s*\*|SP\s*\*)\s*", re.IGNORECASE)
_NUMBERS = re.compile(r"#\s*\d*|\d{3,}")
_TRAILING = re.compile(r"[\s\-\*#.,;:/]+$")
_SPACES = re.compile(r"\s+")


def vendor_name(merchant: str | None, description: str | None) -> str:
    """The vendor's name as shown: the merchant name, or the cleaned description."""
    if merchant and merchant.strip():
        return _SPACES.sub(" ", merchant.strip())
    text = _PROCESSOR.sub("", description or "")
    text = _NUMBERS.sub(" ", text)
    text = _SPACES.sub(" ", text).strip()
    text = _TRAILING.sub("", text)
    if text.isupper():
        text = text.title()
    return text or (description or "").strip()


def vendor_key(name: str) -> str:
    """The key rules and recurring decisions are kept by: the name folded to lower case."""
    return name.casefold()
