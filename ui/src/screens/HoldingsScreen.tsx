// Investments, Holdings (requirements 10.15 and 12.30 to 12.32; mock-up round 6 A).
// Every holding rolled up across the accounts chosen, with the totals across the
// top. A holding's symbol opens its row in place, one at a time: its average
// paid, its gain by term, its price over 24 months with the buys, and its lots
// by account. By account lists each account's holdings under its name instead.

import type { ReactNode } from "react";

import type { AccountChoice, Holding, HoldingKind, KindColumn, HoldingRow, Holdings, HoldingsBy, InvestmentAccount, Lot } from "../api/client";
import tableStyles from "../components/DataTable.module.css";
import { FigureRow } from "../components/FigureRow";
import { Panel } from "../components/Panel";
import { Switch } from "../components/Switch";
import { PriceChart } from "../charts/PriceChart";
import { ChartBox } from "../charts/ChartBox";
import { GainBars, ROW_LEAST } from "../charts/GainBars";
import { Sparkline } from "../charts/Sparkline";
import { colorVar } from "../charts/theme";
import type { ColorToken } from "../tokens/tokens";
import { formatDay } from "../format/dates";
import { formatDecimal, formatPrice } from "../format/money";
import styles from "./investments.module.css";
import whatStyles from "./HoldingsScreen.module.css";
import {
  AccountName,
  AccountTypeChoice,
  dollars,
  percentText,
  SignedMoney,
  SignedPercent,
  termWords,
} from "./investmentParts";
import { NotGiven } from "./views";

export interface HoldingsScreenProps {
  holdings: Holdings;
  /** The holding whose row is open, if one is. */
  openedId?: number | null;
  /** The opened holding's detail, once it has come. */
  opened?: Holding | null;
  /** Open a holding's row, or with null close it. */
  onOpen?: (securityId: number | null) => void;
}

const BY_OPTIONS = [
  { id: "holding", label: "By holding" },
  { id: "account", label: "By account" },
] as const;

/** The views row's choices: All, Retirement or Brokerage, and By holding or By account. */
export function HoldingsChoice({
  accounts,
  by,
  onAccounts,
  onBy,
}: {
  accounts: AccountChoice;
  by: HoldingsBy;
  onAccounts: (choice: AccountChoice) => void;
  onBy: (by: HoldingsBy) => void;
}) {
  return (
    <span className={styles.controls}>
      <AccountTypeChoice value={accounts} onChange={onAccounts} />
      <Switch label="Rows" options={BY_OPTIONS} value={by} onChange={onBy} />
    </span>
  );
}

function Chevron({ open }: { open: boolean }) {
  return (
    <svg className={styles.chevron} width="8" height="8" viewBox="0 0 8 8" aria-hidden="true">
      <path d={open ? "M0 2 L8 2 L4 7 Z" : "M2 0 L7 4 L2 8 Z"} fill="currentColor" />
    </svg>
  );
}

/** A share of the whole, as a whole percentage. */
function shareOf(part: number | undefined, whole: number): string {
  return part === undefined || whole === 0 ? "" : `${Math.round((part * 100) / whole)}%`;
}

/** Exact decimal texts added without rounding: "160", "2.73" and "2.836" make "165.566". */
export function addDecimals(texts: string[]): string {
  const places = Math.max(0, ...texts.map((text) => (text.split(".")[1] ?? "").length));
  const scaled = texts.reduce((sum, text) => {
    const [whole, fraction = ""] = text.replace("-", "").split(".");
    const units = BigInt(whole + fraction.padEnd(places, "0"));
    return sum + (text.startsWith("-") ? -units : units);
  }, 0n);
  const digits = (scaled < 0n ? -scaled : scaled).toString().padStart(places + 1, "0");
  const whole = digits.slice(0, digits.length - places);
  const fraction = places ? digits.slice(-places).replace(/0+$/, "") : "";
  return `${scaled < 0n ? "-" : ""}${whole}${fraction ? `.${fraction}` : ""}`;
}

const sumMinor = (amounts: ({ minor: number } | null)[]) => amounts.reduce((sum, amount) => sum + (amount?.minor ?? 0), 0);

function Figures({ holdings }: { holdings: Holdings }) {
  const { figures, rows } = holdings;
  const accounts = new Set(rows.flatMap((row) => row.accounts.map((account) => account.id)));
  const before = figures.change ? figures.value.minor - figures.change.minor : 0;
  const largest = figures.largest;
  return (
    <FigureRow
      noWrap
      figures={[
        {
          label: "Value",
          value: dollars(figures.value.minor),
          note: `${rows.length} ${rows.length === 1 ? "holding" : "holdings"} in ${accounts.size} ${accounts.size === 1 ? "account" : "accounts"}`,
        },
        {
          label: "Gain",
          value: <SignedMoney amount={figures.gain} />,
          note: figures.paid
            ? `on ${dollars(figures.paid.minor)} paid${figures.lots_without_cost ? `, ${figures.lots_without_cost} lots without a cost left out` : ""}`
            : undefined,
        },
        {
          label: "Today",
          value: <SignedMoney amount={figures.change} />,
          note: figures.change && before ? percentText((figures.change.minor * 100) / before) : "since the previous close",
        },
        {
          label: "Largest",
          value: largest ? (largest.symbol ?? largest.name) : "none",
          note: largest?.share !== null && largest ? `${Math.round(largest.share!)}% of the total` : undefined,
        },
      ]}
    />
  );
}

/** A lot's paid price per share, from what it cost in all. */
function perShare(lot: Lot): string {
  if (!lot.cost) return "";
  return formatPrice((lot.cost.minor / Number(lot.shares) / 100).toFixed(2), lot.cost.currency);
}

function Lots({ holding }: { holding: Holding }) {
  return (
    <table className={tableStyles.table}>
      <caption className={tableStyles.caption}>Lots of {holding.symbol ?? holding.name} by account</caption>
      <thead>
        <tr>
          {["Account and lot", "Shares", "Paid", "Value", "Gain", "Term"].map((header, index) => (
            <th
              key={header}
              scope="col"
              className={tableStyles.heading}
              data-align={index === 0 || index === 5 ? "left" : "right"}
            >
              {header}
            </th>
          ))}
        </tr>
      </thead>
      {holding.groups.map(({ account, lots }) => (
        <tbody key={account.id}>
          <tr className={styles.groupRow}>
            <th scope="rowgroup" className={tableStyles.cell} data-align="left">
              <AccountName account={account} />
            </th>
            <td className={tableStyles.cell} data-align="right">
              {formatDecimal(addDecimals(lots.map((lot) => lot.shares)))}
            </td>
            <td className={tableStyles.cell} data-align="right">
              {dollars(sumMinor(lots.map((lot) => lot.cost)))}
            </td>
            <td className={tableStyles.cell} data-align="right">
              {dollars(sumMinor(lots.map((lot) => lot.value)))}
            </td>
            <td className={tableStyles.cell} data-align="right">
              <SignedMoney amount={{ minor: sumMinor(lots.map((lot) => lot.gain)), currency: "USD" }} />
            </td>
            <td className={tableStyles.cell} />
          </tr>
          {lots.map((lot) => (
            <tr key={`${lot.opened} ${lot.before}`}>
              <th scope="row" className={tableStyles.cell} data-align="left">
                <span className={styles.inGroup}>{lot.before ? `before ${formatDay(lot.opened)}` : formatDay(lot.opened)}</span>
              </th>
              <td className={tableStyles.cell} data-align="right">
                {formatDecimal(lot.shares)}
              </td>
              <td className={tableStyles.cell} data-align="right">
                {lot.cost ? perShare(lot) : <NotGiven text="not known" />}
              </td>
              <td className={tableStyles.cell} data-align="right">
                {lot.value ? dollars(lot.value.minor) : ""}
              </td>
              <td className={tableStyles.cell} data-align="right">
                <SignedMoney amount={lot.gain} />
              </td>
              <td className={tableStyles.cell} data-align="left">
                {termWords(lot.term)}
              </td>
            </tr>
          ))}
        </tbody>
      ))}
    </table>
  );
}

function Opened({ holding }: { holding: Holding }) {
  const byAccount = new Map(holding.groups.map(({ account }) => [account.id, account.name]));
  return (
    <>
      <dl className={styles.openedFacts}>
        <div>
          <dt>Shares</dt>
          <dd className="figures">{formatDecimal(holding.shares)}</dd>
        </div>
        <div>
          <dt>Price</dt>
          <dd className="figures">{holding.price ? formatPrice(holding.price, "USD") : "not known"}</dd>
        </div>

        <div>
          <dt>Average paid</dt>
          <dd className="figures" title={holding.average_paid ?? undefined}>
            {holding.average_paid ? formatPrice(Number(holding.average_paid).toFixed(2), "USD") : "not known"}
          </dd>
        </div>
        <div>
          <dt>Short-term gain</dt>
          <dd className="figures">
            <SignedMoney amount={holding.gain_by_term.short} />
          </dd>
        </div>
        <div>
          <dt>Long-term gain</dt>
          <dd className="figures">
            <SignedMoney amount={holding.gain_by_term.long} />
          </dd>
        </div>
        <div>
          <dt>No-tax gain</dt>
          <dd className="figures">
            <SignedMoney amount={holding.gain_by_term["no tax"]} />
          </dd>
        </div>
      </dl>
      <div className={styles.sideBySide}>
        {holding.prices.length > 1 ? (
          <ChartBox height={230} fallbackWidth={560}>
            {(size) => (
              <PriceChart
                {...size}
                title={`${holding.symbol ?? holding.name} over 24 months`}
                prices={holding.prices.map(({ on, close }) => ({ day: on, close: Number(close) }))}
                buys={holding.buys
                  .filter((buy) => buy.price !== null)
                  .map((buy) => ({
                    day: buy.on,
                    price: Number(buy.price),
                    what: `${formatDecimal(buy.shares)} shares in ${byAccount.get(buy.account_id) ?? "an account"}`,
                  }))}
                average={holding.average_paid ? Number(holding.average_paid) : null}
                formatTick={(value) => `$${Math.round(value)}`}
                formatValue={(value) => formatPrice(value.toFixed(2), "USD")}
              />
            )}
          </ChartBox>
        ) : (
          <p className={styles.quiet}>No prices held for this holding.</p>
        )}
        <Lots holding={holding} />
      </div>
    </>
  );
}

interface Line {
  row: HoldingRow;
  /** Shown under an account, in By account. */
  inGroup: boolean;
}

/** A share as its percentage and a plain bar beside it (not a chart): the biggest share
 * on the screen has the full length and the others are in proportion to it. */
function ShareCell({ part, whole, most, kind }: { part: number | undefined; whole: number; most: number; kind?: "cash" }) {
  if (part === undefined || whole === 0) return null;
  return (
    <span className={styles.shareCell}>
      <span className={styles.shareText}>{Math.round((part * 100) / whole)}%</span>
      <span className={styles.shareTrack} aria-hidden="true">
        <span
          className={styles.shareBar}
          data-share-bar={kind ?? ""}
          style={{ width: `${most > 0 ? Math.max(0, Math.min(100, Math.round((part * 100) / most))) : 0}%` }}
        />
      </span>
    </span>
  );
}

const KIND_NAMES: Record<HoldingKind, string> = {
  cash: "Cash",
  us_stocks: "US stocks",
  international_stocks: "International stocks",
  single_stocks: "Single stocks",
  bonds: "Bonds",
  funds: "Funds",
  other: "Other",
};

// Cash is quiet; the others take the categories' colours.
const KIND_COLORS: Record<HoldingKind, ColorToken> = {
  cash: "mark-muted",
  us_stocks: "category-1",
  international_stocks: "category-7",
  single_stocks: "category-3",
  bonds: "category-2",
  funds: "category-6",
  other: "category-5",
};

const COLUMN_NAMES: Record<AccountChoice, string> = { all: "All", retirement: "Retirement", brokerage: "Brokerage" };

const percent = (share: number | null) => (share === null ? "" : `${Math.round(share)}%`);

/** Each holding's gain since it was bought, largest first, as bars. */
function GainByHolding({ rows }: { rows: HoldingRow[] }) {
  const bars = rows
    .filter((row) => row.gain !== null)
    .map((row) => ({ label: row.symbol ?? row.name, value: row.gain!.minor }))
    .sort((a, b) => b.value - a.value);
  return (
    <Panel title="Gain by holding" note="since bought">
      {bars.length === 0 ? (
        <p className={styles.quiet}>No gains to show.</p>
      ) : (
        <ChartBox height={Math.max(120, bars.length * ROW_LEAST)} fallbackWidth={560} grow="window">
          {(size) => (
            <GainBars
              title="Gain by holding"
              bars={bars}
              formatValue={(minor) => `${minor < 0 ? "-" : "+"}${dollars(Math.abs(minor))}`}
              {...size}
            />
          )}
        </ChartBox>
      )}
    </Panel>
  );
}

/** What the value is in, as one bar and one group of table columns for each account choice. */
function WhatItIsIn({ columns }: { columns: KindColumn[] }) {
  // Every column lists its kinds in the first column's order.
  const order = columns[0]?.kinds.map((each) => each.kind) ?? [];
  return (
    <Panel title="What it is in" note="share of the value">
      <div className={whatStyles.bars}>
        {columns.map((column) => {
          const whole = column.kinds.reduce((sum, each) => sum + each.value.minor, 0);
          const name = COLUMN_NAMES[column.type];
          const label = `${name}: ${column.kinds
            .filter((each) => each.value.minor > 0)
            .map((each) => `${KIND_NAMES[each.kind]} ${percent(each.share)}`)
            .join(", ")}`;
          return (
            <div key={column.type} className={whatStyles.barRow}>
              <span className={whatStyles.barName}>{name}</span>
              <div className={whatStyles.bar} role="img" aria-label={label}>
                {column.kinds
                  .filter((each) => each.value.minor > 0)
                  .map((each) => (
                    <span
                      key={each.kind}
                      data-kind={each.kind}
                      className={whatStyles.segment}
                      style={{ flexGrow: each.value.minor / (whole || 1), background: colorVar(KIND_COLORS[each.kind]) }}
                    />
                  ))}
              </div>
            </div>
          );
        })}
      </div>
      <table className={tableStyles.table}>
        <caption className={tableStyles.caption}>What it is in</caption>
        <thead>
          <tr>
            <th scope="col" rowSpan={2} className={tableStyles.heading} data-align="left">
              Kind
            </th>
            {columns.map((column) => (
              <th key={column.type} scope="colgroup" colSpan={2} className={tableStyles.heading} data-align="right">
                {COLUMN_NAMES[column.type]} {dollars(column.value.minor)}
              </th>
            ))}
          </tr>
          <tr>
            {columns.flatMap((column) => [
              <th key={`${column.type} value`} scope="col" className={tableStyles.heading} data-align="right">
                Value
              </th>,
              <th key={`${column.type} share`} scope="col" className={tableStyles.heading} data-align="right">
                Share
              </th>,
            ])}
          </tr>
        </thead>
        <tbody>
          {order.map((kind) => (
            <tr key={kind} className={tableStyles.row}>
              <th scope="row" className={tableStyles.cell} data-align="left">
                <span className={styles.swatch} style={{ background: colorVar(KIND_COLORS[kind]) }} aria-hidden="true" />
                {KIND_NAMES[kind]}
              </th>
              {columns.flatMap((column) => {
                const each = column.kinds.find((one) => one.kind === kind);
                const here = each && each.value.minor > 0 ? each : null;
                return [
                  <td key={`${column.type} value`} className={tableStyles.cell} data-align="right">
                    {here ? dollars(here.value.minor) : ""}
                  </td>,
                  <td key={`${column.type} share`} className={tableStyles.cell} data-align="right">
                    {here ? percent(here.share) : ""}
                  </td>,
                ];
              })}
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr data-total="true">
            <th scope="row" className={tableStyles.cell} data-align="left">
              Total
            </th>
            {columns.flatMap((column) => [
              <td key={`${column.type} value`} className={tableStyles.cell} data-align="right">
                {dollars(column.value.minor)}
              </td>,
              <td key={`${column.type} share`} className={tableStyles.cell} data-align="right">
                100%
              </td>,
            ])}
          </tr>
        </tfoot>
      </table>
    </Panel>
  );
}

export function HoldingsScreen({ holdings, openedId = null, opened = null, onOpen }: HoldingsScreenProps) {
  const { figures } = holdings;
  const whole = figures.value.minor;
  const byAccount = holdings.by === "account";
  const headers = byAccount
    ? ["Symbol", "Name", "Value", "Gain", "Gain %", "2 years", "Share"]
    : ["Symbol", "Name", "Accounts", "Value", "Gain", "Gain %", "2 years", "Share"];
  const span = headers.length;
  const leftColumns = byAccount ? 2 : 3;
  // The biggest holding or cash, the length every share bar is measured against.
  const most = Math.max(
    0,
    figures.cash.minor,
    ...(byAccount ? holdings.groups.flatMap((group) => [group.cash.minor, ...group.rows.map((row) => row.value?.minor ?? 0)]) : []),
    ...holdings.rows.map((row) => row.value?.minor ?? 0),
  );

  if (holdings.rows.length === 0 && figures.cash.minor === 0) {
    return (
      <div className={styles.stack}>
        <Figures holdings={holdings} />
        <Panel title="Holdings">
          <p>No holdings in these accounts.</p>
        </Panel>
      </div>
    );
  }

  const cell = (align: "left" | "right", content: ReactNode, key?: string) => (
    <td key={key} className={tableStyles.cell} data-align={align}>
      {content}
    </td>
  );

  const holdingRow = ({ row, inGroup }: Line, key: string) => {
    const isOpen = !byAccount && row.security_id === openedId;
    const symbol = row.symbol ?? <NotGiven />;
    return [
      <tr
        key={key}
        className={tableStyles.row}
        aria-current={isOpen ? "true" : undefined}
        data-choosable={onOpen && !byAccount ? "" : undefined}
        onClick={
          onOpen && !byAccount
            ? (event) => {
                // A click on the button, a link or a field is left to it, so nothing fires twice.
                if ((event.target as HTMLElement).closest("button, a, input, select, textarea, label")) return;
                onOpen(isOpen ? null : row.security_id);
              }
            : undefined
        }
      >
        <th scope="row" className={tableStyles.cell} data-align="left">
          {onOpen && !byAccount ? (
            <button
              type="button"
              className={styles.open}
              aria-expanded={isOpen}
              aria-label={`${isOpen ? "Close" : "Open"} ${row.symbol ?? row.name}`}
              onClick={() => onOpen(isOpen ? null : row.security_id)}
            >
              <Chevron open={isOpen} />
              {symbol}
            </button>
          ) : (
            <span className={inGroup ? styles.inGroup : undefined}>{symbol}</span>
          )}
        </th>
        {cell("left", row.name)}
        {!byAccount && cell("left", row.accounts.map((account) => account.name).join(", "))}
        {cell("right", row.value ? dollars(row.value.minor) : <NotGiven text="not known" />)}
        {cell("right", <SignedMoney amount={row.gain} />)}
        {cell("right", <SignedPercent value={row.gain_ratio} />)}
        {cell(
          "left",
          row.line.length > 1 ? (
            <Sparkline values={row.line.map(({ close }) => Number(close))} />
          ) : (
            <span className={styles.quiet}>no prices</span>
          ),
        )}
        {cell("left", <ShareCell part={row.value?.minor} whole={whole} most={most} />)}
      </tr>,
      isOpen && (
        <tr key={`${key} opened`} className={styles.opened}>
          <td colSpan={span}>
            {opened && opened.security_id === row.security_id ? <Opened holding={opened} /> : <p className={styles.quiet}>Reading…</p>}
          </td>
        </tr>
      ),
    ];
  };

  const cashRow = (cash: number, holders: string, key: string, inGroup = false) =>
    cash !== 0 && (
      <tr key={key} className={tableStyles.row}>
        <th scope="row" className={tableStyles.cell} data-align="left">
          <span className={inGroup ? styles.inGroup : undefined}>Cash</span>
        </th>
        {cell("left", <span className={styles.quiet}>held in the accounts</span>)}
        {!byAccount && cell("left", holders)}
        {cell("right", dollars(cash))}
        {cell("right", "")}
        {cell("right", "")}
        {cell("left", "")}
        {cell("left", <ShareCell part={cash} whole={whole} most={most} kind="cash" />)}
      </tr>
    );

  const groupRow = (account: InvestmentAccount, rows: HoldingRow[], total: number) => {
    const gain = sumMinor(rows.map((row) => row.gain));
    const paid = sumMinor(rows.map((row) => row.paid));
    return (
      <tr key={`account ${account.id}`} className={`${tableStyles.row} ${styles.groupRow}`}>
        <th scope="rowgroup" colSpan={leftColumns} className={tableStyles.cell} data-align="left">
          <AccountName account={account} />
        </th>
        {cell("right", dollars(total))}
        {cell("right", <SignedMoney amount={{ minor: gain, currency: "USD" }} />)}
        {cell("right", <SignedPercent value={paid ? Math.round((gain * 1000) / paid) / 10 : null} />)}
        {cell("left", "")}
        {cell("left", shareOf(total, whole))}
      </tr>
    );
  };

  const accountCount = new Set(holdings.rows.flatMap((row) => row.accounts.map((account) => account.id))).size;

  return (
    <div className={styles.stack}>
      <Figures holdings={holdings} />
      <Panel title="Holdings" note={byAccount ? "by account" : "rolled up across accounts"}>
        <div className={styles.scroll}>
          <table className={tableStyles.table}>
            <caption className={tableStyles.caption}>
              {byAccount ? "Holdings by account" : "Holdings rolled up across accounts"}
            </caption>
            <thead>
              <tr>
                {headers.map((header, index) => (
                  <th
                    key={header}
                    scope="col"
                    className={tableStyles.heading}
                    data-align={index < leftColumns || index >= span - 2 ? "left" : "right"}
                  >
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {byAccount
                ? holdings.groups.flatMap((group) => [
                    groupRow(group.account, group.rows, group.total.minor),
                    ...group.rows.flatMap((row) => holdingRow({ row, inGroup: true }, `${group.account.id} ${row.security_id}`)),
                    cashRow(group.cash.minor, "", `${group.account.id} cash`, true),
                  ])
                : [
                    ...holdings.rows.flatMap((row) => holdingRow({ row, inGroup: false }, String(row.security_id))),
                    cashRow(figures.cash.minor, accountCount === 1 ? "1 account" : `all ${accountCount}`, "cash"),
                  ]}
            </tbody>
            <tfoot>
              <tr data-total="true">
                <th scope="row" colSpan={leftColumns} className={tableStyles.cell} data-align="left">
                  Total
                </th>
                {cell("right", dollars(whole))}
                {cell("right", <SignedMoney amount={figures.gain} />)}
                {cell("right", <SignedPercent value={figures.gain_ratio} />)}
                {cell("left", "")}
                {cell("left", "100%")}
              </tr>
            </tfoot>
          </table>
        </div>
      </Panel>
      <div className={whatStyles.stack}>
        <GainByHolding rows={holdings.rows} />
        <WhatItIsIn columns={figures.what_it_is_in} />
      </div>
    </div>
  );
}
