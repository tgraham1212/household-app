// Each account's history as one bar on a month scale shared by all of them: the days Plaid gave in
// one colour and the days imported from a bank's file in the other, with a gap in the surface
// colour between neighbours. Answers "how far back does each account go, and where did it come
// from?". The same figures are one press away as a table. A row may carry something beside its bar
// (the day it begins, a way to remove an import).

import { useState, type ReactNode } from "react";

import { Button } from "../components/Button";
import { DataTable } from "../components/DataTable";
import { Legend } from "../components/Legend";
import { formatDay } from "../format/dates";
import type { ColorToken } from "../tokens/tokens";
import styles from "./HistoryBar.module.css";
import { chartTheme, colorVar } from "./theme";

export interface HistoryBarImport {
  id: number;
  first_day: string;
  last_day: string;
  transactions: number;
}

export interface HistoryBarRow {
  /** Different for every row. */
  key: string;
  /** What the row is, such as "Rewards Card ...7702". */
  name: string;
  /** The first and last day Plaid gave; null when it gave none. */
  plaidFrom: string | null;
  plaidTo: string | null;
  imports: HistoryBarImport[];
  /** Shown to the right of the bar, such as the day the history begins. */
  aside?: ReactNode;
}

export interface HistoryBarProps {
  /** What the chart shows, read out by screen readers. */
  title: string;
  /** The first and last month of the shared scale, as YYYY-MM. */
  fromMonth: string;
  toMonth: string;
  rows: HistoryBarRow[];
}

const PLAID: ColorToken = "history-plaid";
const IMPORTED: ColorToken = "history-imported";
const BAR_HEIGHT = 16;
const AXIS_HEIGHT = 20;
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const monthNumber = (month: string) => Number(month.slice(0, 4)) * 12 + Number(month.slice(5, 7)) - 1;
const monthsOnScale = (from: string, to: string) => monthNumber(to) - monthNumber(from) + 1;
const daysIn = (year: number, month: number) => new Date(year, month, 0).getDate();

/** How far along the scale a day is, from 0 (the start of the first month) to 1 (the end of the
 * last). With `end` it is the end of that day rather than its start. */
export function share(from: string, to: string, day: string, end = false): number {
  const year = Number(day.slice(0, 4));
  const month = Number(day.slice(5, 7));
  const inMonth = Number(day.slice(8, 10)) - 1 + (end ? 1 : 0);
  const months = monthNumber(day) - monthNumber(from) + inMonth / daysIn(year, month);
  return Math.min(1, Math.max(0, months / monthsOnScale(from, to)));
}

/** The months to name on the axis: the first, then every 6 months after it. */
export function monthLabels(from: string, to: string): { month: number; text: string }[] {
  const start = monthNumber(from);
  const count = monthsOnScale(from, to);
  const labels: { month: number; text: string }[] = [];
  for (let month = 0; month < count; month += 6) {
    const at = start + month;
    labels.push({ month, text: `${MONTH_NAMES[at % 12]} ${String(Math.floor(at / 12) % 100).padStart(2, "0")}` });
  }
  return labels;
}

interface Part {
  source: "plaid" | "imported";
  first: string;
  last: string;
  transactions: number | null;
}

function partsOf(row: HistoryBarRow): Part[] {
  const parts: Part[] = row.imports.map(({ first_day, last_day, transactions }) => ({
    source: "imported",
    first: first_day,
    last: last_day,
    transactions,
  }));
  if (row.plaidFrom && row.plaidTo) {
    parts.push({ source: "plaid", first: row.plaidFrom, last: row.plaidTo, transactions: null });
  }
  return parts.sort((a, b) => a.first.localeCompare(b.first));
}

const SOURCE_NAME = { plaid: "From Plaid", imported: "Imported" } as const;
const count = (transactions: number) => `${transactions.toLocaleString("en-US")} ${transactions === 1 ? "transaction" : "transactions"}`;

function pointerNote({ source, first, last, transactions }: Part): string {
  const days = `${formatDay(first)} to ${formatDay(last)}`;
  return `${SOURCE_NAME[source]}: ${days}${transactions === null ? "" : `, ${count(transactions)}`}`;
}

const percent = (fraction: number) => `${(fraction * 100).toFixed(3)}%`;

export function HistoryBar({ title, fromMonth, toMonth, rows }: HistoryBarProps) {
  const [asTable, setAsTable] = useState(false);
  const labels = monthLabels(fromMonth, toMonth);
  const months = monthsOnScale(fromMonth, toMonth);
  const hasAside = rows.some((row) => row.aside);

  return (
    <figure className={`${styles.figure} figures`} aria-label={title}>
      <div className={styles.top}>
        <Legend
          label={`${title}: sources`}
          items={[
            { label: SOURCE_NAME.plaid, color: PLAID },
            { label: SOURCE_NAME.imported, color: IMPORTED },
          ]}
        />
        <Button kind="link" onClick={() => setAsTable(!asTable)}>
          {asTable ? "Show as a chart" : "Show as a table"}
        </Button>
      </div>
      {asTable ? (
        <DataTable
          caption={title}
          rows={rows.flatMap((row) => partsOf(row).map((part) => ({ row, part })))}
          rowKey={({ row, part }) => `${row.key}-${part.source}-${part.first}`}
          columns={[
            { id: "account", header: "Account", rowHeader: true, cell: ({ row }) => row.name },
            { id: "source", header: "Source", cell: ({ part }) => SOURCE_NAME[part.source] },
            { id: "from", header: "From", cell: ({ part }) => formatDay(part.first) },
            { id: "to", header: "To", cell: ({ part }) => formatDay(part.last) },
            {
              id: "transactions",
              header: "Transactions",
              align: "right",
              cell: ({ part }) => (part.transactions === null ? "" : part.transactions.toLocaleString("en-US")),
            },
          ]}
        />
      ) : (
        <div className={styles.grid} data-aside={hasAside || undefined}>
          {rows.map((row) => (
            <div key={row.key} className={styles.row}>
              <span className={styles.name}>{row.name}</span>
              <svg className={styles.bar} height={BAR_HEIGHT} role="img" aria-label={`${row.name}: ${partsOf(row).map(pointerNote).join("; ") || "no history"}`}>
                <g data-row={row.key}>
                  <rect x="0" y="0" width="100%" height={BAR_HEIGHT} fill={chartTheme.grid} />
                  {partsOf(row).map((part) => {
                    const left = share(fromMonth, toMonth, part.first);
                    const right = share(fromMonth, toMonth, part.last, true);
                    return (
                      <rect
                        key={`${part.source}-${part.first}`}
                        data-source={part.source}
                        x={percent(left)}
                        y="0"
                        width={percent(Math.max(right - left, 0.004))}
                        height={BAR_HEIGHT}
                        fill={colorVar(part.source === "plaid" ? PLAID : IMPORTED)}
                        stroke={chartTheme.surface}
                        strokeWidth="2"
                      >
                        <title>{pointerNote(part)}</title>
                      </rect>
                    );
                  })}
                </g>
              </svg>
              {hasAside && <div className={styles.aside}>{row.aside}</div>}
            </div>
          ))}
          <div className={styles.row} aria-hidden="true">
            <span className={styles.name} />
            <svg className={styles.bar} height={AXIS_HEIGHT}>
              {labels.map(({ month, text }, index) => {
                const middle = (month + 0.5) / months;
                return (
                  <text
                    key={text}
                    x={percent(index === 0 ? 0 : middle)}
                    y={14}
                    textAnchor={index === 0 ? "start" : middle > 0.94 ? "end" : "middle"}
                    fontSize={chartTheme.labelSize}
                    fill={chartTheme.label}
                  >
                    {text}
                  </text>
                );
              })}
            </svg>
            {hasAside && <div className={styles.aside} />}
          </div>
        </div>
      )}
    </figure>
  );
}
