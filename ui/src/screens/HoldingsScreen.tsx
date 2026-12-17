// Investments, Holdings (requirements 10.15 and 12.30 to 12.32; mock-up round 6 A).
// Every holding rolled up across the accounts chosen, with the totals across the
// top. A holding's symbol opens its row in place, one at a time: its average
// paid, its gain by term, its price over 24 months with the buys, and its lots
// by account. By account lists each account's holdings under its name instead.

import type { ReactNode } from "react";

import type { AccountChoice, Holding, HoldingRow, Holdings, HoldingsBy, InvestmentAccount, Lot } from "../api/client";
import tableStyles from "../components/DataTable.module.css";
import { FigureRow } from "../components/FigureRow";
import { Panel } from "../components/Panel";
import { Switch } from "../components/Switch";
import { PriceChart } from "../charts/PriceChart";
import { ChartBox } from "../charts/ChartBox";
import { formatDay } from "../format/dates";
import { formatDecimal, formatPrice } from "../format/money";
import styles from "./investments.module.css";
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

export function HoldingsScreen({ holdings, openedId = null, opened = null, onOpen }: HoldingsScreenProps) {
  const { figures } = holdings;
  const whole = figures.value.minor;
  const byAccount = holdings.by === "account";
  const headers = byAccount
    ? ["Symbol", "Name", "Shares", "Price", "Value", "Gain", "Gain %", "Share"]
    : ["Symbol", "Name", "Accounts", "Shares", "Price", "Value", "Gain", "Gain %", "Share"];
  const span = headers.length;
  const leftColumns = byAccount ? 2 : 3;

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
        {cell("right", formatDecimal(row.shares))}
        {cell("right", row.price ? formatPrice(row.price, "USD") : <NotGiven text="not known" />)}
        {cell("right", row.value ? dollars(row.value.minor) : <NotGiven text="not known" />)}
        {cell("right", <SignedMoney amount={row.gain} />)}
        {cell("right", <SignedPercent value={row.gain_ratio} />)}
        {cell("right", shareOf(row.value?.minor, whole))}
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
        {cell("right", "")}
        {cell("right", "")}
        {cell("right", dollars(cash))}
        {cell("right", "")}
        {cell("right", "")}
        {cell("right", shareOf(cash, whole))}
      </tr>
    );

  const groupRow = (account: InvestmentAccount, rows: HoldingRow[], total: number) => {
    const gain = sumMinor(rows.map((row) => row.gain));
    const paid = sumMinor(rows.map((row) => row.paid));
    return (
      <tr key={`account ${account.id}`} className={`${tableStyles.row} ${styles.groupRow}`}>
        <th scope="rowgroup" colSpan={leftColumns + 2} className={tableStyles.cell} data-align="left">
          <AccountName account={account} />
        </th>
        {cell("right", dollars(total))}
        {cell("right", <SignedMoney amount={{ minor: gain, currency: "USD" }} />)}
        {cell("right", <SignedPercent value={paid ? Math.round((gain * 1000) / paid) / 10 : null} />)}
        {cell("right", shareOf(total, whole))}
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
                    data-align={index < leftColumns ? "left" : "right"}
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
                <th scope="row" colSpan={leftColumns + 2} className={tableStyles.cell} data-align="left">
                  Total
                </th>
                {cell("right", dollars(whole))}
                {cell("right", <SignedMoney amount={figures.gain} />)}
                {cell("right", <SignedPercent value={figures.gain_ratio} />)}
                {cell("right", "100%")}
              </tr>
            </tfoot>
          </table>
        </div>
      </Panel>
    </div>
  );
}
