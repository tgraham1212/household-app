"""What the Holdings, Performance and Trades views and Settings › Assumptions are given
(docs/investments.md, design Decision 10).

Each request reads the open profile once and works each account's history out once
(Calcs 10 to 14). Only `set_tax_rates` changes the profile. Amounts leave as whole minor
units with a currency; returns as percentages to 0.1; quantities and prices as exact text.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from household.calculations import holdings_history as hh
from household.calculations import lots as lots_calc
from household.calculations import prices as prices_calc
from household.calculations import returns, taxes
from household.connections.views import money
from household.investments import accounts as investment_accounts
from household.protection.opened import OpenProfile

CURRENCY = "USD"
CHART_DAYS = 730  # the price chart of an opened holding covers 24 months
CHOICES = ("all", investment_accounts.RETIREMENT, investment_accounts.BROKERAGE)
GROUPS = ("holding", "account")
TERMS = ("any", "long", "short")
# Trades with a gain, with a loss or none, or any (requirement 12.56), and the longest
# search taken (requirement 12.55).
GAINS = ("any", "gains", "losses")
LONGEST_SEARCH = 100
LAST_TWO_YEARS = "last-2-years"
NO_TAX = "no tax"
RATE_KEYS = {"income": "tax.income", "long_term": "tax.long_term", "state": "tax.state"}
HIGHEST_RATE = Decimal(60)


class InvestmentProblem(Exception):
    """A request the investment views cannot answer: `invalid` or `missing`."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


def _money(minor: int | None) -> dict | None:
    return money(minor, CURRENCY)


def _percent(ratio: Decimal | None) -> float | None:
    shown = returns.percent(ratio)
    return None if shown is None else float(shown)


def _points(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def _share(part: int, whole: int) -> float | None:
    if not whole:
        return None
    return float((Decimal(part) * 100 / Decimal(whole)).quantize(Decimal("0.1"), ROUND_HALF_EVEN))


# -- reading the profile once ---------------------------------------------------


@dataclass
class _Held:
    """Everything a view needs, read once and worked out once."""

    today: date
    accounts: dict[int, dict]  # investment accounts, with their type
    securities: dict[int, dict]
    book: prices_calc.PriceBook
    rows: dict[int, hh.AccountRows]
    histories: dict[int, hh.History]
    matched: dict[int, lots_calc.Matched]
    rates: taxes.Rates
    # The owner's kind for each fund set, as {kind: share}, the shares adding up to 100 (12.60).
    fund_kinds: dict[int, dict[str, int]] = field(default_factory=dict)

    def chosen(self, choice: str, single: bool = False) -> list[int]:
        """The ids of the accounts a choice covers, in the order of the by-account table."""
        if choice in CHOICES:
            return [a for a in self.accounts if choice == "all" or self.type_of(a) == choice]
        if single and choice.isdigit() and int(choice) in self.accounts:
            return [int(choice)]
        allowed = ", ".join(CHOICES) + (", or an account's id" if single else "")
        raise InvestmentProblem("invalid", f"The accounts chosen are one of {allowed}.")

    def type_of(self, account_id: int) -> str:
        return self.accounts[account_id]["type"]

    def symbol(self, security_id: int) -> str | None:
        return self.securities[security_id]["symbol"]


def _read(profile: OpenProfile, today: date) -> _Held:
    with profile.read() as connection:
        book = prices_calc.load(connection)
        rows = hh.load(connection)
        found = connection.execute(
            "SELECT accounts.id, accounts.name, accounts.mask, accounts.reported_subtype,"
            " accounts.investment_type,"
            " COALESCE(connections.institution, accounts.institution) AS institution"
            " FROM accounts LEFT JOIN connections ON connections.id = accounts.connection_id"
            " WHERE accounts.kind = 'investment'"
        ).fetchall()
        securities = {
            row["id"]: {
                "symbol": row["ticker"],
                "name": row["name"],
                "cash_like": bool(row["cash_like"]),
                "kind": row["kind"],
            }
            for row in connection.execute(
                "SELECT id, ticker, name, kind, cash_like FROM securities"
            )
        }
        rates = _rates(connection)
        fund_kinds: dict[int, dict[str, int]] = {}
        for row in connection.execute("SELECT security_id, kind, share FROM fund_kinds"):
            fund_kinds.setdefault(row["security_id"], {})[row["kind"]] = row["share"]
    accounts = {}
    for row in found:
        accounts[row["id"]] = {
            "id": row["id"],
            "name": row["name"],
            "mask": row["mask"],
            "institution": row["institution"],
            "type": investment_accounts.type_of(row["reported_subtype"], row["investment_type"]),
        }
    # Retirement first, then Brokerage, each by name: the order of the by-account table.
    order = sorted(
        accounts.values(),
        key=lambda a: (a["type"] != investment_accounts.RETIREMENT, a["name"].lower(), a["id"]),
    )
    accounts = {a["id"]: a for a in order}
    first = returns.months_back(today, 24) - timedelta(days=1)
    for account_id in accounts:
        items = rows[account_id].items if account_id in rows else []
        if items:
            earliest = date.fromisoformat(min(item.on for item in items))
            first = min(first, earliest - timedelta(days=1))
    histories, matched = {}, {}
    for account_id in accounts:
        account_rows = rows.setdefault(account_id, hh.AccountRows(account_id, {}))
        if not account_rows.securities:
            account_rows.securities = {
                sid: hh.Security(sid, s["symbol"], s["cash_like"]) for sid, s in securities.items()
            }
        history = hh.rebuild(account_rows, book, first.isoformat(), today.isoformat())
        histories[account_id] = history
        taxed = accounts[account_id]["type"] == investment_accounts.BROKERAGE
        matched[account_id] = lots_calc.match(account_rows, history, book, taxed=taxed)
    return _Held(today, accounts, securities, book, rows, histories, matched, rates, fund_kinds)


def histories(profile: OpenProfile, today: date) -> dict[int, hh.History]:
    """Each investment account's rebuilt history (Calc 11), as Performance works it out."""
    return _read(profile, today).histories


def _account(held: _Held, account_id: int) -> dict:
    return dict(held.accounts[account_id])


# -- Holdings ---------------------------------------------------------------------


def _previous_close(book: prices_calc.PriceBook, symbol: str | None, day: str):
    """The latest close on or before `day` and the close before it, when the market prices
    the symbol."""
    series = book.closes.get(symbol) if symbol else None
    if series is None:
        return None, None
    at = bisect_right(series.days, day)
    if at < 2:
        return (series.values[at - 1] if at else None), None
    return series.values[at - 1], series.values[at - 2]


def _lot_term(held: _Held, lot: lots_calc.Lot) -> str:
    """A lot's term if sold today: no tax in a Retirement account; a "before" lot's is long
    only when clearly so, and otherwise counted as short (12.24)."""
    if held.type_of(lot.account_id) == investment_accounts.RETIREMENT:
        return NO_TAX
    term = lots_calc.term(lot.opened, held.today.isoformat(), lot.before)
    return lots_calc.LONG if term == lots_calc.LONG else lots_calc.SHORT


def _lot(held: _Held, lot: lots_calc.Lot, price: Decimal | None) -> dict:
    value = hh.worth(lot.shares, price) if price is not None else None
    gain = value - lot.cost if value is not None and lot.cost is not None else None
    retirement = held.type_of(lot.account_id) == investment_accounts.RETIREMENT
    return {
        "opened": lot.opened,
        "before": lot.before,
        "shares": format(lot.shares.normalize(), "f"),
        "cost": _money(lot.cost),
        "value": _money(value),
        "gain": _money(gain),
        "term": _lot_term(held, lot),
        "long_term_from": None
        if lot.before or retirement
        else lots_calc.long_term_from(lot.opened).isoformat(),
    }


def _closes(held: _Held, security_id: int):
    """The series of closes a security is charted from, and its splits."""
    symbol = held.symbol(security_id)
    series = held.book.closes.get(symbol) if symbol else None
    if series is not None:
        return series, held.book.splits.get(symbol, {})
    series = held.book.broker.get(security_id, prices_calc.Series())
    # No market price: the ratio of each split comes from Plaid's split entries, and
    # when one cannot be worked out the prices stay as they are.
    splits = (
        hh.reported_splits([(held.rows[a], held.histories[a]) for a in held.accounts], security_id)
        or {}
    )
    return series, splits


def _chart_closes(held: _Held, security_id: int) -> list[tuple[str, Decimal]]:
    """Every close of the last 2 years in today's shares, oldest first (Calc 10)."""
    series, splits = _closes(held, security_id)
    first = (held.today - timedelta(days=CHART_DAYS)).isoformat()
    return prices_calc.split_adjusted(series.between(first, held.today.isoformat()), splits)


def _weekly(closes: list[tuple[str, Decimal]]) -> list[dict]:
    """The last close of each week, oldest first, as exact text (requirement 12.47)."""
    last: dict[tuple[int, int], tuple[str, Decimal]] = {}
    for on, close in closes:
        week = date.fromisoformat(on).isocalendar()
        last[(week.year, week.week)] = (on, close)
    return [{"on": on, "close": format(close, "f")} for on, close in last.values()]


# What the money is in (requirement 12.49): the bank connection's kind of a security, or for a
# fund the kind the owner set (12.60). Kinds with the same value are listed in this order.
KINDS = ("cash", "us_stocks", "international_stocks", "single_stocks", "bonds", "funds", "other")
# The kinds the owner can set a fund to, and those a split holds (12.60, 12.61). A split's
# cents left over go in this order on a tie.
FUND_KINDS = ("us_stocks", "international_stocks", "bonds", "cash", "other")
SPLIT_KINDS = ("us_stocks", "international_stocks", "bonds", "cash")
_KIND_OF = {
    "mutual fund": "funds",
    "etf": "funds",
    "equity": "single_stocks",
    "fixed income": "bonds",
    "cash": "cash",
}


def _kind_of(security: dict) -> str:
    """The kind the bank connection gives a security."""
    if security["cash_like"]:
        return "cash"
    return _KIND_OF.get((security["kind"] or "").strip().lower(), "other")


def is_fund(security: dict) -> bool:
    """The bank calls it a mutual fund or an ETF, and it is not cash (design Decision 2)."""
    return _kind_of(security) == "funds"


def parts(minor: int, shares: dict[str, int]) -> dict[str, int]:
    """A value split by whole-number shares that add up to 100, in cents that add up to it
    exactly: each part rounded down to the cent, then the cents left over one at a time to
    the parts with the largest remainders, ties in the order of FUND_KINDS (Calc 13)."""
    sign, whole = (-1 if minor < 0 else 1), abs(minor)
    order = [kind for kind in FUND_KINDS if shares.get(kind)]
    split = {kind: whole * shares[kind] // 100 for kind in order}
    remainder = {kind: whole * shares[kind] % 100 for kind in order}
    left = whole - sum(split.values())
    for kind in sorted(order, key=lambda kind: (-remainder[kind], order.index(kind)))[:left]:
        split[kind] += 1
    return {kind: sign * minor_part for kind, minor_part in split.items()}


def _holding_row(held: _Held, security_id: int, account_ids: list[int]) -> dict | None:
    """One security across the accounts given: shares, value, paid, gain and today's change."""
    day = held.today.isoformat()
    each = [held.histories[a].quantity_on(security_id, day) for a in account_ids]
    each = [quantity for quantity in each if quantity]
    shares = sum(each, Decimal(0))
    if not shares:
        return None
    symbol = held.symbol(security_id)
    price = held.book.close(security_id, symbol, day)

    def worth_in_each(at: Decimal) -> int:
        """Each account's holding is rounded to the cent before adding (12.10)."""
        return sum(hh.worth(quantity, at) for quantity in each)

    value = worth_in_each(price) if price is not None else None
    paid = gain = 0
    counted = left_out = 0
    for account_id in account_ids:
        for lot in held.matched[account_id].lots:
            if lot.security_id != security_id:
                continue
            if lot.cost is None or price is None:
                left_out += 1
                continue
            counted += 1
            paid += lot.cost
            gain += hh.worth(lot.shares, price) - lot.cost
    latest, before = _previous_close(held.book, symbol, day)
    change = (
        worth_in_each(latest) - worth_in_each(before)
        if latest is not None and before is not None
        else None
    )
    holders = [a for a in account_ids if held.histories[a].quantity_on(security_id, day)]
    return {
        "security_id": security_id,
        "symbol": symbol,
        "name": held.securities[security_id]["name"],
        "shares": format(shares.normalize(), "f"),
        "price": format(price, "f") if price is not None else None,
        "value": _money(value),
        "paid": _money(paid if counted else None),
        "gain": _money(gain if counted else None),
        "gain_ratio": _percent(Decimal(gain) / Decimal(paid)) if counted and paid else None,
        "lots_without_cost": left_out,
        "change": _money(change),
        "accounts": [_account(held, a) for a in holders],
        # Weekly closes over the last 2 years, oldest first (requirement 12.47).
        "line": _weekly(_chart_closes(held, security_id)),
        # cash, funds, single_stocks, bonds or other: the bank's kind (12.49).
        "kind": _kind_of(held.securities[security_id]),
    }


def _cash(held: _Held, account_ids: list[int]) -> int:
    day = held.today.isoformat()
    total = 0
    for account_id in account_ids:
        history = held.histories[account_id]
        at = history.index(day)
        total += history.cash[at] if at is not None else 0
    return total


def _rows_for(held: _Held, account_ids: list[int]) -> list[dict]:
    securities = sorted(
        {
            sid
            for a in account_ids
            for sid in (held.histories[a].quantities[-1] if held.histories[a].quantities else {})
        }
    )
    rows = [_holding_row(held, sid, account_ids) for sid in securities]
    rows = [row for row in rows if row is not None]
    return sorted(rows, key=lambda row: -(row["value"] or {"minor": 0})["minor"])


def _figures(rows: list[dict], cash: int) -> dict:
    value = sum(row["value"]["minor"] for row in rows if row["value"]) + cash
    priced = [row for row in rows if row["paid"] is not None]
    paid = sum(row["paid"]["minor"] for row in priced)
    gain = sum(row["gain"]["minor"] for row in priced)
    changes = [row["change"]["minor"] for row in rows if row["change"] is not None]
    largest = rows[0] if rows else None
    return {
        "value": _money(value),
        "paid": _money(paid if priced else None),
        "gain": _money(gain if priced else None),
        "gain_ratio": _percent(Decimal(gain) / Decimal(paid)) if priced and paid else None,
        "lots_without_cost": sum(row["lots_without_cost"] for row in rows),
        "change": _money(sum(changes) if changes else None),
        "largest": {
            "symbol": largest["symbol"],
            "name": largest["name"],
            "share": _share(largest["value"]["minor"], value),
        }
        if largest and largest["value"]
        else None,
        "cash": _money(cash),
    }


def _kinds_in(held: _Held, account_id: int) -> dict[str, int]:
    """One account's value by kind, its cash included: each holding rounded to the cent as in
    its row (12.10), and a fund the owner split divided by its shares (12.61)."""
    day = held.today.isoformat()
    history = held.histories[account_id]
    totals = dict.fromkeys(KINDS, 0)
    totals["cash"] += _cash(held, [account_id])
    for security_id in history.quantities[-1] if history.quantities else {}:
        quantity = history.quantity_on(security_id, day)
        price = held.book.close(security_id, held.symbol(security_id), day)
        if not quantity or price is None:
            continue
        value = hh.worth(quantity, price)
        security = held.securities[security_id]
        chosen = held.fund_kinds.get(security_id)
        if chosen and not security["cash_like"]:
            for kind, minor in parts(value, chosen).items():
                totals[kind] += minor
        else:
            totals[_kind_of(security)] += value
    return totals


def _what_it_is_in(held: _Held, choice: str, chosen: list[int]) -> list[dict]:
    """The value shown by kind, cash included, for each column: All, Retirement and Brokerage
    when All is chosen and the accounts are of both types, else the one column (requirement
    12.49, design Decision 4). Every column lists the kinds in the first column's order,
    largest first, and leaves out a kind with nothing in it."""
    each = {account_id: _kinds_in(held, account_id) for account_id in chosen}
    columns = [(choice, chosen)]
    if choice == "all" and len({held.type_of(a) for a in chosen}) > 1:
        columns += [
            (account_type, [a for a in chosen if held.type_of(a) == account_type])
            for account_type in (investment_accounts.RETIREMENT, investment_accounts.BROKERAGE)
        ]
    totals = [
        (name, {kind: sum(each[a][kind] for a in ids) for kind in KINDS}) for name, ids in columns
    ]
    first = totals[0][1]
    order = sorted((k for k in KINDS if first[k]), key=lambda k: (-first[k], KINDS.index(k)))
    answer = []
    for name, kinds in totals:
        value = sum(kinds.values())
        answer.append(
            {
                "type": name,
                "value": _money(value),
                "kinds": [
                    {
                        "kind": kind,
                        "value": _money(kinds[kind]),
                        "share": _share(kinds[kind], value),
                    }
                    for kind in order
                    if kinds[kind]
                ],
            }
        )
    return answer


def every_holding(profile: OpenProfile, today: date) -> tuple[_Held, list[dict]]:
    """What was read, and every holding of every investment account, largest first."""
    held = _read(profile, today)
    return held, _rows_for(held, list(held.accounts))


def holdings(profile: OpenProfile, today: date, accounts: str = "all", by: str = "holding"):
    """Every holding of the accounts chosen, rolled up by holding or grouped by account
    (requirements 12.30 and 12.32)."""
    if by not in GROUPS:
        raise InvestmentProblem("invalid", "Holdings are grouped by holding or by account.")
    held = _read(profile, today)
    chosen = held.chosen(accounts)
    rows = _rows_for(held, chosen)
    answer = {
        "as_of": today.isoformat(),
        "accounts": accounts,
        "by": by,
        "figures": _figures(rows, _cash(held, chosen))
        | {"what_it_is_in": _what_it_is_in(held, accounts, chosen)},
        "rows": rows,
        "groups": [],
    }
    if by == "account":
        for account_id in chosen:
            own = _rows_for(held, [account_id])
            cash = _cash(held, [account_id])
            answer["groups"].append(
                {
                    "account": _account(held, account_id),
                    "rows": own,
                    "cash": _money(cash),
                    "total": _money(sum(r["value"]["minor"] for r in own if r["value"]) + cash),
                }
            )
    return answer


def holding(profile: OpenProfile, today: date, security_id: int, accounts: str = "all") -> dict:
    """One holding opened: average paid, the gain by term, 24 months of prices with the buys,
    and its lots by account (requirement 12.31)."""
    held = _read(profile, today)
    if security_id not in held.securities:
        raise InvestmentProblem("missing", "There is no such holding.")
    chosen = held.chosen(accounts)
    row = _holding_row(held, security_id, chosen)
    if row is None:
        raise InvestmentProblem("missing", "None of the accounts chosen holds this.")
    symbol = held.symbol(security_id)
    day = today.isoformat()
    price = held.book.close(security_id, symbol, day)
    gains = {lots_calc.SHORT: 0, lots_calc.LONG: 0, NO_TAX: 0}
    cost = shares = Decimal(0)
    groups = []
    for account_id in chosen:
        own = [lot for lot in held.matched[account_id].lots if lot.security_id == security_id]
        if not own:
            continue
        shown = [_lot(held, lot, price) for lot in own]
        for lot, one in zip(own, shown, strict=True):
            if one["gain"] is not None:
                gains[one["term"]] += one["gain"]["minor"]
                cost += lot.cost
                shares += lot.shares
        groups.append({"account": _account(held, account_id), "lots": shown})
    first = (today - timedelta(days=CHART_DAYS)).isoformat()
    _, splits = _closes(held, security_id)
    buys = [
        {
            "on": item.on,
            "price": format(prices_calc.split_adjust(item.price, item.on, splits), "f")
            if item.price is not None
            else None,
            "shares": format(abs(item.quantity or Decimal(0)).normalize(), "f"),
            "account_id": account_id,
        }
        for account_id in chosen
        for item in held.rows[account_id].items
        if item.security_id == security_id
        and (item.kind or "").lower() == "buy"
        and first <= item.on <= day
    ]
    return {
        **row,
        "average_paid": format((cost / 100 / shares).quantize(Decimal("0.0001")), "f")
        if shares
        else None,
        "gain_by_term": {term: _money(amount) for term, amount in gains.items()},
        "prices": [
            {"on": on, "close": format(close, "f")}
            for on, close in _chart_closes(held, security_id)
        ],
        "buys": sorted(buys, key=lambda buy: buy["on"]),
        "groups": groups,
    }


# -- Performance ------------------------------------------------------------------


def _series_of(held: _Held, account_ids: list[int]) -> returns.Series:
    return returns.combined([held.histories[a] for a in account_ids])


def _over(held: _Held, found: returns.Series, start: str, end: str) -> dict:
    measured = returns.time_weighted(found, start, end)
    since = measured.since or start
    market = returns.market_return(held.book, since, end)
    return {
        "return": measured.ratio,
        "since": measured.since,
        "market": market,
        "against": returns.points(measured.ratio, market),
    }


def performance(profile: OpenProfile, today: date, period: str = "2Y", accounts: str = "all"):
    """The period's figures, the chart, the breakdown and the by-account table
    (requirements 12.33 to 12.36)."""
    period = period.upper()
    if period not in returns.PERIODS:
        raise InvestmentProblem("invalid", f"A period is one of {', '.join(returns.PERIODS)}.")
    held = _read(profile, today)
    chosen = held.chosen(accounts, single=True)
    end = today.isoformat()
    start = returns.period_start(period, today).isoformat()
    year_ago = returns.period_start("1Y", today).isoformat()
    two_years = returns.period_start("2Y", today).isoformat()
    found = _series_of(held, chosen)
    over = _over(held, found, start, end)
    over_year = _over(held, found, year_ago, end)
    split = returns.breakdown(found, start, end)

    chart_days = [day for day in found.days if start <= day <= end]
    lines = []
    for account_id in chosen:
        own = returns.series(held.histories[account_id])
        lines.append(
            {
                "account": _account(held, account_id),
                "returns": [_percent(r) for _, r in returns.cumulative(own, start, end)],
                "values": [own.value_on(day) for day in chart_days],
            }
        )
    market_start = over["since"] or start
    market_line = [
        _percent(returns.market_return(held.book, market_start, day))
        if day >= market_start
        else None
        for day in chart_days
    ]

    total_now = found.value_on(end) or 0
    table = {investment_accounts.RETIREMENT: [], investment_accounts.BROKERAGE: []}
    for account_id in held.accounts:
        own = returns.series(held.histories[account_id])
        two = _over(held, own, two_years, end)
        one = _over(held, own, year_ago, end)
        now = own.value_on(end)
        put_in = returns.money_put_in(own, two_years, end)
        then = own.value_on(two_years)
        table[held.type_of(account_id)].append(
            {
                "account": _account(held, account_id),
                "value": _money(now),
                "value_two_years_ago": _money(then),
                "put_in": _money(put_in),
                "gain": _money(now - (then or 0) - put_in if now is not None else None),
                "return_1y": _percent(one["return"]),
                "return_2y": _percent(two["return"]),
                "since": two["since"],
                "against": _points(two["against"]),
                "share": None,
            }
        )
    everything = _series_of(held, list(held.accounts))
    total_value = everything.value_on(end) or 0
    for rows in table.values():
        for row in rows:
            row["share"] = _share((row["value"] or {"minor": 0})["minor"], total_value)
    all_two = _over(held, everything, two_years, end)
    all_one = _over(held, everything, year_ago, end)
    all_put_in = returns.money_put_in(everything, two_years, end)
    all_then = everything.value_on(two_years)

    checks = []
    for account_id in chosen:
        history = held.histories[account_id]
        for mismatch in history.mismatches:
            checks.append(
                {
                    "account": _account(held, account_id),
                    "day": mismatch["day"],
                    "rebuilt": _money(mismatch["rebuilt"]),
                    "balance": _money(mismatch["balance"]),
                }
            )
        # Each holding far from the broker's value, once, on its latest refresh day (12.46).
        latest: dict[int, dict] = {}
        for far in history.far_holdings:
            if far["security_id"] not in latest or far["day"] > latest[far["security_id"]]["day"]:
                latest[far["security_id"]] = far
        for far in sorted(latest.values(), key=lambda one: (one["day"], one["security_id"])):
            security = held.securities[far["security_id"]]
            checks.append(
                {
                    "account": _account(held, account_id),
                    "holding": security["symbol"] or security["name"] or "A holding",
                    "day": far["day"],
                    "rebuilt": _money(far["rebuilt"]),
                    "broker": _money(far["broker"]),
                }
            )
        # Each holding that working back took below 0 shares, with the latest such day (12.52).
        for below in history.below_zero:
            security = held.securities[below["security_id"]]
            checks.append(
                {
                    "account": _account(held, account_id),
                    "holding": security["symbol"] or security["name"] or "A holding",
                    "below_zero": below["day"],
                }
            )
        if history.unlisted:
            checks.append(
                {"account": _account(held, account_id), "unlisted": len(history.unlisted)}
            )

    return {
        "period": period,
        "periods": list(returns.PERIODS),
        "accounts": accounts,
        "choices": [
            {"value": "all", "label": "All investment accounts"},
            {"value": investment_accounts.RETIREMENT, "label": "Retirement"},
            {"value": investment_accounts.BROKERAGE, "label": "Brokerage"},
            *({"value": str(a), "label": held.accounts[a]["name"]} for a in held.accounts),
        ],
        "start": start,
        "end": end,
        "since": over["since"],
        "figures": {
            "value": _money(total_now if chosen else None),
            "gain": _money(split.gain if split else None),
            "put_in": _money(split.put_in if split else None),
            "return": _percent(over["return"]),
            "return_1y": _percent(over_year["return"]),
            "market": _percent(over["market"]),
            "against": _points(over["against"]),
            "dividends": _money(split.dividends if split else None),
        },
        "chart": {"days": chart_days, "lines": lines, "market": market_line},
        "breakdown": {
            "start": _money(split.start),
            "put_in": _money(split.put_in),
            "dividends": _money(split.dividends),
            "price_changes": _money(split.price_changes),
            "end": _money(split.end),
        }
        if split
        else None,
        "by_account": {
            "groups": [{"type": kind, "accounts": rows} for kind, rows in table.items() if rows],
            "market": {
                "return_1y": _percent(returns.market_return(held.book, year_ago, end)),
                "return_2y": _percent(returns.market_return(held.book, two_years, end)),
            },
            "total": {
                "value": _money(total_value),
                "value_two_years_ago": _money(all_then),
                "put_in": _money(all_put_in),
                "gain": _money(total_value - (all_then or 0) - all_put_in),
                "return_1y": _percent(all_one["return"]),
                "return_2y": _percent(all_two["return"]),
                "against": _points(all_two["against"]),
                "share": 100.0 if total_value else None,
            },
        },
        "checks": checks,
    }


# -- Trades -----------------------------------------------------------------------


def _term_shown(trade: lots_calc.Trade) -> str:
    return trade.term if trade.taxed else NO_TAX


def _trade(held: _Held, trade: lots_calc.Trade) -> dict:
    return {
        "symbol": held.symbol(trade.security_id),
        "name": held.securities[trade.security_id]["name"],
        "account": _account(held, trade.account_id),
        "bought": trade.bought,
        "before": trade.before,
        "sold": trade.sold,
        "days_held": trade.days_held,
        "shares": format(trade.shares.normalize(), "f"),
        "paid": _money(trade.cost),
        "sold_for": _money(trade.proceeds),
        "gain": _money(trade.gain),
        "return": _percent(trade.ratio),
        "term": _term_shown(trade),
    }


def _average(values: list[Decimal]) -> Decimal | None:
    return sum(values, Decimal(0)) / len(values) if values else None


def _group(name: str, trades: list[lots_calc.Trade]) -> dict:
    gain, left_out = lots_calc.gain_from_trades(trades)
    ratios = [t.ratio for t in trades if t.ratio is not None]
    return {
        "name": name,
        "count": len(trades),
        "with_gain": sum(1 for t in trades if t.gain is not None and t.gain > 0),
        "gain": _money(gain),
        "left_out": left_out,
        "average_return": _percent(_average(ratios)),
        "average_days": round(sum(t.days_held for t in trades) / len(trades)) if trades else None,
    }


def trades(
    profile: OpenProfile,
    today: date,
    accounts: str = "all",
    term: str = "any",
    sold: str = LAST_TWO_YEARS,
    q: str = "",
    gain_choice: str = "any",
) -> dict:
    """Every trade sold, filtered; the figures, groups and list; and, for Brokerage whatever
    the filters, the tax for each year and the lots long term soon (12.37 to 12.40). The
    search `q` and the `gain_choice` narrow the trades too (12.55, 12.56)."""
    if term not in TERMS:
        raise InvestmentProblem("invalid", "A term is any, long or short.")
    if len(q) > LONGEST_SEARCH:
        raise InvestmentProblem("invalid", f"A search is at most {LONGEST_SEARCH} characters.")
    if gain_choice not in GAINS:
        raise InvestmentProblem("invalid", "Gain is any, gains or losses.")
    if sold != LAST_TWO_YEARS and not (sold.isdigit() and len(sold) == 4):
        raise InvestmentProblem("invalid", "Sold is last-2-years or a year.")
    held = _read(profile, today)
    chosen = held.chosen(accounts)
    every = [trade for a in held.accounts for trade in held.matched[a].trades]
    years = sorted({int(trade.sold[:4]) for trade in every}, reverse=True)
    since = returns.months_back(today, 24).isoformat()

    def in_choices(trade: lots_calc.Trade) -> bool:
        if trade.account_id not in chosen:
            return False
        if term != "any" and trade.counted_term != term:
            return False
        if sold == LAST_TWO_YEARS:
            return trade.sold > since
        return trade.sold.startswith(sold)

    words = q.lower().split()

    def searched(trade: lots_calc.Trade) -> bool:
        """Every word of the search is in the symbol, the name or the account's name (12.55)."""
        text = " ".join(
            (
                held.symbol(trade.security_id) or "",
                held.securities[trade.security_id]["name"] or "",
                _account(held, trade.account_id)["name"] or "",
            )
        ).lower()
        return all(word in text for word in words)

    def gain_kept(trade: lots_calc.Trade) -> bool:
        """Gains keep a gain above 0, Losses 0 or below; no known cost shows under Any only."""
        if gain_choice == "any":
            return True
        if trade.gain is None:
            return False
        return (trade.gain > 0) == (gain_choice == "gains")

    def wanted(trade: lots_calc.Trade) -> bool:
        return in_choices(trade) and searched(trade) and gain_kept(trade)

    def order(trade: lots_calc.Trade) -> tuple:
        return (trade.sold, trade.account_id, trade.security_id, trade.bought)

    shown = sorted((trade for trade in every if wanted(trade)), key=order, reverse=True)
    before_search = sum(1 for trade in every if in_choices(trade))
    gain, left_out = lots_calc.gain_from_trades(shown)
    counted = [trade for trade in shown if trade.gain is not None]
    gainers = [trade for trade in counted if trade.gain > 0]
    losers = [trade for trade in counted if trade.gain <= 0]
    taxed = [trade for trade in counted if trade.taxed]
    sales = {(t.account_id, t.security_id, t.sold) for t in shown}

    brokerage_trades = [trade for trade in every if trade.taxed]
    yearly = taxes.estimate(brokerage_trades, held.rates, today.year)
    brokerage_lots = [
        lot
        for a in held.accounts
        if held.type_of(a) == investment_accounts.BROKERAGE
        for lot in held.matched[a].lots
    ]
    symbols = {sid: s["symbol"] for sid, s in held.securities.items()}
    soon = taxes.long_term_soon(brokerage_lots, symbols, held.book, held.rates, today)

    return {
        "accounts": accounts,
        "term": term,
        "sold": sold,
        "years": years,
        "q": q,
        "gain": gain_choice,
        # How many the account, term and year choices hold before `q` and `gain` (12.58).
        "of": before_search,
        "figures": {
            "gain": _money(gain),
            "count": len(shown),
            "sales": len(sales),
            "with_gain": len(gainers),
            "share_with_gain": _share(len(gainers), len(counted)),
            "average_gain": _percent(_average([t.ratio for t in gainers if t.ratio is not None])),
            "average_loss": _percent(_average([t.ratio for t in losers if t.ratio is not None])),
            "average_days": round(sum(t.days_held for t in shown) / len(shown)) if shown else None,
            "taxable_long": _money(sum(t.gain for t in taxed if t.counted_term == lots_calc.LONG)),
            "taxable_short": _money(
                sum(t.gain for t in taxed if t.counted_term == lots_calc.SHORT)
            ),
            "left_out": left_out,
        },
        "trades": [_trade(held, trade) for trade in shown],
        "total": {
            "paid": _money(sum(t.cost for t in counted)),
            "sold_for": _money(sum(t.proceeds for t in shown)),
            "gain": _money(gain),
        },
        "groups": [
            _group("Short term", [t for t in shown if t.counted_term == lots_calc.SHORT]),
            _group("Long term", [t for t in shown if t.counted_term == lots_calc.LONG]),
            _group("Brokerage", [t for t in shown if t.taxed]),
            _group("Retirement", [t for t in shown if not t.taxed]),
        ],
        "taxes": [
            {
                "year": year.year,
                "short_gain": _money(year.short_gain),
                "long_gain": _money(year.long_gain),
                "carried_in": _money(year.carried_in_short + year.carried_in_long),
                "taxed_short": _money(year.taxed_short),
                "taxed_long": _money(year.taxed_long),
                "tax": _money(year.tax),
                "off_income": _money(year.off_income),
                "saved": _money(year.saved),
                "carried_out": _money(year.carried_out_short + year.carried_out_long),
                "left_out": year.left_out,
                "trades": sum(1 for t in brokerage_trades if t.sold[:4] == str(year.year)),
            }
            for year in reversed(yearly)
        ],
        "soon": [
            {
                "symbol": held.symbol(one.lot.security_id),
                "account": _account(held, one.lot.account_id),
                "bought": one.lot.opened,
                "shares": format(one.lot.shares.normalize(), "f"),
                "long_term_from": one.long_term_from.isoformat(),
                "days": one.days,
                "gain": _money(one.gain),
                "tax_now": _money(one.tax_now),
                "tax_then": _money(one.tax_then),
            }
            for one in soon
        ],
        "rates": _rates_shown(held.rates),
    }


# -- Settings › Assumptions: the tax rates ------------------------------------------


def _rates(connection) -> taxes.Rates:
    stored = dict(connection.execute("SELECT key, value FROM settings").fetchall())
    found = {}
    for name, key in RATE_KEYS.items():
        try:
            found[name] = Decimal(stored[key])
        except (KeyError, InvalidOperation):
            found[name] = taxes.DEFAULT_RATES[name]
    return taxes.Rates(**found)


def _rates_shown(rates: taxes.Rates) -> dict:
    def text(value: Decimal) -> str:
        return format(value.normalize(), "f")

    return {
        "income": text(rates.income),
        "long_term": text(rates.long_term),
        "state": text(rates.state),
        "defaults": {name: text(value) for name, value in taxes.DEFAULT_RATES.items()},
    }


def tax_rates(profile: OpenProfile) -> dict:
    with profile.read() as connection:
        return _rates_shown(_rates(connection))


def _rate(name: str, given) -> Decimal:
    label = {"income": "income", "long_term": "long-term", "state": "state"}[name]
    if isinstance(given, bool) or not isinstance(given, (int, float, str)):
        raise InvestmentProblem("invalid", f"The {label} rate must be a number from 0 to 60.")
    try:
        value = Decimal(str(given))
    except InvalidOperation:
        raise InvestmentProblem(
            "invalid", f"The {label} rate must be a number from 0 to 60."
        ) from None
    if not value.is_finite() or value < 0 or value > HIGHEST_RATE:
        raise InvestmentProblem("invalid", f"The {label} rate must be from 0 to 60.")
    if value != value.quantize(Decimal("0.01")):
        raise InvestmentProblem("invalid", f"The {label} rate has at most 2 decimal places.")
    return value


def set_tax_rates(profile: OpenProfile, given: dict) -> dict:
    """Keep the owner's tax rates, or put back the defaults (requirement 12.41)."""
    if given.get("defaults") is True:
        chosen = dict(taxes.DEFAULT_RATES)
    else:
        missing = [name for name in RATE_KEYS if name not in given]
        if missing:
            raise InvestmentProblem("invalid", "Give the income, long-term and state rates.")
        chosen = {name: _rate(name, given[name]) for name in RATE_KEYS}
    with profile.change() as connection:
        for name, key in RATE_KEYS.items():
            connection.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?)"
                " ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                (key, format(chosen[name].normalize(), "f")),
            )
    return tax_rates(profile)
