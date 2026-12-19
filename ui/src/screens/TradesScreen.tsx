// Investments, Trades (requirements 12.37 to 12.40; mock-up round 7).
// The figures for the trades chosen; each trade as a dot of time held against
// return, beside the estimated tax on Brokerage trades, the lots that become
// long term soon and the trades in groups; then each trade sold.

import type { ReactNode } from "react";

import type {
  AccountChoice,
  Amount,
  SoldChoice,
  SortOrder,
  TermChoice,
  Trade,
  Trades,
  TradesColumn,
  TradesNarrowing,
  YearTax,
} from "../api/client";
import { Button } from "../components/Button";
import { ColumnHeading, MenuChoice, MenuGroup, ariaSort } from "../components/ColumnHeading";
import tableStyles from "../components/DataTable.module.css";
import { SearchBox } from "../components/SearchBox";
import { FigureRow } from "../components/FigureRow";
import { Panel } from "../components/Panel";
import { WordChoice } from "../components/WordChoice";
import { TradeDots } from "../charts/TradeDots";
import { ChartBox } from "../charts/ChartBox";
import { formatDay } from "../format/dates";
import type { ColorToken } from "../tokens/tokens";
import styles from "./investments.module.css";
import {
  AccountName,
  AccountTypeChoice,
  dollars,
  heldFor,
  percentText,
  SignedMoney,
  SignedPercent,
  termWords,
  TYPE_NAMES,
} from "./investmentParts";
import viewStyles from "./views.module.css";

/** Trades with no search, any gain, newest sold first (requirement 12.58). */
export const TRADES_UNNARROWED: TradesNarrowing = { q: "", gain: "any", sort: "sold", order: "desc" };

export interface TradesScreenProps {
  trades: Trades;
  /** The search, gain choice and sort now (requirements 12.55 to 12.58). */
  narrow?: TradesNarrowing;
  /** Search, filter or sort; the engine is asked again for a new search or gain choice. */
  onNarrow?: (narrow: TradesNarrowing) => void;
}

const TERM_OPTIONS = [
  { id: "any", word: "Any term" },
  { id: "long", word: "Long term" },
  { id: "short", word: "Short term" },
] as const;

/** The views row: the kind of account, the term and when the trades were sold. */
export function TradesChoice({
  trades,
  accounts,
  term,
  sold,
  onAccounts,
  onTerm,
  onSold,
  narrow = TRADES_UNNARROWED,
  onNarrow,
}: {
  trades: Pick<Trades, "years"> | null;
  accounts: AccountChoice;
  term: TermChoice;
  sold: SoldChoice;
  onAccounts: (accounts: AccountChoice) => void;
  onTerm: (term: TermChoice) => void;
  onSold: (sold: SoldChoice) => void;
  /** The search now, and a way to change it; the search box sits after Sold (12.55). */
  narrow?: TradesNarrowing;
  onNarrow?: (narrow: TradesNarrowing) => void;
}) {
  return (
    <span className={styles.controls}>
      <AccountTypeChoice value={accounts} onChange={onAccounts} />
      <WordChoice label="Term" options={TERM_OPTIONS} value={term} onChange={onTerm} />
      <select
        aria-label="Sold"
        className={`${viewStyles.select} ${viewStyles.picker}`}
        value={sold}
        onChange={(event) => onSold(event.target.value)}
      >
        <option value="last-2-years">Last 2 years</option>
        {(trades?.years ?? []).map((year) => (
          <option key={year} value={String(year)}>
            {year}
          </option>
        ))}
      </select>
      <SearchBox
        label="Search trades"
        placeholder="Search symbols, names and accounts"
        value={narrow.q}
        onSearch={(q) => onNarrow?.({ ...narrow, q })}
      />
    </span>
  );
}

const plural = (count: number, one: string, many = `${one}s`) => `${count} ${count === 1 ? one : many}`;

/** Two rates in percent added, as a short number: "22" and "5" are "27". */
const addRates = (a: string, b: string) => String(Math.round((Number(a) + Number(b)) * 100) / 100);

function Figures({ trades }: { trades: Trades }) {
  const { figures } = trades;
  const taxable = figures.taxable_long.minor + figures.taxable_short.minor;
  return (
    <FigureRow
      noWrap
      figures={[
        {
          label: "Gain from trades",
          value: <SignedMoney amount={figures.gain} />,
          note:
            plural(figures.count, "trade") +
            (figures.left_out > 0 ? `, ${plural(figures.left_out, "trade")} without a cost` : ""),
        },
        {
          label: "Sold with a gain",
          value: `${figures.with_gain} of ${figures.count}`,
          note: figures.share_with_gain === null ? undefined : `${Math.round(figures.share_with_gain)}%`,
        },
        {
          label: "Average gain / loss",
          value: (
            <>
              {figures.average_gain === null ? "none" : <SignedPercent value={figures.average_gain} />}
              {" / "}
              {figures.average_loss === null ? "none" : <SignedPercent value={figures.average_loss} />}
            </>
          ),
          note: "per trade",
        },
        {
          label: "Average held",
          value: figures.average_days === null ? "none" : heldFor(figures.average_days),
          note: "buy to sell",
        },
        {
          label: "Taxable gain",
          value: <SignedMoney amount={{ minor: taxable, currency: figures.gain.currency }} />,
          note: `${dollars(figures.taxable_long.minor)} long, ${dollars(figures.taxable_short.minor)} short`,
        },
      ]}
    />
  );
}

// Each kind of account keeps its colour whichever are shown.
const DOT_COLORS: Record<keyof typeof TYPE_NAMES, ColorToken> = { brokerage: "category-2", retirement: "category-1" };

const tradeName = (trade: Pick<Trade, "symbol" | "name">) => trade.symbol ?? trade.name;

function EachTrade({ trades, narrow }: { trades: Trades; narrow: TradesNarrowing }) {
  const drawn = trades.trades.filter((trade) => trade.return !== null && trade.paid !== null && trade.gain !== null);
  const dots = drawn.map((trade) => ({
    label: tradeName(trade),
    group: TYPE_NAMES[trade.account.type],
    days: trade.days_held,
    percent: trade.return!,
    paid: trade.paid!.minor,
    details: [
      trade.account.name,
      `${percentText(trade.return!)} return`,
      `held ${plural(trade.days_held, "day")}`,
      `${dollars(trade.gain!.minor, true)} gain`,
    ],
  }));
  const groups = (["brokerage", "retirement"] as const)
    .filter((type) => drawn.some((trade) => trade.account.type === type))
    .map((type) => ({ name: TYPE_NAMES[type], color: DOT_COLORS[type] }));
  return (
    <div className={styles.chartColumn}>
      <Panel title="Each trade" note="size shows the amount paid">
        {dots.length > 0 ? (
          <ChartBox height={451} fallbackWidth={700} grow="row">
            {(size) => (
              <TradeDots
                title="Each trade by time held and return"
                dots={dots}
                groups={groups}
                formatPercent={(value) => percentText(value)}
                {...size}
              />
            )}
          </ChartBox>
        ) : (
          <p className={styles.quiet}>
            {narrow.q !== "" || narrow.gain !== "any" ? "No trades match." : "No trades sold with these choices."}
          </p>
        )}
      </Panel>
    </div>
  );
}

function Heading({ children, align = "right" }: { children: ReactNode; align?: "left" | "right" }) {
  return (
    <th scope="col" className={tableStyles.heading} data-align={align}>
      {children}
    </th>
  );
}

function Cell({ children, align = "right" }: { children?: ReactNode; align?: "left" | "right" }) {
  return (
    <td className={tableStyles.cell} data-align={align}>
      {children}
    </td>
  );
}

/** The estimated tax of a year, or the tax a loss saved. */
function yearTax(year: YearTax): ReactNode {
  if (year.saved.minor > 0) return `${dollars(-year.saved.minor)} saved`;
  return dollars(year.tax.minor);
}

function Taxes({ trades }: { trades: Trades }) {
  const { taxes, rates } = trades;
  const shortRate = addRates(rates.income, rates.state);
  const longRate = addRates(rates.long_term, rates.state);
  const newest = taxes[0];
  return (
    <Panel title="Taxes on trades" note="brokerage only, estimated">
      {newest ? (
        <>
          <dl className={styles.estimate}>
            <div>
              <dt>{newest.saved.minor > 0 ? `Estimated tax saved, ${newest.year}` : `Estimated tax, ${newest.year}`}</dt>
              <dd className={styles.big}>{dollars(newest.saved.minor > 0 ? newest.saved.minor : newest.tax.minor)}</dd>
            </div>
            <div>
              <dt>Short term</dt>
              <dd>
                {dollars(newest.taxed_short.minor)} at {shortRate}%
              </dd>
            </div>
            <div>
              <dt>Long term</dt>
              <dd>
                {dollars(newest.taxed_long.minor)} at {longRate}%
              </dd>
            </div>
          </dl>
          <div className={styles.scroll}>
            <table className={tableStyles.table}>
              <caption className={tableStyles.caption}>Estimated tax by year sold</caption>
              <thead>
                <tr>
                  <Heading align="left">Sold in</Heading>
                  <Heading>Short term</Heading>
                  <Heading>Long term</Heading>
                  <Heading>Estimated tax</Heading>
                  <Heading>Trades</Heading>
                </tr>
              </thead>
              <tbody>
                {taxes.map((year) => (
                  <tr key={year.year}>
                    <th scope="row" className={tableStyles.cell} data-align="left">
                      {year.year}
                    </th>
                    <Cell>
                      <SignedMoney amount={year.short_gain} />
                    </Cell>
                    <Cell>
                      <SignedMoney amount={year.long_gain} />
                    </Cell>
                    <Cell>{yearTax(year)}</Cell>
                    <Cell>{year.trades}</Cell>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <TaxNotes taxes={taxes} />
        </>
      ) : (
        <p className={styles.quiet}>No Brokerage trades sold yet.</p>
      )}
    </Panel>
  );
}

/** A loss carried into the next year, and trades left out for want of a cost. */
function TaxNotes({ taxes }: { taxes: YearTax[] }) {
  const notes = taxes.flatMap((year) => [
    ...(year.carried_out.minor > 0
      ? [`${dollars(year.carried_out.minor)} of loss carried from ${year.year} into ${year.year + 1}.`]
      : []),
    ...(year.left_out > 0 ? [`${year.year}: ${plural(year.left_out, "trade")} without a cost left out.`] : []),
  ]);
  if (notes.length === 0) return null;
  return (
    <ul className={styles.notes} aria-label="Notes on the tax">
      {notes.map((note) => (
        <li key={note}>{note}</li>
      ))}
    </ul>
  );
}

function Soon({ trades }: { trades: Trades }) {
  return (
    <Panel title="Long term soon" note="brokerage, held under a year">
      {trades.soon.length === 0 ? (
        <p className={styles.quiet}>None in the next 90 days.</p>
      ) : (
        <div className={styles.scroll}>
          <table className={tableStyles.table}>
            <caption className={tableStyles.caption}>Lots that become long term in the next 90 days</caption>
            <thead>
              <tr>
                <Heading align="left">Symbol</Heading>
                <Heading align="left">Long term from</Heading>
                <Heading>Gain</Heading>
                <Heading>Tax now</Heading>
                <Heading>Tax then</Heading>
              </tr>
            </thead>
            <tbody>
              {trades.soon.map((lot) => (
                <tr key={`${lot.account.id} ${lot.symbol} ${lot.bought}`}>
                  <th scope="row" className={tableStyles.cell} data-align="left">
                    {lot.symbol ?? "not known"}
                  </th>
                  <Cell align="left">{formatDay(lot.long_term_from)}</Cell>
                  <Cell>
                    <SignedMoney amount={lot.gain} />
                  </Cell>
                  <Cell>{dollars(lot.tax_now.minor)}</Cell>
                  <Cell>{dollars(lot.tax_then.minor)}</Cell>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}

function ByGroup({ trades }: { trades: Trades }) {
  const { figures } = trades;
  const noteFor = trades.sold === "last-2-years" ? "last 2 years" : `sold in ${trades.sold}`;
  const row = (count: number, withGain: number, gain: Amount, average: number | null, days: number | null) => (
    <>
      <Cell>{count}</Cell>
      <Cell>{withGain}</Cell>
      <Cell>
        <SignedMoney amount={gain} />
      </Cell>
      <Cell>{average === null ? "" : <SignedPercent value={average} />}</Cell>
      <Cell>{days === null ? "" : heldFor(days)}</Cell>
    </>
  );
  // The average return of every trade shown that has one.
  const returns = trades.trades.flatMap((trade) => (trade.return === null ? [] : [trade.return]));
  const average =
    returns.length === 0 ? null : Math.round((returns.reduce((sum, value) => sum + value, 0) / returns.length) * 10) / 10;
  return (
    <Panel title="By group" note={noteFor}>
      <div className={styles.scroll}>
        <table className={tableStyles.table}>
          <caption className={tableStyles.caption}>Trades by term and by kind of account</caption>
          <thead>
            <tr>
              <Heading align="left">{""}</Heading>
              <Heading>Trades</Heading>
              <Heading>With a gain</Heading>
              <Heading>Gain</Heading>
              <Heading>Average return</Heading>
              <Heading>Held</Heading>
            </tr>
          </thead>
          <tbody>
            {trades.groups.map((group) => (
              <tr key={group.name}>
                <th scope="row" className={tableStyles.cell} data-align="left">
                  {group.name}
                </th>
                {row(group.count, group.with_gain, group.gain, group.average_return, group.average_days)}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr data-total="true">
              <th scope="row" className={tableStyles.cell} data-align="left">
                All trades
              </th>
              {row(figures.count, figures.with_gain, figures.gain, average, figures.average_days)}
            </tr>
          </tfoot>
        </table>
      </div>
    </Panel>
  );
}

/** The columns of Trades sold, in order: what sorts them, their name and their side. */
const SOLD_COLUMNS: [TradesColumn, string, "left" | "right"][] = [
  ["symbol", "Symbol", "left"],
  ["account", "Account", "left"],
  ["bought", "Bought", "left"],
  ["sold", "Sold", "left"],
  ["held", "Held", "right"],
  ["shares", "Shares", "right"],
  ["paid", "Paid", "right"],
  ["sold_for", "Sold for", "right"],
  ["gain", "Gain", "right"],
  ["return", "Gain %", "right"],
  ["term", "Term", "left"],
];

/** Words sort A to Z first; dates, time held and every number start with the newest or largest. */
const FIRST_ORDER: Record<TradesColumn, SortOrder> = {
  symbol: "asc",
  account: "asc",
  bought: "desc",
  sold: "desc",
  held: "desc",
  shares: "desc",
  paid: "desc",
  sold_for: "desc",
  gain: "desc",
  return: "desc",
  term: "asc",
};

/** What a trade is sorted by in a column; null when it has no value, which sorts last either way. */
function sortKey(trade: Trade, column: TradesColumn): string | number | null {
  switch (column) {
    case "symbol":
      return tradeName(trade).toLowerCase();
    case "account":
      return trade.account.name.toLowerCase();
    case "bought":
      return trade.bought;
    case "sold":
      return trade.sold;
    case "held":
      return trade.days_held;
    case "shares":
      return Number(trade.shares);
    case "paid":
      return trade.paid?.minor ?? null;
    case "sold_for":
      return trade.sold_for.minor;
    case "gain":
      return trade.gain?.minor ?? null;
    case "return":
      return trade.return;
    case "term":
      return termWords(trade.term);
  }
}

/** The trades in the order chosen (requirement 12.57); equal values stay newest sold first. */
function sortedTrades(list: Trade[], column: TradesColumn, order: SortOrder): Trade[] {
  const way = order === "asc" ? 1 : -1;
  return [...list].sort((one, other) => {
    const a = sortKey(one, column);
    const b = sortKey(other, column);
    if (a === null || b === null) return a === b ? 0 : a === null ? 1 : -1;
    if (a !== b) return (a < b ? -1 : 1) * way;
    return one.sold < other.sold ? 1 : one.sold > other.sold ? -1 : 0;
  });
}

/** A search, a gain choice or a sort is set (requirement 12.58). */
const isNarrowed = (narrow: TradesNarrowing) =>
  narrow.q !== "" ||
  narrow.gain !== "any" ||
  narrow.sort !== TRADES_UNNARROWED.sort ||
  narrow.order !== TRADES_UNNARROWED.order;

/** The Gain heading's menu: what to show, how to sort, and a Clear that undoes the gain choice. */
function gainMenu(narrow: TradesNarrowing, onNarrow: (narrow: TradesNarrowing) => void, close: () => void) {
  // Each choice closes the menu, so the list is seen at once.
  const show = (gain: TradesNarrowing["gain"]) => {
    onNarrow({ ...narrow, gain });
    close();
  };
  const sort = (order: SortOrder) => {
    onNarrow({ ...narrow, sort: "gain", order });
    close();
  };
  const clear = () => {
    const byGain = narrow.sort === "gain";
    onNarrow({
      ...narrow,
      gain: "any",
      sort: byGain ? TRADES_UNNARROWED.sort : narrow.sort,
      order: byGain ? TRADES_UNNARROWED.order : narrow.order,
    });
    close();
  };
  return (
    <>
      <MenuGroup label="Show">
        <MenuChoice checked={narrow.gain === "gains"} onChoose={() => show("gains")}>
          Gains
        </MenuChoice>
        <MenuChoice checked={narrow.gain === "losses"} onChoose={() => show("losses")}>
          Losses
        </MenuChoice>
        <MenuChoice checked={narrow.gain === "any"} onChoose={() => show("any")}>
          Any
        </MenuChoice>
      </MenuGroup>
      <MenuGroup label="Sort">
        <MenuChoice checked={narrow.sort === "gain" && narrow.order === "desc"} onChoose={() => sort("desc")}>
          Largest gain first
        </MenuChoice>
        <MenuChoice checked={narrow.sort === "gain" && narrow.order === "asc"} onChoose={() => sort("asc")}>
          Largest loss first
        </MenuChoice>
      </MenuGroup>
      <div className={styles.menuEnd}>
        <Button compact onClick={clear}>
          Clear
        </Button>
      </div>
    </>
  );
}

function TradesSold({
  trades,
  narrow,
  onNarrow,
}: {
  trades: Trades;
  narrow: TradesNarrowing;
  onNarrow: (narrow: TradesNarrowing) => void;
}) {
  const list = sortedTrades(trades.trades, narrow.sort, narrow.order);
  const sortedBy = (column: TradesColumn) => (narrow.sort === column ? narrow.order : null);
  const choose = (column: TradesColumn) =>
    onNarrow({
      ...narrow,
      sort: column,
      order: narrow.sort === column ? (narrow.order === "asc" ? "desc" : "asc") : FIRST_ORDER[column],
    });
  const beside = isNarrowed(narrow) && (
    <span className={styles.count}>
      <span>
        <strong>{trades.figures.count}</strong> of {trades.of}
      </span>
      <Button kind="link" onClick={() => onNarrow(TRADES_UNNARROWED)}>
        Clear all
      </Button>
    </span>
  );
  return (
    <Panel title="Trades sold" note="gains matched first in, first out" beside={beside}>
      {list.length === 0 ? (
        <p className={styles.quiet}>{narrow.q !== "" || narrow.gain !== "any" ? "No trades match." : "No trades sold with these choices."}</p>
      ) : (
        <div className={`${styles.scroll} ${styles.soldScroll}`}>
          <table className={tableStyles.table}>
            <caption className={tableStyles.caption}>Each trade sold, newest first</caption>
            <thead>
              <tr>
                {SOLD_COLUMNS.map(([column, name, align]) => (
                  <th
                    key={column}
                    scope="col"
                    className={tableStyles.heading}
                    data-align={align}
                    aria-sort={ariaSort(sortedBy(column))}
                  >
                    {column === "gain" ? (
                      <ColumnHeading
                        label={name}
                        sorted={sortedBy(column)}
                        filtered={narrow.gain !== "any"}
                        menu={(close) => gainMenu(narrow, onNarrow, close)}
                      />
                    ) : (
                      <ColumnHeading label={name} sorted={sortedBy(column)} onSort={() => choose(column)} />
                    )}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {list.map((trade) => (
                <tr key={`${trade.account.id} ${tradeName(trade)} ${trade.bought} ${trade.sold}`}>
                  <th scope="row" className={tableStyles.cell} data-align="left" title={trade.name}>
                    {tradeName(trade)}
                  </th>
                  <Cell align="left">
                    <AccountName account={trade.account} />
                  </Cell>
                  <Cell align="left">{trade.before ? `before ${formatDay(trade.bought)}` : formatDay(trade.bought)}</Cell>
                  <Cell align="left">{formatDay(trade.sold)}</Cell>
                  <Cell>{heldFor(trade.days_held)}</Cell>
                  <Cell>{trade.shares}</Cell>
                  <Cell>{trade.paid ? dollars(trade.paid.minor) : <span className={styles.quiet}>not known</span>}</Cell>
                  <Cell>{dollars(trade.sold_for.minor)}</Cell>
                  <Cell>
                    <SignedMoney amount={trade.gain} />
                  </Cell>
                  <Cell>{trade.return === null ? "" : <SignedPercent value={trade.return} />}</Cell>
                  <Cell align="left">{termWords(trade.term)}</Cell>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr data-total="true">
                <th scope="row" className={tableStyles.cell} data-align="left">
                  Total
                </th>
                {Array.from({ length: 5 }, (_, index) => (
                  <Cell key={index} />
                ))}
                <Cell>{dollars(trades.total.paid.minor)}</Cell>
                <Cell>{dollars(trades.total.sold_for.minor)}</Cell>
                <Cell>
                  <SignedMoney amount={trades.total.gain} />
                </Cell>
                <Cell />
                <Cell />
              </tr>
            </tfoot>
          </table>
        </div>
      )}
    </Panel>
  );
}

export function TradesScreen({ trades, narrow = TRADES_UNNARROWED, onNarrow = () => {} }: TradesScreenProps) {
  return (
    <div className={styles.stack}>
      <Figures trades={trades} />
      <div className={styles.chartAndStack}>
        <EachTrade trades={trades} narrow={narrow} />
        <div className={styles.stack}>
          <Taxes trades={trades} />
          <Soon trades={trades} />
          <ByGroup trades={trades} />
        </div>
      </div>
      <TradesSold trades={trades} narrow={narrow} onNarrow={onNarrow} />
    </div>
  );
}
