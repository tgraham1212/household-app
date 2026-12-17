"""The category of a transaction (Calc 5 in docs/calculations.md; requirements 11.1, 11.2, 11.4).

A transaction takes the first of these that applies: the owner's change to it, the owner's
rule for its vendor, the owner's category for its bank label, for a transaction from a
bank's file the category its vendor usually has, or else "To sort". Its group then says
whether it counts as spending, income or not counted.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from household.calculations.vendors import vendor_key, vendor_name

# Where a transaction's category came from, in the order they are tried.
OWNER, VENDOR_RULE, BANK_LABEL, TO_SORT = "owner", "vendor_rule", "bank_label", "to_sort"
# For a transaction from a bank's file only: its vendor's usual category (requirement 11.1).
USUAL = "vendor_usual"


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    group_id: int
    group: str
    counts_as: str  # spending, income or not_counted
    group_position: int
    position: int


@dataclass(frozen=True)
class Choices:
    """The owner's categories and choices, as read from the profile."""

    categories: Mapping[int, Category]
    vendor_rules: Mapping[str, int]  # vendor key -> category id
    label_matches: Mapping[str, int | None]  # bank label -> category id; None is "To sort"
    # vendor key -> the category its transactions not from a file have most often
    usual: Mapping[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Sorted:
    """One transaction's category, where it came from, and its vendor and bank label."""

    category: Category | None  # None is "To sort"
    source: str
    vendor: str
    bank_label: str | None


def bank_label(transaction: Mapping) -> str | None:
    """The detailed label, or the primary label when no detailed one is given."""
    return transaction["subcategory"] or transaction["category"] or None


def label_match(transaction: Mapping, matches: Mapping[str, int | None]) -> tuple[bool, int | None]:
    """Whether a match applies, and its category. The detailed label is tried first; a
    match row with no category sends the label to "To sort" even when its primary label
    is matched."""
    for label in (transaction["subcategory"], transaction["category"]):
        if label and label in matches:
            return matches[label] is not None, matches[label]
    return False, None


def sort(transaction: Mapping, choices: Choices) -> Sorted:
    """The first category that applies to one transaction (requirement 11.1)."""
    vendor = vendor_name(transaction["merchant"], transaction["description"])
    label = bank_label(transaction)
    found = transaction["owner_category_id"]
    if found in choices.categories:
        return Sorted(choices.categories[found], OWNER, vendor, label)
    found = choices.vendor_rules.get(vendor_key(vendor))
    if found in choices.categories:
        return Sorted(choices.categories[found], VENDOR_RULE, vendor, label)
    applies, found = label_match(transaction, choices.label_matches)
    if applies and found in choices.categories:
        return Sorted(choices.categories[found], BANK_LABEL, vendor, label)
    # A bank's file gives no label, so its rows take the vendor's usual category. Plaid's
    # rows (no import_id) never do.
    if transaction["import_id"] is not None:
        found = choices.usual.get(vendor_key(vendor))
        if found in choices.categories:
            return Sorted(choices.categories[found], USUAL, vendor, label)
    return Sorted(None, TO_SORT, vendor, label)


def counts_as(sorted_: Sorted, amount_minor: int) -> str:
    """What a transaction counts as (requirement 11.2): its group's setting, or for one
    still to sort, spending when money went out and income when it came in."""
    if sorted_.category is not None:
        return sorted_.category.counts_as
    return "spending" if amount_minor < 0 else "income"


def totals(transactions, choices: Choices) -> dict[str, int]:
    """Spending and income in minor units, each as a positive figure when money went out or
    came in; not-counted transactions are left out. A refund in a spending category lowers
    spending."""
    found = {"spending": 0, "income": 0}
    for transaction in transactions:
        amount = transaction["amount_minor"]
        kind = counts_as(sort(transaction, choices), amount)
        if kind == "spending":
            found["spending"] -= amount
        elif kind == "income":
            found["income"] += amount
    return found


def reach(transactions, choices: Choices, vendor: str, category_id: int, chosen_id: int) -> int:
    """How many other transactions of `vendor` a rule for `category_id` would move: those
    the owner has not changed one by one, whose category is now a different one
    (requirement 11.6)."""
    key = vendor_key(vendor)
    moved = 0
    for transaction in transactions:
        if transaction["id"] == chosen_id or transaction["owner_category_id"] is not None:
            continue
        found = sort(transaction, choices)
        if vendor_key(found.vendor) != key:
            continue
        if found.category is None or found.category.id != category_id:
            moved += 1
    return moved
