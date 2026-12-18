// Investments, Performance (requirements 12.33 to 12.36; mock-up round 7).
// The period's figures for the accounts chosen; each account's return against
// the S&P 500, or its value; the change in value on one line; and each account
// against the S&P 500 over 1 and 2 years. Accounts named by the check of the
// rebuilt values (12.18) are listed under the chart.

import { type ReactNode, useState } from "react";

import type { AccountPerformance, InvestmentPeriod, Performance, PerformanceCheck } from "../api/client";
import { INVESTMENT_PERIODS } from "../api/client";
import tableStyles from "../components/DataTable.module.css";
import { FigureRow } from "../components/FigureRow";
import { Panel } from "../components/Panel";
import { PeriodChoice } from "../components/PeriodChoice";
import { Switch } from "../components/Switch";
import { ReturnChart } from "../charts/ReturnChart";
import { shortMonth } from "../charts/theme";
import { ChartBox } from "../charts/ChartBox";
import { ValueBreakdown } from "../charts/ValueBreakdown";
import { formatDay } from "../format/dates";
import { categoryColor } from "../tokens/tokens";
import styles from "./investments.module.css";
import { AccountName, dollars, percentText, SignedMoney, SignedPercent, thousands, TYPE_NAMES } from "./investmentParts";
import viewStyles from "./views.module.css";

export interface PerformanceScreenProps {
  performance: Performance;
}

/** Each period's full name, for screen readers and the figures' labels. */
export const PERIOD_NAMES: Record<InvestmentPeriod, string> = {
  "3M": "3 months",
  "6M": "6 months",
  YTD: "year to date",
  "1Y": "1 year",
  "2Y": "2 years",
};

const PERIOD_OPTIONS = INVESTMENT_PERIODS.map((id) => ({ id, name: PERIOD_NAMES[id] }));

/** The views row: the period, and all accounts, one type or one account. */
export function PerformanceChoice({
  performance,
  period,
  accounts,
  onPeriod,
  onAccounts,
}: {
  performance: Pick<Performance, "choices"> | null;
  period: InvestmentPeriod;
  accounts: string;
  onPeriod: (period: InvestmentPeriod) => void;
  onAccounts: (accounts: string) => void;
}) {
  const choices = performance?.choices ?? [{ value: "all", label: "All investment accounts" }];
  return (
    <span className={styles.controls}>
      <PeriodChoice value={period} onChange={onPeriod} periods={PERIOD_OPTIONS} />
      <select
        aria-label="Accounts"
        className={`${viewStyles.select} ${viewStyles.picker}`}
        value={accounts}
        onChange={(event) => onAccounts(event.target.value)}
      >
        {choices.map((choice) => (
          <option key={choice.value} value={choice.value}>
            {choice.label}
          </option>
        ))}
      </select>
    </span>
  );
}

// The breakdown's parts take colours that pass the palette validator beside the
// grey start and each other, and differ from the accounts' lines above them.
const BREAKDOWN_COLORS = { start: "mark-muted", put_in: "category-7", dividends: "category-4", price: "category-5" } as const;

type Show = "return" | "value";
const SHOW_OPTIONS = [
  { id: "value", label: "Value" },
  { id: "return", label: "Return" },
] as const;

function checkText(check: PerformanceCheck): string {
  if ("unlisted" in check) {
    return `${check.unlisted} ${check.unlisted === 1 ? "activity is" : "activities are"} of a kind not counted.`;
  }
  if ("below_zero" in check) {
    return `Working back from the activity, ${check.holding} would fall below 0 shares on ${formatDay(check.below_zero)} and before, so a sale may be missing. It is counted as 0 there.`;
  }
  if ("holding" in check) {
    return `On ${formatDay(check.day)} ${check.holding} was worth ${dollars(check.rebuilt.minor)} at the app's price and ${dollars(check.broker.minor)} at the broker's, so its values may be wrong.`;
  }
  return `On ${formatDay(check.day)} the value worked out from the activity was ${dollars(check.rebuilt.minor)} and the balance ${dollars(check.balance.minor)}, so past values may be wrong.`;
}

function Figures({ performance }: { performance: Performance }) {
  const { figures } = performance;
  const name = PERIOD_NAMES[performance.period];
  const accounts = performance.chart.lines.length;
  return (
    <FigureRow
      figures={[
        {
          label: "Value",
          value: figures.value ? thousands(figures.value.minor) : "not known",
          note: `${accounts} ${accounts === 1 ? "account" : "accounts"}`,
        },
        {
          label: `Gain, ${name}`,
          value: <SignedMoney amount={figures.gain} />,
          note: figures.put_in ? `after ${dollars(figures.put_in.minor)} put in` : undefined,
        },
        {
          label: `Return, ${name}`,
          value: <SignedPercent value={figures.return} />,
          note: figures.return_1y !== null ? `${percentText(figures.return_1y)} over 1 year` : undefined,
        },
        {
          label: `S&P 500, ${name}`,
          value: figures.market !== null ? percentText(figures.market) : "not known",
          note:
            figures.against !== null ? (
              <>
                you are <SignedPercent value={figures.against} unit="pts" /> against it
              </>
            ) : undefined,
        },
        {
          label: `Dividends, ${name}`,
          value: figures.dividends ? dollars(figures.dividends.minor) : "not known",
        },
      ]}
    />
  );
}

function Chart({ performance }: { performance: Performance }) {
  const [show, setShow] = useState<Show>("return");
  const { chart } = performance;
  // Each account keeps its place in the by-account table, and so its colour, whatever is chosen.
  const everyAccount = performance.by_account.groups.flatMap((group) => group.accounts.map((row) => row.account.id));
  const lines = chart.lines.map((line) => ({
    name: line.account.name,
    color: categoryColor(Math.max(0, everyAccount.indexOf(line.account.id))),
    values: show === "return" ? line.returns : line.values,
  }));
  const asPercent = (value: number) => percentText(value);
  return (
    <Panel
      title={show === "return" ? "Return" : "Value"}
      note={`since ${shortMonth(performance.since ?? performance.start)}`}
    >
      <div className={styles.stack}>
        <div>
          <Switch label="Chart" options={SHOW_OPTIONS} value={show} onChange={setShow} />
        </div>
        {chart.days.length > 1 ? (
          <ChartBox height={300} fallbackWidth={1180} grow="window">
            {(size) => (
              <ReturnChart
                title={show === "return" ? "Return since the start" : "Value"}
                days={chart.days}
                lines={lines}
                reference={show === "return" ? { name: "S&P 500", values: chart.market } : undefined}
                zeroLine={show === "return"}
                formatTick={show === "return" ? asPercent : thousands}
                formatValue={show === "return" ? asPercent : thousands}
                {...size}
              />
            )}
          </ChartBox>
        ) : (
          <p className={styles.quiet}>Not enough days held to draw.</p>
        )}
        {performance.breakdown && (
          <ValueBreakdown
            title="Change in value"
            parts={[
              {
                label: `Value, ${shortMonth(performance.since ?? performance.start)}`,
                minor: performance.breakdown.start.minor,
                color: BREAKDOWN_COLORS.start,
              },
              { label: "Put in", minor: performance.breakdown.put_in.minor, color: BREAKDOWN_COLORS.put_in },
              { label: "Dividends", minor: performance.breakdown.dividends.minor, color: BREAKDOWN_COLORS.dividends },
              {
                label: "Price changes",
                minor: performance.breakdown.price_changes.minor,
                color: BREAKDOWN_COLORS.price,
              },
            ]}
            end={{ label: "Now", minor: performance.breakdown.end.minor }}
            formatValue={(minor) => dollars(minor)}
          />
        )}
        {performance.checks.length > 0 && (
          <ul className={styles.notes} aria-label="Checks">
            {performance.checks.map((check, index) => (
              <li key={index}>
                <AccountName account={check.account} />: {checkText(check)}
              </li>
            ))}
          </ul>
        )}
      </div>
    </Panel>
  );
}

const COLUMNS = ["", "Value", "2 years ago", "Put in", "Gain", "Return, 1 year", "Return, 2 years", "Against S&P 500", "Share"];

const sumOf = (rows: AccountPerformance[], key: "value" | "value_two_years_ago" | "put_in" | "gain") =>
  rows.reduce((sum, row) => sum + (row[key]?.minor ?? 0), 0);

function Cells({ row }: { row: AccountPerformance }) {
  const cell = (content: ReactNode, key: string) => (
    <td key={key} className={tableStyles.cell} data-align="right">
      {content}
    </td>
  );
  return (
    <>
      {cell(row.value ? thousands(row.value.minor) : "", "value")}
      {cell(row.value_two_years_ago ? thousands(row.value_two_years_ago.minor) : "", "then")}
      {cell(row.put_in ? thousands(row.put_in.minor) : "", "put in")}
      {cell(<SignedMoney amount={row.gain} />, "gain")}
      {cell(row.return_1y === null ? "" : <SignedPercent value={row.return_1y} />, "1y")}
      {cell(row.return_2y === null ? "" : <SignedPercent value={row.return_2y} />, "2y")}
      {cell(row.against === null ? "" : <SignedPercent value={row.against} unit="pts" />, "against")}
      {cell(row.share === null ? "" : `${Math.round(row.share)}%`, "share")}
    </>
  );
}

function ByAccount({ performance }: { performance: Performance }) {
  const { by_account: table } = performance;
  let position = 0;
  return (
    <Panel title="By account" note="2 years">
      <div className={styles.scroll}>
        <table className={tableStyles.table}>
          <caption className={tableStyles.caption}>Each account against the S&P 500</caption>
          <thead>
            <tr>
              {COLUMNS.map((header, index) => (
                <th key={header || "account"} scope="col" className={tableStyles.heading} data-align={index === 0 ? "left" : "right"}>
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          {table.groups.map((group) => {
            const value = sumOf(group.accounts, "value");
            const then = sumOf(group.accounts, "value_two_years_ago");
            const putIn = sumOf(group.accounts, "put_in");
            const share = group.accounts.reduce((sum, row) => sum + (row.share ?? 0), 0);
            return (
              <tbody key={group.type}>
                <tr className={styles.groupRow}>
                  <th scope="rowgroup" className={tableStyles.cell} data-align="left">
                    {TYPE_NAMES[group.type]}
                  </th>
                  <Cells
                    row={{
                      value: { minor: value, currency: "USD" },
                      value_two_years_ago: { minor: then, currency: "USD" },
                      put_in: { minor: putIn, currency: "USD" },
                      gain: { minor: sumOf(group.accounts, "gain"), currency: "USD" },
                      return_1y: null,
                      return_2y: null,
                      against: null,
                      share,
                    }}
                  />
                </tr>
                {group.accounts.map((row) => {
                  const color = categoryColor(position++);
                  return (
                    <tr key={row.account.id}>
                      <th scope="row" className={tableStyles.cell} data-align="left">
                        <span className={styles.inGroup}>
                          <span
                            aria-hidden="true"
                            style={{
                              display: "inline-block",
                              width: 9,
                              height: 9,
                              marginRight: 8,
                              background: `var(--color-${color})`,
                            }}
                          />
                          <AccountName account={row.account} />
                        </span>
                      </th>
                      <Cells row={row} />
                    </tr>
                  );
                })}
              </tbody>
            );
          })}
          <tbody>
            <tr className={styles.comparison}>
              <th scope="row" className={tableStyles.cell} data-align="left">
                S&amp;P 500, for comparison
              </th>
              {["value", "then", "put in", "gain"].map((key) => (
                <td key={key} className={tableStyles.cell} />
              ))}
              <td className={tableStyles.cell} data-align="right">
                {table.market.return_1y === null ? "" : percentText(table.market.return_1y)}
              </td>
              <td className={tableStyles.cell} data-align="right">
                {table.market.return_2y === null ? "" : percentText(table.market.return_2y)}
              </td>
              <td className={tableStyles.cell} />
              <td className={tableStyles.cell} />
            </tr>
          </tbody>
          <tfoot>
            <tr data-total="true">
              <th scope="row" className={tableStyles.cell} data-align="left">
                All accounts
              </th>
              <Cells row={table.total} />
            </tr>
          </tfoot>
        </table>
      </div>
    </Panel>
  );
}

export function PerformanceScreen({ performance }: PerformanceScreenProps) {
  if (performance.by_account.groups.length === 0) {
    return (
      <Panel title="Performance">
        <p>No investment accounts yet.</p>
      </Panel>
    );
  }
  return (
    <div className={styles.stack}>
      <Figures performance={performance} />
      <Chart performance={performance} />
      <ByAccount performance={performance} />
    </div>
  );
}

