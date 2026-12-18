"""What the Overview, Cash flow and Settings › Categories views are given (docs/cash-flow.md).

Each view reads the open profile once and hands the rows to the calculations in
`household.calculations` (Calcs 4 to 9). Nothing here changes the profile. Amounts leave as
whole minor units with a currency, or as nothing when there is no figure.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction

from household.calculations import (
    cash_flow,
    categories,
    net_worth,
    net_worth_history,
    periods,
    recurring,
)
from household.calculations.categories import Category, Choices
from household.calculations.vendors import vendor_key
from household.cashflow import recurring_ahead
from household.cashflow.records import CashFlowProblem, read_choices
from household.connections.views import money
from household.investments import views as investment_views
from household.projections import settings as projection_settings
from household.protection.opened import OpenProfile

CURRENCY = "USD"
GRID_MONTHS = 12
LATEST = 10  # transactions on the Overview
SHOW = ("all", "to_sort", "recurring", "one_time")
# The Register's columns, each of which sorts the list (requirements 11.41, 11.42), and
# the longest search taken (design Decision 1).
SORTS = ("date", "account", "description", "category", "amount")
ORDERS = ("asc", "desc")
LONGEST_SEARCH = 100
PAGE = 100
LATEST_OTHER = 8  # a vendor's other visits beside the Register
_FROM = {
    categories.OWNER: "you",
    categories.VENDOR_RULE: "rule",
    categories.BANK_LABEL: "bank",
    categories.USUAL: "usual",
    categories.TO_SORT: "none",
}


def _money(minor: int | None) -> dict | None:
    return money(minor, CURRENCY)


@dataclass
class _Profile:
    """Everything a view needs, read once."""

    choices: Choices
    rows: list  # every transaction, as read
    entries: list[cash_flow.Entry]
    sorted_by_id: dict[int, categories.Sorted]
    accounts: dict[int, dict]
    balances: list
    decisions: dict[str, str]
    history_from: date | None


def _read(profile: OpenProfile) -> _Profile:
    with profile.read() as connection:
        choices = read_choices(connection)
        rows = connection.execute(
            "SELECT * FROM transactions ORDER BY posted_on DESC, id DESC"
        ).fetchall()
        accounts = {
            row["id"]: dict(row)
            for row in connection.execute("SELECT id, name, kind, currency FROM accounts")
        }
        balances = connection.execute(
            "SELECT account_id, on_date, current_minor FROM balances"
        ).fetchall()
        decisions = dict(connection.execute("SELECT vendor_key, decision FROM vendor_repeats"))
    begins = min((row["posted_on"] for row in rows), default=None)
    return _Profile(
        choices=choices,
        rows=rows,
        entries=cash_flow.entries(rows, choices),
        sorted_by_id={row["id"]: categories.sort(row, choices) for row in rows},
        accounts=accounts,
        balances=balances,
        decisions=decisions,
        history_from=date.fromisoformat(begins) if begins else None,
    )


def _visits(held: _Profile) -> list[recurring.Visit]:
    """Posted transactions with an amount, for Calc 6."""
    return [
        recurring.Visit(
            row["id"],
            held.sorted_by_id[row["id"]].vendor,
            date.fromisoformat(row["posted_on"]),
            row["amount_minor"],
        )
        for row in held.rows
        if not row["pending"] and row["amount_minor"] is not None
    ]


def _category(category: Category | None) -> dict | None:
    if category is None:
        return None
    return {
        "id": category.id,
        "name": category.name,
        "group_id": category.group_id,
        "group": category.group,
        "counts_as": category.counts_as,
    }


def _spending_groups(choices: Choices) -> list[tuple[int, str, list[Category]]]:
    """The spending groups in the owner's order, each with its categories in order."""
    groups: dict[int, tuple[int, str, list[Category]]] = {}
    for category in choices.categories.values():
        if category.counts_as == "spending":
            groups.setdefault(category.group_id, (category.group_position, category.group, []))
            groups[category.group_id][2].append(category)
    found = []
    for group_id, (_, name, members) in sorted(groups.items(), key=lambda g: g[1][0]):
        found.append((group_id, name, sorted(members, key=lambda c: c.position)))
    return found


def _months(today: date, count: int = GRID_MONTHS) -> list[date]:
    return [periods.month_start(today, back) for back in range(count - 1, -1, -1)]


def _month_key(month: date) -> str:
    return month.strftime("%Y-%m")


def _row_of(months: list[date], amounts: dict[date, int]) -> dict:
    return {
        "months": [_money(amounts.get(month, 0)) for month in months],
        "total": _money(sum(amounts.get(month, 0) for month in months)),
    }


def _usual(held: _Profile, today: date) -> tuple[dict[int | None, int], int]:
    return cash_flow.usual_months(held.entries, held.history_from, today)


def _sum_usual(usual: dict[int | None, int], members: list[Category]) -> int | None:
    found = [usual.get(c.id, 0) for c in members]
    return sum(found) if usual else None


def _transaction(held: _Profile, row, repeats: dict[int, str]) -> dict:
    sorted_ = held.sorted_by_id[row["id"]]
    account = held.accounts.get(row["account_id"], {})
    return {
        "id": row["id"],
        "account_id": row["account_id"],
        "account": account.get("name"),
        "posted_on": row["posted_on"],
        "description": row["description"],
        "merchant": row["merchant"],
        "vendor": sorted_.vendor,
        "bank_label": sorted_.bank_label,
        "category": _category(sorted_.category),
        "category_from": _FROM[sorted_.source],
        "repeats": repeats.get(row["id"]),
        "pending": bool(row["pending"]),
        "amount": money(row["amount_minor"], row["currency"]),
    }


def _repeats(held: _Profile, today: date) -> dict[int, str]:
    """The rhythm of each transaction that belongs to a recurring item, ended ones too."""
    found = recurring.find(_visits(held), held.decisions, today, keep_ended=True)
    return {tid: item.rhythm for item in found.recurring for tid in item.transaction_ids}


# -- the register ------------------------------------------------------------------------


def transactions(
    profile: OpenProfile,
    account_id: int | None,
    page: int,
    show: str,
    today: date,
    vendor: str | None = None,
    direction: str | None = None,
    q: str | None = None,
    categories: str | None = None,
    sort: str = "date",
    order: str | None = None,
) -> dict:
    """One page of transactions, newest first, with each one's category and whether it
    repeats, filtered by `show` (requirement 11.21) and, given a vendor's key, to that
    vendor (requirement 11.36). Given a direction too ("in" or "out"), only the vendor's
    transactions that way are listed, the same ones its vendor panel counts (11.35).
    Then searched by `q`, narrowed to `categories` (ids, comma separated) and sorted by
    `sort` and `order` (requirements 11.40 to 11.42, design Decisions 1 to 3)."""
    if show not in SHOW:
        raise CashFlowProblem("invalid", f"Show is one of {', '.join(SHOW)}.")
    if direction not in (None, "in", "out"):
        raise CashFlowProblem("invalid", "Direction is in or out.")
    _check_narrowing(q, categories, sort, order)
    held = _read(profile)
    account = None
    if account_id is not None:
        if account_id not in held.accounts:
            raise CashFlowProblem("missing", "There is no such account.")
        account = held.accounts[account_id]
    mine = [row for row in held.rows if account_id is None or row["account_id"] == account_id]
    named = None
    if vendor:
        mine = [row for row in mine if vendor_key(held.sorted_by_id[row["id"]].vendor) == vendor]
        if direction is not None:
            # Out is an amount below 0, as in `vendor_history`; in is the rest.
            mine = [
                row
                for row in mine
                if row["amount_minor"] is not None
                and (row["amount_minor"] < 0) == (direction == "out")
            ]
        named = mine[0] if mine else None
    repeats = _repeats(held, today)
    to_sort = [row for row in mine if held.sorted_by_id[row["id"]].category is None]
    chosen = {
        "all": mine,
        "to_sort": to_sort,
        "recurring": [row for row in mine if row["id"] in repeats],
        "one_time": [row for row in mine if row["id"] not in repeats],
    }[show]
    held_before = len(chosen)
    matched = _narrow(held, chosen, q, categories)
    matched = _ordered(held, matched, sort, order)
    pages = max(1, -(-len(matched) // PAGE))
    page = min(max(1, page), pages)
    listed = matched[(page - 1) * PAGE : page * PAGE]
    return {
        "account": account,
        "transactions": [_transaction(held, row, repeats) for row in listed],
        "total": len(matched),
        # How many the account, Show and vendor hold before the search and categories (11.43).
        "of": held_before,
        "to_sort": len(to_sort),
        "page": page,
        "pages": pages,
        "show": show,
        "history_begins_on": min((row["posted_on"] for row in mine), default=None),
        # The vendor the list is narrowed to, by its name (its key when none match), or None.
        "vendor": (held.sorted_by_id[named["id"]].vendor if named else vendor) if vendor else None,
    }


def _check_narrowing(q: str | None, categories: str | None, sort: str, order: str | None) -> None:
    """Refuse a search, categories, sort or order the Register does not take."""
    if q is not None and len(q) > LONGEST_SEARCH:
        raise CashFlowProblem("invalid", f"A search is at most {LONGEST_SEARCH} characters.")
    if categories is not None and not all(part.isdigit() for part in categories.split(",")):
        raise CashFlowProblem("invalid", "Categories are category ids, separated by commas.")
    if sort not in SORTS:
        raise CashFlowProblem("invalid", f"Sort is one of {', '.join(SORTS)}.")
    if order not in (None, *ORDERS):
        raise CashFlowProblem("invalid", "Order is asc or desc.")


def _typed_amount(word: str) -> tuple[int, int] | None:
    """The lowest and highest amount, in whole minor units and with the sign ignored, that a
    typed word as a number names: `48.33` only 4833, `48` from 4800 to 4899. None when the
    word is not a number (design Decision 2)."""
    text = word.lstrip("+-").lstrip("$").lstrip("+-")
    if not re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{1,2})?|\d+(\.\d{1,2})?", text):
        return None
    whole, _, cents = text.replace(",", "").partition(".")
    if cents:
        exact = int(whole) * 100 + int(cents.ljust(2, "0"))
        return exact, exact
    return int(whole) * 100, int(whole) * 100 + 99


def _narrow(held: _Profile, rows: list, q: str | None, categories: str | None) -> list:
    """The rows whose text holds every typed word, or whose amount is a typed number
    (requirement 11.40), then only those in the chosen categories (11.41)."""
    words = (q or "").casefold().split()
    if words:
        found = []
        for row in rows:
            text = " ".join(
                (
                    row["description"] or "",
                    row["merchant"] or "",
                    held.sorted_by_id[row["id"]].vendor,
                )
            ).casefold()
            amount = None if row["amount_minor"] is None else abs(row["amount_minor"])
            for word in words:
                named = _typed_amount(word)
                if word in text or (
                    named is not None and amount is not None and named[0] <= amount <= named[1]
                ):
                    continue
                break
            else:
                found.append(row)
        rows = found
    if categories:
        wanted = {int(part) for part in categories.split(",")}
        unknown = wanted - set(held.choices.categories)
        if unknown:
            raise CashFlowProblem("invalid", "That is not one of the categories.")
        rows = [
            row
            for row in rows
            if (category := held.sorted_by_id[row["id"]].category) is not None
            and category.id in wanted
        ]
    return rows


def _ordered(held: _Profile, rows: list, sort: str, order: str | None) -> list:
    """The rows by one column (requirements 11.41, 11.42). `rows` come newest first, and
    the sort keeps equal values that way whichever way the column runs. A row with no
    amount, or no category, is listed last."""
    backwards = (order or ("desc" if sort == "date" else "asc")) == "desc"
    if sort == "date":
        # The posted day, then the id, so that ties keep a fixed order.
        return sorted(rows, key=lambda row: (row["posted_on"], row["id"]), reverse=backwards)
    if sort in ("amount", "category"):
        if sort == "amount":

            def key(row):
                return row["amount_minor"]

            blank = [row for row in rows if row["amount_minor"] is None]
        else:

            def key(row):
                category = held.sorted_by_id[row["id"]].category
                return (category.group_position, category.position, category.id)

            blank = [row for row in rows if held.sorted_by_id[row["id"]].category is None]
        blank_ids = {row["id"] for row in blank}
        rest = [row for row in rows if row["id"] not in blank_ids]
        return sorted(rest, key=key, reverse=backwards) + blank

    def by_name(row):
        if sort == "account":
            return (held.accounts.get(row["account_id"], {}).get("name") or "").casefold()
        return held.sorted_by_id[row["id"]].vendor.casefold()

    return sorted(rows, key=by_name, reverse=backwards)


def vendor_history(profile: OpenProfile, transaction_id: int, today: date) -> dict:
    """The chosen transaction's vendor, in the same direction: its visits, usual amount,
    rhythm, 12 months and latest other visits (requirement 11.35, Calc 4)."""
    held = _read(profile)
    if transaction_id not in held.sorted_by_id:
        raise CashFlowProblem("missing", "There is no such transaction.")
    chosen = next(row for row in held.rows if row["id"] == transaction_id)
    name = held.sorted_by_id[transaction_id].vendor
    key = vendor_key(name)
    out = (chosen["amount_minor"] or 0) < 0
    same = [
        row
        for row in held.rows  # newest first
        if row["amount_minor"] is not None
        and (row["amount_minor"] < 0) == out
        and vendor_key(held.sorted_by_id[row["id"]].vendor) == key
    ]
    amounts = sorted(abs(row["amount_minor"]) for row in same)
    middle = len(amounts) // 2
    if not amounts:
        usual = 0
    elif len(amounts) % 2:
        usual = amounts[middle]
    else:
        usual = round(Fraction(amounts[middle - 1] + amounts[middle], 2))
    direction = "out" if out else "in"
    found = recurring.find(_visits(held), held.decisions, today, keep_ended=True)
    rhythm = next(
        (
            item.rhythm
            for item in found.recurring
            if item.direction == direction and vendor_key(item.vendor) == key
        ),
        None,
    )
    by_month: dict[str, int] = defaultdict(int)
    for row in same:
        by_month[row["posted_on"][:7]] += abs(row["amount_minor"])
    months = [_month_key(month) for month in _months(today)]
    repeats = _repeats(held, today)
    return {
        "vendor": name,
        "key": key,
        "direction": direction,
        "count": len(same),
        "first_on": same[-1]["posted_on"] if same else None,
        "usual": _money(usual),
        "rhythm": rhythm,
        "months": [{"month": month, "total": _money(by_month.get(month, 0))} for month in months],
        "total": _money(sum(by_month.get(month, 0) for month in months)),
        "latest": [
            _transaction(held, row, repeats)
            for row in [r for r in same if r["id"] != transaction_id][:LATEST_OTHER]
        ],
    }


# -- year grid, calendar, by category, income --------------------------------------------


def year_grid(profile: OpenProfile, today: date) -> dict:
    """Spending of each spending group and its categories in each of 12 months
    (requirement 11.15)."""
    held = _read(profile)
    months = _months(today)
    by_category = cash_flow.spending_by_category_and_month(held.entries, months)
    usual, rests_on = _usual(held, today)
    groups = []
    for group_id, name, members in _spending_groups(held.choices):
        group_amounts: dict[date, int] = defaultdict(int)
        rows = []
        for category in members:
            amounts = by_category.get(category.id, {})
            for month, amount in amounts.items():
                group_amounts[month] += amount
            rows.append(
                {
                    "id": category.id,
                    "name": category.name,
                    "usual": _money(usual.get(category.id, 0) if usual else None),
                    **_row_of(months, amounts),
                }
            )
        groups.append(
            {
                "id": group_id,
                "name": name,
                "usual": _money(_sum_usual(usual, members)),
                **_row_of(months, group_amounts),
                "categories": rows,
            }
        )
    unsorted = by_category.get(None, {})
    total = {m: sum(by_category[c].get(m, 0) for c in by_category) for m in months}
    return {
        "months": [_month_key(month) for month in months],
        "so_far": _month_key(months[-1]),
        "groups": groups,
        "to_sort": _row_of(months, unsorted),
        "total": _row_of(months, total),
        "usual_rests_on": rests_on,
        "income": _income_sources(held, months),
    }


def calendar(profile: OpenProfile, month: str | None, today: date) -> dict:
    """One month's spending on each day (requirement 11.16)."""
    try:
        first = date.fromisoformat(f"{month}-01") if month else periods.month_start(today)
    except ValueError:
        raise CashFlowProblem("invalid", "A month is written YYYY-MM.") from None
    held = _read(profile)
    days = cash_flow.spending_by_day(held.entries, first)
    by_group = cash_flow.spending_by_day_and_group(held.entries, first)
    earned = cash_flow.income_by_day(held.entries, first)
    groups = _spending_groups(held.choices)
    in_this_month = first == periods.month_start(today)
    # The bills still to come: recurring items that count as spending, next due after today
    # in this month (requirement 11.30), the same ones "still to come" adds up.
    ahead = _month_ahead(held, today) if in_this_month else None
    due: dict[date, int] = defaultdict(int)
    for coming in ahead.coming if ahead else []:
        if coming.counts_as == "spending":
            due[coming.item.next_on] += 1
    usual, rests_on = _usual(held, today)
    usual_month = sum(usual.values()) if usual else None
    entry_of = {e.id: e for e in held.entries}
    repeats = _repeats(held, today)
    month_rows = [
        row
        for row in held.rows
        if row["id"] in entry_of and row["posted_on"][:7] == _month_key(first)
    ]
    before, after = periods.month_start(first, 1), periods.month_start(first, -1)
    # No stepping past the month of today, nor to a month wholly before the history.
    begins = held.history_from
    has_before = begins is None or first > periods.month_start(begins)
    last = after - timedelta(days=1)
    return {
        "month": _month_key(first),
        "today": today.isoformat(),
        "days": [
            {
                "on": on.isoformat(),
                "spent": _money(amount),
                "groups": [
                    {"group_id": group_id, "spent": _money(by_group[on][group_id])}
                    for group_id, _, _ in groups
                    if by_group[on].get(group_id)
                ],
                "to_sort": _money(by_group[on].get(None, 0)),
                "income": _money(earned[on]),
                "due": due.get(on, 0),
            }
            for on, amount in days.items()
        ],
        "total": _money(sum(days.values())),
        "before": _month_key(before) if has_before else None,
        "after": _month_key(after) if after <= today else None,
        "history_begins_on": held.history_from.isoformat() if held.history_from else None,
        "transactions": [
            {
                **_transaction(held, row, repeats),
                "counts_as": entry_of[row["id"]].counts_as,
                "group_id": entry_of[row["id"]].category.group_id
                if entry_of[row["id"]].category
                else None,
            }
            for row in month_rows
        ],
        "groups": [{"id": group_id, "name": name} for group_id, name, _ in groups],
        "usual_month": _money(usual_month),
        "usual_rests_on": rests_on,
        "usual_to_day": (
            [_money(a) for a in cash_flow.usual_to_day(usual_month, len(days))]
            if usual_month is not None
            else None
        ),
        "through": min(today, last).isoformat(),
        "still_to_come": _money(ahead.spend_to_come_minor) if ahead else None,
    }


def by_category(
    profile: OpenProfile, today: date, group_id: int | None, category_id: int | None
) -> dict:
    """One group's or category's 12 months against its usual month, and its transactions
    newest first (requirement 11.17)."""
    held = _read(profile)
    if (group_id is None) == (category_id is None):
        raise CashFlowProblem("invalid", "Choose a group or a category.")
    if category_id is not None:
        if category_id not in held.choices.categories:
            raise CashFlowProblem("missing", "There is no such category.")
        members = [held.choices.categories[category_id]]
        name = members[0].name
    else:
        members = sorted(
            (c for c in held.choices.categories.values() if c.group_id == group_id),
            key=lambda c: c.position,
        )
        if not members:
            raise CashFlowProblem("missing", "There is no such group.")
        name = members[0].group
    months = _months(today)
    by_month = cash_flow.spending_by_category_and_month(held.entries, months)
    usual, rests_on = _usual(held, today)
    ids = {c.id for c in members}
    totals: dict[date, int] = defaultdict(int)
    for category in members:
        for month, amount in by_month.get(category.id, {}).items():
            totals[month] += amount
    start = months[0]
    listed = [
        row
        for row in held.rows
        if held.sorted_by_id[row["id"]].category
        and held.sorted_by_id[row["id"]].category.id in ids
        and row["posted_on"] >= start.isoformat()
    ]
    repeats = _repeats(held, today)
    return {
        "name": name,
        "group_id": members[0].group_id,
        "category_id": category_id,
        "counts_as": members[0].counts_as,
        "months": [_month_key(month) for month in months],
        "spent": _row_of(months, totals),
        "usual": _money(_sum_usual(usual, members)),
        "usual_rests_on": rests_on,
        "categories": [
            {"id": c.id, "name": c.name, **_row_of(months, by_month.get(c.id, {}))} for c in members
        ]
        if category_id is None
        else [],
        "transactions": [_transaction(held, row, repeats) for row in listed],
    }


def _deposit_rows(held: _Profile, months: list[date]) -> list:
    """The rows of every income transaction in the months given, newest first."""
    earned = {e.id for e in held.entries if e.counts_as == "income" and e.on >= months[0]}
    return [row for row in held.rows if row["id"] in earned]


def _income_sources(held: _Profile, months: list[date]) -> dict:
    """Income from each source in each month given, and the latest month's deposits, as the
    Year grid and By category's Income both show them (requirements 11.15 and 11.19)."""
    sources = cash_flow.income_by_source(held.entries, months)
    listed = sorted(
        ({"source": name, **_row_of(months, amounts)} for name, amounts in sources.items()),
        key=lambda s: (-s["total"]["minor"], s["source"].casefold()),
    )
    earned = {e.id for e in held.entries if e.counts_as == "income" and e.on >= months[0]}
    latest = max(
        (periods.month_start(e.on) for e in held.entries if e.id in earned), default=None
    )
    latest_deposits = [
        _transaction(held, row, {})
        for row in _deposit_rows(held, months)
        if latest and row["posted_on"] >= latest.isoformat()
    ]
    total = {m: sum(s.get(m, 0) for s in sources.values()) for m in months}
    return {
        "sources": listed,
        "total": _row_of(months, total),
        "latest_month": _month_key(latest) if latest else None,
        "latest_deposits": latest_deposits,
    }


def income(profile: OpenProfile, today: date) -> dict:
    """Income from each source in each of 12 months, against a usual month, with the
    deposits (requirement 11.19)."""
    held = _read(profile)
    months = _months(today)
    found = _income_sources(held, months)
    usual, rests_on = cash_flow.usual_income_month(held.entries, held.history_from, today)
    return {
        "months": [_month_key(month) for month in months],
        **found,
        "deposits": [_transaction(held, row, {}) for row in _deposit_rows(held, months)],
        "usual_month": _money(usual),
        "usual_rests_on": rests_on,
    }


# -- recurring ------------------------------------------------------------------------


def _item(held: _Profile, item: recurring.Item, today: date | None = None) -> dict:
    newest = held.sorted_by_id[item.transaction_ids[-1]]
    category = newest.category
    counts = categories.counts_as(newest, -1 if item.direction == "out" else 1)
    row = next(r for r in held.rows if r["id"] == item.transaction_ids[-1])
    return {
        "vendor": item.vendor,
        "direction": item.direction,
        "rhythm": item.rhythm,
        "category": _category(category),
        "counts_as": counts,
        "account": held.accounts.get(row["account_id"], {}).get("name"),
        "amount": _money(item.amount_minor),
        "approximate": item.approximate,
        "low": _money(item.low_minor),
        "high": _money(item.high_minor),
        "last_on": item.last_on.isoformat(),
        "next_on": item.next_on.isoformat() if item.next_on else None,
        # The days after today it is due, to the end of the 12th month (requirement 11.33).
        "due": [d.isoformat() for d in recurring_ahead.due(item, today)] if today else [],
        "visits": item.visits,
        "a_year": _money(item.per_year_minor) if counts != "not_counted" else None,
        "decided_by_owner": item.decided_by_owner,
    }


def _recurring_found(held: _Profile, today: date) -> recurring.Found:
    return recurring.find(_visits(held), held.decisions, today)


def _month_ahead(held: _Profile, today: date) -> cash_flow.MonthAhead:
    """What is still to come this month (Calc 8), for the Overview and the Calendar."""
    coming = [
        cash_flow.Coming(
            item,
            categories.counts_as(
                held.sorted_by_id[item.transaction_ids[-1]],
                -1 if item.direction == "out" else 1,
            ),
            held.sorted_by_id[item.transaction_ids[-1]].category,
        )
        for item in _recurring_found(held, today).recurring
    ]
    return cash_flow.month_ahead(held.entries, coming, today)


def recurring_view(profile: OpenProfile, today: date) -> dict:
    """Recurring items by rhythm, the recurring money in and out a month, and the vendors to
    sort (requirement 11.20)."""
    held = _read(profile)
    found = _recurring_found(held, today)
    items = [_item(held, item, today) for item in found.recurring]
    a_month = {"in": Fraction(0), "out": Fraction(0)}
    for item, shown in zip(found.recurring, items, strict=True):
        if shown["counts_as"] != "not_counted":
            sign = 1 if (item.direction == "out") == (shown["counts_as"] == "spending") else -1
            key = "out" if shown["counts_as"] == "spending" else "in"
            a_month[key] += sign * Fraction(item.per_year_minor, 12)
    groups = [
        {"rhythm": rhythm, "items": [i for i in items if i["rhythm"] == rhythm]}
        for rhythm in recurring.RHYTHMS
        if any(i["rhythm"] == rhythm for i in items)
    ]
    rows = [
        recurring_ahead.Row(item, shown["counts_as"])
        for item, shown in zip(found.recurring, items, strict=True)
    ]
    soon = recurring_ahead.due_soon(rows, today)
    return {
        "in_a_month": _money(round(a_month["in"])),
        "out_a_month": _money(round(a_month["out"])),
        "groups": groups,
        "to_sort": [_item(held, item, today) for item in found.to_sort],
        # How many recurring items count as spending (requirement 11.32).
        "bills": recurring_ahead.count_bills(rows),
        # The bills due on the 30 days after today: their sum, count and last day.
        "due_soon": {
            "amount": _money(soon["amount_minor"]),
            "count": soon["count"],
            "through": soon["through"].isoformat(),
        },
        # The 12 calendar months from this one, each with the bills due after today
        # (requirement 11.34).
        "months_ahead": [
            {"month": m["month"], "bills": _money(m["bills_minor"])}
            for m in recurring_ahead.months_ahead(rows, today)
        ],
    }


# -- the overview -----------------------------------------------------------------------


def overview(profile: OpenProfile, period: str, today: date) -> dict:
    """The chosen period at a glance (requirements 11.23 to 11.27)."""
    period = period.upper()
    if period not in periods.PERIODS:
        raise CashFlowProblem("invalid", f"A period is one of {', '.join(periods.PERIODS)}.")
    held = _read(profile)
    start = periods.period_start(period, today)
    to_sort = [row for row in held.rows if held.sorted_by_id[row["id"]].category is None]
    accounts = list(held.accounts.values())
    # Net worth over time is Calc 17, the same as Assets › Net worth's (design Decision 7);
    # today's figure is Calc 9, with each property's value today.
    histories = investment_views.histories(profile, today)
    with profile.read() as connection:
        worked, homes = net_worth_history.load(connection, histories)
    owned = [
        {"name": home.name, "value_minor": home.today_minor, "currency": CURRENCY} for home in homes
    ]
    worth = net_worth.net_worth(accounts, held.balances, today, properties=owned)
    days = [(start - timedelta(days=1)).isoformat()]
    days += [
        min(periods.month_start(month, -1) - timedelta(days=1), today).isoformat()
        for month in _months(today)
    ]
    before, *series = net_worth_history.month_ends(worked, homes, days)
    spent = cash_flow.spent(held.entries, start, today)
    earned = cash_flow.earned(held.entries, start, today)
    usual, rests_on = _usual(held, today)

    groups = []
    for group_id, name, members in _spending_groups(held.choices):
        ids = {c.id for c in members}
        group_spent = sum(
            e.spent_minor
            for e in held.entries
            if e.category and e.category.id in ids and start <= e.on <= today
        )
        group_usual = (
            sum(periods.usual_for_period(usual.get(c.id, 0), period, today) for c in members)
            if usual
            else None
        )
        groups.append(
            {
                "id": group_id,
                "name": name,
                "spent": _money(group_spent),
                "usual": _money(group_usual),
            }
        )
    unsorted = sum(
        e.spent_minor for e in held.entries if e.category is None and start <= e.on <= today
    )
    usual_month_total = sum(usual.values()) if usual else None
    usual_period = sum(g["usual"]["minor"] for g in groups) if usual else None
    found = {
        "period": period,
        "starts_on": start.isoformat(),
        "today": today.isoformat(),
        "net_worth": _money(worth.total_minor),
        "net_worth_left_out": worth.left_out,
        "net_worth_change": _money(worth.total_minor - before.total_minor),
        "net_worth_by_month": [
            {
                "month": _month_key(periods.month_start(date.fromisoformat(point.day))),
                "net_worth": _money(point.total_minor),
            }
            for point in series
        ],
        "spent": _money(spent),
        "income": _money(earned),
        "saved": _money(earned - spent),
        "usual_month": _money(usual_month_total),
        "usual_period": _money(usual_period),
        "spent_against_usual": _money(spent - usual_period if usual_period is not None else None),
        "usual_rests_on": rests_on,
        "groups": groups,
        "to_sort_spent": _money(unsorted),
        "latest": [_transaction(held, row, {}) for row in held.rows[:LATEST]],
        # Still to sort, by the Register's rule (requirement 11.39): how many, and the newest.
        "to_sort_count": len(to_sort),
        "latest_to_sort": [_transaction(held, row, {}) for row in to_sort[:LATEST]],
    }
    if period == "MTD":
        ahead = _month_ahead(held, today)
        found["coming_up"] = [
            {**_item(held, c.item), "next_on": c.item.next_on.isoformat()} for c in ahead.coming
        ]
        found["still_to_come"] = _money(ahead.spend_to_come_minor)
        found["income_to_come"] = _money(ahead.income_to_come_minor)
        found["left_at_month_end"] = _money(ahead.left_at_month_end_minor)
    else:
        months = periods.months_in(start, today)
        by_month = defaultdict(int)
        for e in held.entries:
            if start <= e.on <= today:
                by_month[periods.month_start(e.on)] += e.spent_minor
        found["by_month"] = [
            {"month": _month_key(month), "spent": _money(by_month.get(month, 0))}
            for month in months
        ]
    return found


# -- settings › categories ----------------------------------------------------------------


def categories_view(profile: OpenProfile, today: date) -> dict:
    """Groups and categories, vendor rules and the bank labels seen in the last 12 months
    (requirement 11.9)."""
    held = _read(profile)
    flags = projection_settings.category_flags(profile)
    with profile.read() as connection:
        group_rows = connection.execute(
            "SELECT * FROM category_groups ORDER BY position"
        ).fetchall()
        rule_rows = connection.execute(
            "SELECT * FROM vendor_rules ORDER BY vendor COLLATE NOCASE"
        ).fetchall()
    groups = [
        {
            "id": group["id"],
            "name": group["name"],
            "counts_as": group["counts_as"],
            "categories": [
                {
                    "id": c.id,
                    "name": c.name,
                    # Requirement 11.28: Essential or Discretionary, Everyday or not.
                    "essential": flags[c.id].essential,
                    "everyday": flags[c.id].everyday,
                }
                for c in sorted(
                    (c for c in held.choices.categories.values() if c.group_id == group["id"]),
                    key=lambda c: c.position,
                )
            ],
        }
        for group in group_rows
    ]
    by_vendor: dict[str, int] = defaultdict(int)
    for sorted_ in held.sorted_by_id.values():
        by_vendor[vendor_key(sorted_.vendor)] += 1
    rules = [
        {
            "id": rule["id"],
            "vendor": rule["vendor"],
            "category": _category(held.choices.categories.get(rule["category_id"])),
            "transactions": by_vendor.get(rule["vendor_key"], 0),
            "set_on": rule["set_on"],
        }
        for rule in rule_rows
    ]
    since = (today - timedelta(days=365)).isoformat()
    seen: dict[str, int] = defaultdict(int)
    example: dict[str, object] = {}
    for row in held.rows:
        label = categories.bank_label(row)
        if label and row["posted_on"] >= since:
            seen[label] += 1
            example.setdefault(label, row)
    labels = []
    for label in sorted(seen):
        # The match that applies to it: its own, or its primary label's (Calc 5).
        applies, category_id = categories.label_match(example[label], held.choices.label_matches)
        labels.append(
            {
                "label": label,
                "category": _category(
                    held.choices.categories.get(category_id) if applies else None
                ),
                "own_match": label in held.choices.label_matches,
                "transactions": seen[label],
            }
        )
    return {"groups": groups, "vendor_rules": rules, "bank_labels": labels}
