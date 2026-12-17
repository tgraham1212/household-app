"""Importing a bank's file into the open profile, listing the imports and removing one
(docs/statement-import.md; requirements 10.18 to 10.26 and 9.4).

An import and a removal each change the profile in one block, after a safety copy. The
answer shapes are design Decision 7 of change statement-import, the same as `History` and
`ImportResult` in ui/src/api/client.ts.
"""

from __future__ import annotations

from datetime import date

from household.calculations import categories, imported
from household.calculations.imported import OwnAccount
from household.calculations.net_worth_history import Account, bank_balance
from household.cashflow.records import read_choices
from household.imports import NOTHING_NEW, ImportProblem, no_match, ofx
from household.profiles import ProfileStore
from household.protection.opened import OpenProfile

# The history view's scale reaches back at least this many months from this month (10.25).
SCALE_MONTHS = 24
# The kinds of account the History view lists: the ones a file can be imported into.
LISTED = ("checking", "savings", "credit_card")


def _month(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def _months_before(day: date, months: int) -> str:
    index = day.year * 12 + (day.month - 1) - months
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def history(profile: OpenProfile, today: date) -> dict:
    """GET /api/accounts/history: each bank and card account with the days it holds from
    Plaid, its imports, and the day its history begins (10.24, 10.25)."""
    with profile.read() as connection:
        accounts = connection.execute(
            "SELECT accounts.id, accounts.name, accounts.kind, accounts.mask,"
            " COALESCE(connections.institution, accounts.institution, '') AS institution"
            " FROM accounts LEFT JOIN connections ON connections.id = accounts.connection_id"
            " WHERE accounts.kind IN (?, ?, ?) ORDER BY accounts.id",
            LISTED,
        ).fetchall()
        listed = []
        for account in accounts:
            plaid = connection.execute(
                "SELECT MIN(posted_on), MAX(posted_on) FROM transactions"
                " WHERE account_id = ? AND import_id IS NULL AND pending = 0",
                (account["id"],),
            ).fetchone()
            begins = connection.execute(
                "SELECT MIN(posted_on) FROM transactions WHERE account_id = ?", (account["id"],)
            ).fetchone()[0]
            imports = connection.execute(
                "SELECT id, first_day, last_day, transactions, imported_on FROM imports"
                " WHERE account_id = ? ORDER BY first_day, id",
                (account["id"],),
            ).fetchall()
            listed.append(
                {
                    "id": account["id"],
                    "name": account["name"],
                    "institution": account["institution"],
                    "mask": account["mask"] or "",
                    "kind": account["kind"],
                    "plaid_from": plaid[0],
                    "plaid_to": plaid[1],
                    "imports": [dict(row) for row in imports],
                    "begins_on": begins,
                }
            )
    earliest = min((a["begins_on"][:7] for a in listed if a["begins_on"]), default=None)
    reach = _months_before(today, SCALE_MONTHS)
    return {
        "from_month": min(earliest, reach) if earliest else reach,
        "to_month": _month(today),
        "accounts": listed,
    }


def _worked_balance(connection, account_id: int, kind: str, day: date) -> int | None:
    """The balance the app works out for the account at the end of `day` (Calc 17), or
    None when it can only hold a figure there rather than work it out."""
    balances = {
        row["on_date"]: row["current_minor"]
        for row in connection.execute(
            "SELECT on_date, current_minor FROM balances"
            " WHERE account_id = ? AND current_minor IS NOT NULL",
            (account_id,),
        )
    }
    posted = [
        (row["posted_on"], row["amount_minor"])
        for row in connection.execute(
            "SELECT posted_on, amount_minor FROM transactions"
            " WHERE account_id = ? AND pending = 0 AND amount_minor IS NOT NULL",
            (account_id,),
        )
    ]
    part = bank_balance(Account(account_id, "", kind, balances, posted), day.isoformat())
    return None if part.held else part.minor


def _sorted_counts(connection, import_id: int) -> tuple[int, int]:
    """How many of an import's transactions took their vendor's usual category, and how
    many are still to sort (Calc 5)."""
    choices = read_choices(connection)
    usual = to_sort = 0
    for row in connection.execute("SELECT * FROM transactions WHERE import_id = ?", (import_id,)):
        found = categories.sort(row, choices)
        if found.source == categories.USUAL:
            usual += 1
        elif found.category is None:
            to_sort += 1
    return usual, to_sort


def import_file(
    profile: OpenProfile, data: bytes, today: date, profiles: ProfileStore
) -> dict:
    """POST /api/accounts/history/imports: add what the file's bytes hold, in one block,
    after a safety copy (design Decision 4's seven steps)."""
    statement = ofx.read(data)  # 1. read the file
    with profile.change() as connection:
        own = [
            OwnAccount(row["id"], row["name"], row["kind"], row["mask"])
            for row in connection.execute("SELECT id, name, kind, mask FROM accounts")
        ]
        # 2. match the accounts
        matches = imported.match(statement.accounts, own)
        if not matches.matched:
            raise ImportProblem("invalid", no_match(_distinct(a.last4 for a in statement.accounts)))
        # 3. work out what each adds
        plans = []
        for file_account, account in matches.matched:
            stored = connection.execute(
                "SELECT posted_on, import_id, pending, source_id FROM transactions"
                " WHERE account_id = ?",
                (account.id,),
            ).fetchall()
            added = imported.to_add(
                file_account.entries,
                imported.plaid_begins(stored),
                {row["source_id"] for row in stored if row["source_id"]},
            )
            plans.append((file_account, account, added))
        # 4. refuse, changing nothing, when there is nothing to add and nothing was a repeat
        if not any(added.entries or added.repeats for _, _, added in plans):
            raise ImportProblem("invalid", NOTHING_NEW)
        # 5. the safety copy, before the first write. If it cannot be made, this block is
        # undone and nothing changes (requirement 9.4).
        profiles.before_bulk_rewrite(profile.name)
        # 6 and 7. store each account's import, then check the file's balance against the
        # app's own, now that the rows are in
        results = []
        for file_account, account, added in plans:
            results.append(_store(connection, file_account, account, added, today))
    return {
        "accounts": results,
        "skipped": [
            {"mask": file_account.last4, "reason": why, "matches": count}
            for file_account, why, count in matches.skipped
        ],
    }


def _distinct(values) -> list[str]:
    return list(dict.fromkeys(values))


def _store(connection, file_account, account: OwnAccount, added, today: date) -> dict:
    first = last = import_id = None
    if added.entries:
        first = added.entries[0].posted_on.isoformat()
        last = added.entries[-1].posted_on.isoformat()
        import_id = connection.execute(
            "INSERT INTO imports (account_id, first_day, last_day, transactions, imported_on)"
            " VALUES (?, ?, ?, ?, ?)",
            (account.id, first, last, len(added.entries), today.isoformat()),
        ).lastrowid
        connection.executemany(
            "INSERT INTO transactions (account_id, posted_on, description, amount_minor,"
            " currency, source_id, pending, purchased_on, import_id)"
            " VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)",
            [
                (
                    account.id,
                    entry.posted_on.isoformat(),
                    entry.description,
                    entry.amount_minor,
                    file_account.currency,
                    imported.source_id(entry),
                    entry.purchased_on.isoformat() if entry.purchased_on else None,
                    import_id,
                )
                for entry in added.entries
            ],
        )
    on = file_account.balance_on if file_account.balance_minor is not None else None
    worked = None
    if on is not None:
        worked = _worked_balance(connection, account.id, account.kind, on)
    check = imported.balance_check(file_account.balance_minor, account.kind, worked)
    usual = to_sort = 0
    if import_id is not None:
        usual, to_sort = _sorted_counts(connection, import_id)
        if on is not None:
            # The file's balance is kept in the app's sign: a card's is what is owed.
            file_minor = file_account.balance_minor
            if account.kind in imported.CARD_KINDS:
                file_minor = -file_minor
            connection.execute(
                "UPDATE imports SET balance_on = ?, file_minor = ?, worked_minor = ?"
                " WHERE id = ?",
                (on.isoformat(), file_minor, worked, import_id),
            )
    return {
        "account_id": account.id,
        "name": account.name,
        "mask": file_account.last4,
        "added": len(added.entries),
        "repeats": added.repeats,
        "unreadable": added.unreadable,
        "usual_category": usual,
        "to_sort": to_sort,
        "first_day": first,
        "last_day": last,
        "balance": {
            "state": check.state,
            "off_minor": check.off_minor,
            "on": on.isoformat() if on is not None else None,
        },
    }


def remove(profile: OpenProfile, import_id: int, profiles: ProfileStore) -> None:
    """DELETE /api/accounts/history/imports/{id}: take back an import's transactions, with
    the owner's category changes on them, after a safety copy (10.24)."""
    with profile.change() as connection:
        found = connection.execute("SELECT id FROM imports WHERE id = ?", (import_id,)).fetchone()
        if found is None:
            raise ImportProblem("missing", "There is no such import.")
        profiles.before_bulk_rewrite(profile.name)
        connection.execute("DELETE FROM transactions WHERE import_id = ?", (import_id,))
        connection.execute("DELETE FROM imports WHERE id = ?", (import_id,))
