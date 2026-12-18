// Cash flow, Year grid (requirement 11.15): the spending of each spending
// group in each of the 12 months ending with the current month, with the
// group's usual month and its 12-month total, a row for what is still to sort
// and a total for each month. A group opens to its categories. As charts, the
// groups are stacked by month, in the owner's order (requirement 11.18).

import { useState } from "react";

import type { Amount, YearGrid } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { StackedColumns } from "../charts/StackedColumns";
import { DataTable, type Column } from "../components/DataTable";
import { Panel } from "../components/Panel";
import { colourSeries, OTHER } from "./cashFlowColours";
import { moneyFormats, monthLong, monthShort, ShadedWhole, ShadeKey, type ShowAs, Whole } from "./cashFlowParts";
import styles from "./YearGridScreen.module.css";

export interface YearGridScreenProps {
  grid: YearGrid;
  /** Table or Charts, as chosen in the header. */
  show: ShowAs;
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

export function YearGridScreen({ grid, show, initiallyOpen = [] }: YearGridScreenProps) {
  const [open, setOpen] = useState<number[]>(initiallyOpen);
  const currency = grid.total.total.currency;
  const first = grid.months[0];
  const last = grid.months[grid.months.length - 1];
  const span = `${monthLong(first)} to ${monthLong(last)}`;

  if (show === "charts") {
    const series = colourSeries(
      grid.groups.map((group) => ({ name: group.name, values: group.months.map((month) => month.minor) })),
    );
    const folded = grid.groups.slice(series.length - (series.some((entry) => entry.name === OTHER) ? 1 : 0));
    return (
      <Panel title="Spending by group" note={span}>
        <ChartBox height={340} fallbackWidth={1040} grow="window">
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
        {series.some((entry) => entry.name === OTHER) && (
          <p className={styles.other}>
            {OTHER}: {folded.map((group) => group.name).join(", ")}
          </p>
        )}
      </Panel>
    );
  }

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

  return (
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
  );
}
