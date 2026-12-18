// Cash flow, Year grid (requirement 11.15): the spending of each spending
// group in each of the 12 months ending with the current month, with the
// group's usual month and its 12-month total, a row for what is still to sort
// and a total for each month. A group opens to its categories. Beneath the
// table, side by side, the groups stacked by month in the owner's order
// (requirement 11.18) and income by source, with each source's total and share.

import { useState } from "react";

import type { Amount, IncomeSources, YearGrid } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { StackedColumns } from "../charts/StackedColumns";
import { DataTable, type Column } from "../components/DataTable";
import { Panel } from "../components/Panel";
import { formatShortDay } from "../format/dates";
import { Money } from "../components/Money";
import { formatMoney } from "../format/money";
import { colourSeries, OTHER } from "./cashFlowColours";
import { ColourMark, moneyFormats, monthLong, monthShort, ShadedWhole, ShadeKey, share, Whole } from "./cashFlowParts";
import styles from "./YearGridScreen.module.css";

export interface YearGridScreenProps {
  grid: YearGrid;
  /** Groups shown open when the view first draws. */
  initiallyOpen?: number[];
}

interface GridRow {
  key: string;
  kind: "group" | "category" | "to-sort";
  id: number;
  name: string;
  months: Amount[];
  usual: Amount | null;
  total: Amount;
}

function Chevron({ open }: { open: boolean }) {
  return (
    <svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" className={styles.chevron}>
      <path
        d={open ? "M2 3.5l3 3 3-3" : "M3.5 2l3 3-3 3"}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function YearGridScreen({ grid, initiallyOpen = [] }: YearGridScreenProps) {
  const [open, setOpen] = useState<number[]>(initiallyOpen);
  const currency = grid.total.total.currency;
  const first = grid.months[0];
  const last = grid.months[grid.months.length - 1];
  const span = `${monthLong(first)} to ${monthLong(last)}`;

  const toggle = (id: number) =>
    setOpen((now) => (now.includes(id) ? now.filter((each) => each !== id) : [...now, id]));

  const rows: GridRow[] = [];
  for (const group of grid.groups) {
    rows.push({ key: `group-${group.id}`, kind: "group", ...group });
    if (open.includes(group.id)) {
      for (const category of group.categories) {
        rows.push({ key: `category-${category.id}`, kind: "category", ...category });
      }
    }
  }
  if (grid.to_sort.total.minor !== 0) {
    rows.push({ key: "to-sort", kind: "to-sort", id: 0, name: "To sort", usual: null, ...grid.to_sort });
  }

  const columns: Column<GridRow>[] = [
    {
      id: "name",
      header: "Group",
      rowHeader: true,
      cell: (row) => {
        if (row.kind === "group") {
          const isOpen = open.includes(row.id);
          return (
            <button type="button" className={styles.open} aria-expanded={isOpen} onClick={() => toggle(row.id)}>
              <Chevron open={isOpen} />
              {row.name}
            </button>
          );
        }
        if (row.kind === "category") return <span className={styles.category}>{row.name}</span>;
        return <span className={styles.toSort}>{row.name}</span>;
      },
    },
    ...grid.months.map(
      (month, index): Column<GridRow> => ({
        id: month,
        header: month === grid.so_far ? `${monthShort(month)} so far` : monthShort(month),
        align: "right",
        cell: (row) => <ShadedWhole amount={row.months[index]} usual={row.usual} soFar={month === grid.so_far} />,
      }),
    ),
    {
      id: "usual",
      header: "Usual",
      align: "right",
      cell: (row) => (row.usual ? <Whole amount={row.usual} /> : ""),
    },
    { id: "total", header: "12 months", align: "right", cell: (row) => <Whole amount={row.total} /> },
  ];

  const series = colourSeries(
    grid.groups.map((group) => ({ name: group.name, values: group.months.map((month) => month.minor) })),
  );
  const folded = grid.groups.slice(series.length - (series.some((entry) => entry.name === OTHER) ? 1 : 0));

  return (
    <div className={styles.screen}>
      <Panel
        title="Spending by group and month"
        note={
          <>
            dollars, {span} <span className={styles.gap} /> <ShadeKey />
          </>
        }
      >
        <div className={styles.scroll}>
          <DataTable
            caption={`Spending by group and month, ${span}`}
            columns={columns}
            rows={rows}
            rowKey={(row) => row.key}
            total={{
              name: "All spending",
              ...Object.fromEntries(grid.months.map((month, index) => [month, <Whole amount={grid.total.months[index]} />])),
              total: <Whole amount={grid.total.total} />,
            }}
          />
        </div>
      </Panel>

      <div className={styles.pair}>
        <Panel title="Spending by group" note="each month">
          <ChartBox height={280} fallbackWidth={560} grow="row">
            {(size) => (
              <StackedColumns
                title="Spending by group"
                labels={grid.months.map(monthShort)}
                series={series}
                {...size}
                {...moneyFormats(currency)}
              />
            )}
          </ChartBox>
        </Panel>

        <Panel title="Income by source" note="each month">
          {grid.income.sources.length === 0 ? (
            <p className={styles.soFar}>No income in the last 12 months.</p>
          ) : (
            <ChartBox height={280} fallbackWidth={560} grow="row">
              {(size) => (
                <StackedColumns
                  title="Income by source"
                  labels={grid.months.map(monthShort)}
                  series={colourSeries(
                    grid.income.sources.map((source) => ({ name: source.source, values: source.months.map((m) => m.minor) })),
                  )}
                  {...size}
                  {...moneyFormats(currency)}
                />
              )}
            </ChartBox>
          )}
        </Panel>

        <div className={styles.under}>
          {series.some((entry) => entry.name === OTHER) && (
            <p className={styles.other}>
              {OTHER}: {folded.map((group) => group.name).join(", ")}
            </p>
          )}
        </div>
        <div className={styles.under}>
          <SourceTotals income={grid.income} />
          <p className={styles.soFar}>{soFarLine(grid.income, monthLong(grid.so_far).split(" ")[0])}</p>
        </div>
      </div>
    </div>
  );
}

/** Each source's 12-month total and share of all income. */
function SourceTotals({ income }: { income: IncomeSources }) {
  const whole = income.total.total;
  const rows = income.sources.map((source, position) => ({ ...source, position }));
  return (
    <DataTable
      caption="Income by source over 12 months"
      rows={rows}
      rowKey={(row) => row.source}
      columns={[
        {
          id: "source",
          header: "Source",
          rowHeader: true,
          cell: (row) => (
            <>
              <ColourMark position={row.position} />
              {row.source}
            </>
          ),
        },
        { id: "total", header: "Last 12 months", align: "right", cell: (row) => <Money minor={row.total.minor} currency={row.total.currency} /> },
        { id: "share", header: "Share", align: "right", cell: (row) => <span className="figures">{share(row.total.minor, whole.minor)}</span> },
      ]}
      total={{
        source: "All income",
        total: <Money minor={whole.minor} currency={whole.currency} />,
        share: income.sources.length > 0 ? <span className="figures">100.0%</span> : "",
      }}
    />
  );
}

/** "December so far: 1 deposit, $2,850.00 on 1 Dec." */
function soFarLine(income: IncomeSources, month: string): string {
  const deposits = income.latest_deposits;
  if (deposits.length === 0) return `${month} so far: no deposits yet.`;
  const total = deposits.reduce((sum, deposit) => sum + (deposit.amount?.minor ?? 0), 0);
  const currency = deposits[0].amount?.currency ?? "USD";
  const count = deposits.length === 1 ? "1 deposit" : `${deposits.length} deposits`;
  const latest = deposits[0].posted_on;
  return `${month} so far: ${count}, ${formatMoney(total, currency)} on ${formatShortDay(latest)}.`;
}
