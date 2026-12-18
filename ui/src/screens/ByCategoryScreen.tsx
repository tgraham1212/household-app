// Cash flow, By category (requirement 11.17): one group or one category over
// the 12 months ending with the current month, against its usual month, and
// its transactions newest first. A group is shown split into its categories,
// with each one's share. The group or category is chosen in the header
// (ByCategoryChoice).

import type { Amount, ByCategory, CategoryGroup } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { ColumnsAgainstUsual } from "../charts/ColumnsAgainstUsual";
import { StackedColumns } from "../charts/StackedColumns";
import { type CategoryChoice, CategorySelect } from "../components/CategorySelect";
import { DataTable, type Column } from "../components/DataTable";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { colourSeries } from "./cashFlowColours";
import { moneyFormats, monthLong, monthShort, ShadedWhole, ShadeKey, type ShowAs, Whole } from "./cashFlowParts";
import styles from "./ByCategoryScreen.module.css";
import { TransactionsTable } from "./views";

/** A spending group, one category, or Income (requirement 11.19). */
export type ByCategoryPick = { kind: "group" | "category"; id: number } | { kind: "income" };

/** The group or category shown, for the header: the spending groups, each also offered whole. */
export function ByCategoryChoice({
  groups,
  value,
  onChange,
}: {
  groups: CategoryGroup[];
  value: ByCategoryPick;
  onChange: (pick: ByCategoryPick) => void;
}) {
  return (
    <span className={styles.choice}>
      <CategorySelect
        label="Group or category"
        hideLabel
        compact
        wholeGroups
        groups={groups.filter((group) => group.counts_as === "spending")}
        value={value.kind === "income" ? null : value}
        onChange={(choice: CategoryChoice) => choice && onChange(choice)}
      />
    </span>
  );
}

export interface ByCategoryScreenProps {
  data: ByCategory;
  /** Table or Charts, as chosen in the header. */
  show: ShowAs;
}

interface MonthsRow {
  key: string;
  name: string;
  months: Amount[];
  total: Amount;
  usual: Amount | null;
}

function percent(part: number, whole: number): string {
  return whole === 0 ? "" : `${((part / whole) * 100).toFixed(1)}%`;
}

export function ByCategoryScreen({ data, show }: ByCategoryScreenProps) {
  const currency = data.spent.total.currency;
  const isGroup = data.category_id === null;
  const last = data.months.length - 1;
  const span = `${monthLong(data.months[0])} to ${monthLong(data.months[last])}`;
  const lastMonth = data.spent.months[last];
  const labels = data.months.map(monthShort);
  // The current month is still under way, so it is not shaded against the usual month.
  const soFar = last;

  const figures = [
    { label: `${monthShort(data.months[last])} so far`, value: <Money minor={lastMonth.minor} currency={currency} /> },
    {
      label: "Usual month",
      value: data.usual ? <Money minor={data.usual.minor} currency={currency} /> : "not yet",
      note: data.usual ? `over ${data.usual_rests_on} ${data.usual_rests_on === 1 ? "month" : "months"}` : "no whole month of history yet",
    },
    { label: "12 months", value: <Money minor={data.spent.total.minor} currency={currency} /> },
  ];

  const parts: MonthsRow[] = isGroup
    ? data.categories.map((category) => ({ key: String(category.id), usual: null, ...category }))
    : [{ key: "only", name: data.name, usual: data.usual, ...data.spent }];

  const monthColumns: Column<MonthsRow>[] = data.months.map((month, index) => ({
    id: month,
    header: index === soFar ? `${monthShort(month)} so far` : monthShort(month),
    align: "right",
    cell: (row) => <ShadedWhole amount={row.months[index]} usual={row.usual} soFar={index === soFar} />,
  }));
  const share: Column<MonthsRow> = {
    id: "share",
    header: "Share",
    align: "right",
    cell: (row) => <span className="figures">{percent(row.total.minor, data.spent.total.minor)}</span>,
  };

  const monthsTable = (
    <div className={styles.scroll}>
      <DataTable
        caption={`${data.name} by month, ${span}`}
        rows={parts}
        rowKey={(row) => row.key}
        columns={[
          { id: "name", header: "Category", rowHeader: true, cell: (row) => row.name },
          ...monthColumns,
          { id: "usual", header: "Usual", align: "right", cell: (row) => (row.usual ? <Whole amount={row.usual} /> : "") },
          { id: "total", header: "12 months", align: "right", cell: (row) => <Whole amount={row.total} /> },
          ...(isGroup ? [share] : []),
        ]}
        total={
          isGroup
            ? {
                name: data.name,
                ...Object.fromEntries(
                  data.months.map((month, index) => [
                    month,
                    <ShadedWhole amount={data.spent.months[index]} usual={data.usual} soFar={index === soFar} />,
                  ]),
                ),
                usual: data.usual ? <Whole amount={data.usual} /> : "",
                total: <Whole amount={data.spent.total} />,
                share: "100.0%",
              }
            : undefined
        }
      />
    </div>
  );

  const chart = isGroup ? (
    <ChartBox height={320} fallbackWidth={1040} grow="window">
      {(size) => (
        <StackedColumns
          title={data.name}
          labels={labels}
          series={colourSeries(data.categories.map((category) => ({ name: category.name, values: category.months.map((m) => m.minor) })))}
          {...size}
          {...moneyFormats(currency)}
        />
      )}
    </ChartBox>
  ) : (
    <ChartBox height={300} fallbackWidth={1040} grow="window">
      {(size) => (
        <ColumnsAgainstUsual
          title={data.name}
          labels={labels}
          values={data.spent.months.map((month) => month.minor)}
          usual={data.usual?.minor ?? null}
          {...size}
          {...moneyFormats(currency)}
        />
      )}
    </ChartBox>
  );

  const shares = (
    <DataTable
      caption={`Shares of ${data.name}, ${span}`}
      rows={parts}
      rowKey={(row) => row.key}
      columns={[
        { id: "name", header: "Category", rowHeader: true, cell: (row) => row.name },
        { id: "total", header: "12 months", align: "right", cell: (row) => <Money minor={row.total.minor} currency={currency} /> },
        share,
      ]}
      total={{ name: data.name, total: <Money minor={data.spent.total.minor} currency={currency} />, share: "100.0%" }}
    />
  );

  return (
    <div className={styles.stack}>
      <FigureRow figures={figures} />
      {show === "table" ? (
        <Panel
          title={data.name}
          note={
            <>
              dollars, {span} <span className={styles.gap} /> <ShadeKey />
            </>
          }
        >
          {monthsTable}
        </Panel>
      ) : (
        <Panel title={data.name} note={span}>
          {chart}
        </Panel>
      )}
      {show === "charts" && isGroup && (
        <Panel title="Shares" note="12 months">
          <div className={styles.narrow}>{shares}</div>
        </Panel>
      )}
      <Panel title="Transactions" note={`${data.transactions.length} in 12 months`}>
        {data.transactions.length === 0 ? (
          <p className={styles.quiet}>No transactions in these 12 months.</p>
        ) : (
          <TransactionsTable caption={`Transactions of ${data.name}`} transactions={data.transactions} />
        )}
      </Panel>
    </div>
  );
}
