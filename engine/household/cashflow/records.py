"""The owner's own records about money in and out: groups, categories, changes to single
transactions, vendor rules, bank-label matches and recurring decisions
(requirements 11.1 to 11.12; docs/cash-flow.md).

Every function here changes the open profile alone. Nothing is sent anywhere, which keeps
the app read-only (requirement 11.8).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date

from household.calculations import categories
from household.calculations.categories import Category, Choices
from household.calculations.vendors import vendor_key, vendor_name
from household.protection.opened import OpenProfile

COUNTS_AS = ("spending", "income", "not_counted")
DECISIONS = ("recurring", "one_time")
NAME_LIMIT = 60  # characters


class CashFlowProblem(Exception):
    """Something the owner asked for could not be done. `kind` names the reason:
    `invalid`, `missing` or `exists`."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


def _name(name: str) -> str:
    cleaned = " ".join(name.split())
    if not cleaned:
        raise CashFlowProblem("invalid", "A name is needed.")
    if len(cleaned) > NAME_LIMIT:
        raise CashFlowProblem("invalid", f"A name can be at most {NAME_LIMIT} characters.")
    return cleaned


def _counts_as(counts_as: str) -> str:
    if counts_as not in COUNTS_AS:
        raise CashFlowProblem("invalid", "A group counts as spending, income or not counted.")
    return counts_as


def _unused(connection, table: str, name: str, apart_from: int | None = None) -> None:
    # `table` is one of two fixed names.
    found = connection.execute(
        f"SELECT id FROM {table} WHERE name = ? COLLATE NOCASE AND id IS NOT ?",  # noqa: S608
        (name, apart_from),
    ).fetchone()
    if found is not None:
        what = "group" if table == "category_groups" else "category"
        raise CashFlowProblem("exists", f"There is already a {what} named {name}.")


def _exists(connection, table: str, row_id: int, what: str) -> None:
    # `table` is a fixed name.
    if connection.execute(f"SELECT 1 FROM {table} WHERE id = ?", (row_id,)).fetchone() is None:  # noqa: S608
        raise CashFlowProblem("missing", f"There is no such {what}.")


# -- reading -------------------------------------------------------------------------


def read_choices(connection) -> Choices:
    """The owner's categories, vendor rules and label matches, and each vendor's usual
    category from the transactions not from a bank's file, for Calc 5."""
    categories = {
        row["id"]: Category(
            id=row["id"],
            name=row["name"],
            group_id=row["group_id"],
            group=row["group_name"],
            counts_as=row["counts_as"],
            group_position=row["group_position"],
            position=row["position"],
        )
        for row in connection.execute(
            "SELECT categories.*, category_groups.name AS group_name,"
            " category_groups.counts_as, category_groups.position AS group_position"
            " FROM categories JOIN category_groups ON category_groups.id = categories.group_id"
        )
    }
    rules = dict(connection.execute("SELECT vendor_key, category_id FROM vendor_rules"))
    matches = dict(connection.execute("SELECT label, category_id FROM label_matches"))
    found = Choices(categories, rules, matches)
    return replace(found, usual=_usual_categories(connection, found))


def _usual_categories(connection, choices: Choices) -> dict[str, int]:
    """For each vendor key, the category most of its posted transactions not from a file
    have, found by the first three steps of Calc 5; a tie goes to the latest of them
    (requirement 11.1). A vendor none of whose transactions has a category is left out."""
    posted = connection.execute(
        "SELECT * FROM transactions WHERE import_id IS NULL AND pending = 0"
        " ORDER BY posted_on, id"
    )
    counts: dict[str, dict[int, int]] = {}
    latest: dict[str, int] = {}
    for row in posted:  # oldest first, so the last one seen for a vendor is the latest
        sorted_ = categories.sort(row, choices)
        if sorted_.category is None:
            continue
        key = vendor_key(sorted_.vendor)
        counts.setdefault(key, {}).setdefault(sorted_.category.id, 0)
        counts[key][sorted_.category.id] += 1
        latest[key] = sorted_.category.id
    return {
        key: max(by_category, key=lambda one: (by_category[one], one == latest[key]))
        for key, by_category in counts.items()
    }


def rule_reach(profile: OpenProfile, transaction_id: int, category_id: int) -> int:
    """How many other transactions a rule "every time" for this transaction's vendor would
    move, told to the owner before the rule is saved (requirement 11.6)."""
    with profile.read() as connection:
        row = connection.execute(
            "SELECT merchant, description FROM transactions WHERE id = ?", (transaction_id,)
        ).fetchone()
        if row is None:
            raise CashFlowProblem("missing", "There is no such transaction.")
        _exists(connection, "categories", category_id, "category")
        choices = read_choices(connection)
        rows = connection.execute(
            "SELECT id, merchant, description, category, subcategory, owner_category_id,"
            " import_id FROM transactions"
        ).fetchall()
    vendor = vendor_name(row["merchant"], row["description"])
    return categories.reach(rows, choices, vendor, category_id, transaction_id)


# -- groups and categories -----------------------------------------------------------


def add_group(profile: OpenProfile, name: str, counts_as: str) -> int:
    """A new group, last in the owner's order."""
    name, counts_as = _name(name), _counts_as(counts_as)
    with profile.change() as connection:
        _unused(connection, "category_groups", name)
        last = connection.execute("SELECT COALESCE(MAX(position), 0) FROM category_groups")
        cursor = connection.execute(
            "INSERT INTO category_groups (name, counts_as, position) VALUES (?, ?, ?)",
            (name, counts_as, last.fetchone()[0] + 1),
        )
        return cursor.lastrowid


def change_group(
    profile: OpenProfile,
    group_id: int,
    *,
    name: str | None = None,
    counts_as: str | None = None,
    position: int | None = None,
) -> None:
    """Rename a group, change what it counts as, or move it to `position` (from 1)."""
    with profile.change() as connection:
        _exists(connection, "category_groups", group_id, "group")
        if name is not None:
            name = _name(name)
            _unused(connection, "category_groups", name, group_id)
            connection.execute("UPDATE category_groups SET name = ? WHERE id = ?", (name, group_id))
        if counts_as is not None:
            connection.execute(
                "UPDATE category_groups SET counts_as = ? WHERE id = ?",
                (_counts_as(counts_as), group_id),
            )
        if position is not None:
            order = [
                row["id"]
                for row in connection.execute("SELECT id FROM category_groups ORDER BY position")
            ]
            if not 1 <= position <= len(order):
                raise CashFlowProblem(
                    "invalid", f"A place in the order runs from 1 to {len(order)}."
                )
            order.remove(group_id)
            order.insert(position - 1, group_id)
            connection.executemany(
                "UPDATE category_groups SET position = ? WHERE id = ?",
                [(place, row_id) for place, row_id in enumerate(order, start=1)],
            )


def add_category(profile: OpenProfile, group_id: int, name: str) -> int:
    """A new category, last in its group."""
    name = _name(name)
    with profile.change() as connection:
        _exists(connection, "category_groups", group_id, "group")
        _unused(connection, "categories", name)
        last = connection.execute(
            "SELECT COALESCE(MAX(position), 0) FROM categories WHERE group_id = ?", (group_id,)
        )
        cursor = connection.execute(
            "INSERT INTO categories (group_id, name, position) VALUES (?, ?, ?)",
            (group_id, name, last.fetchone()[0] + 1),
        )
        return cursor.lastrowid


def rename_category(profile: OpenProfile, category_id: int, name: str) -> None:
    name = _name(name)
    with profile.change() as connection:
        _exists(connection, "categories", category_id, "category")
        _unused(connection, "categories", name, category_id)
        connection.execute("UPDATE categories SET name = ? WHERE id = ?", (name, category_id))


# -- the owner's choices about transactions ------------------------------------------


def set_transaction_category(
    profile: OpenProfile,
    transaction_id: int,
    category_id: int | None,
    every_time: bool,
    today: date,
) -> None:
    """Change one transaction's category, or set the rule for its vendor (requirement 11.6).

    Every time: the vendor's rule is set and this transaction's own change is cleared, so
    the rule decides it like the others. Once: only this transaction changes. A category of
    None, once, clears this transaction's own change.
    """
    with profile.change() as connection:
        row = connection.execute(
            "SELECT merchant, description FROM transactions WHERE id = ?", (transaction_id,)
        ).fetchone()
        if row is None:
            raise CashFlowProblem("missing", "There is no such transaction.")
        if category_id is not None:
            _exists(connection, "categories", category_id, "category")
        if not every_time:
            connection.execute(
                "UPDATE transactions SET owner_category_id = ? WHERE id = ?",
                (category_id, transaction_id),
            )
            return
        if category_id is None:
            raise CashFlowProblem("invalid", "A rule for a vendor needs a category.")
        vendor = vendor_name(row["merchant"], row["description"])
        connection.execute(
            "INSERT INTO vendor_rules (vendor_key, vendor, category_id, set_on) VALUES (?, ?, ?, ?)"
            " ON CONFLICT (vendor_key) DO UPDATE SET vendor = excluded.vendor,"
            " category_id = excluded.category_id, set_on = excluded.set_on",
            (vendor_key(vendor), vendor, category_id, today.isoformat()),
        )
        connection.execute(
            "UPDATE transactions SET owner_category_id = NULL WHERE id = ?", (transaction_id,)
        )


def remove_vendor_rule(profile: OpenProfile, rule_id: int) -> None:
    with profile.change() as connection:
        _exists(connection, "vendor_rules", rule_id, "vendor rule")
        connection.execute("DELETE FROM vendor_rules WHERE id = ?", (rule_id,))


def match_label(profile: OpenProfile, label: str, category_id: int | None) -> None:
    """Match a bank label to a category, or with None send it to "To sort"."""
    label = label.strip()
    if not label:
        raise CashFlowProblem("invalid", "A bank label is needed.")
    with profile.change() as connection:
        if category_id is not None:
            _exists(connection, "categories", category_id, "category")
        connection.execute(
            "INSERT INTO label_matches (label, category_id) VALUES (?, ?)"
            " ON CONFLICT (label) DO UPDATE SET category_id = excluded.category_id",
            (label, category_id),
        )


def mark_vendor(profile: OpenProfile, vendor: str, decision: str | None, today: date) -> None:
    """The owner's Recurring or One-time mark for a vendor; None forgets it (requirement 11.12)."""
    vendor = " ".join(vendor.split())
    if not vendor:
        raise CashFlowProblem("invalid", "A vendor is needed.")
    if decision is not None and decision not in DECISIONS:
        raise CashFlowProblem("invalid", "A vendor is marked recurring or one-time.")
    with profile.change() as connection:
        if decision is None:
            connection.execute(
                "DELETE FROM vendor_repeats WHERE vendor_key = ?", (vendor_key(vendor),)
            )
            return
        connection.execute(
            "INSERT INTO vendor_repeats (vendor_key, vendor, decision, set_on) VALUES (?, ?, ?, ?)"
            " ON CONFLICT (vendor_key) DO UPDATE SET vendor = excluded.vendor,"
            " decision = excluded.decision, set_on = excluded.set_on",
            (vendor_key(vendor), vendor, decision, today.isoformat()),
        )
