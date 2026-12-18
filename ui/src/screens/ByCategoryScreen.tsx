// Cash flow, By category (requirement 11.17): one group or one category over
// the 12 months ending with the current month, against its usual month, and
// its transactions newest first. One layout serves every choice: figures, the
// chart beside a column of "Shares" (a group only) over "Each month", then the
// transactions. The group, category or Income is chosen in the header
// (ByCategoryChoice).

import type { ByCategory, CategoryGroup } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { ColumnsAgainstUsual } from "../charts/ColumnsAgainstUsual";
import { StackedColumns } from "../charts/StackedColumns";
import { type CategoryChoice, CategorySelect } from "../components/CategorySelect";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { colourSeries } from "./cashFlowColours";
import { ChartRow, EachMonth, moneyFormats, monthLong, monthShort, SharesTable } from "./cashFlowParts";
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
        leading={{ label: "Income", chosen: value.kind === "income", onChoose: () => onChange({ kind: "income" }) }}
        value={value.kind === "income" ? null : value}
        onChange={(choice: CategoryChoice) => choice && onChange(choice)}
      />
    </span>
  );
}

export interface ByCategoryScreenProps {
  data: ByCategory;
}

export function ByCategoryScreen({ data }: ByCategoryScreenProps) {
  const currency = data.spent.total.currency;
  const isGroup = data.category_id === null;
  const last = data.months.length - 1;
  const span = `${monthLong(data.months[0])} to ${monthLong(data.months[last])}`;
  const lastMonth = data.spent.months[last];
  const labels = data.months.map(monthShort);

  const figures = [
    { label: `${monthShort(data.months[last])} so far`, value: <Money minor={lastMonth.minor} currency={currency} /> },
    {
      label: "Usual month",
      value: data.usual ? <Money minor={data.usual.minor} currency={currency} /> : "not yet",
      note: data.usual ? `over ${data.usual_rests_on} ${data.usual_rests_on === 1 ? "month" : "months"}` : "no whole month of history yet",
    },
    { label: "12 months", value: <Money minor={data.spent.total.minor} currency={currency} /> },
  ];

  const chart = (
    <Panel title={data.name} note={span}>
      {isGroup ? (
        <ChartBox height={320} fallbackWidth={1040} grow="row">
          {(size) => (
            <StackedColumns
              title={data.name}
              labels={labels}
              series={colourSeries(
                data.categories.map((category) => ({ name: category.name, values: category.months.map((m) => m.minor) })),
              )}
              {...size}
              {...moneyFormats(currency)}
            />
          )}
        </ChartBox>
      ) : (
        <ChartBox height={300} fallbackWidth={1040} grow="row">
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
      )}
    </Panel>
  );

  const side = (
    <>
      {isGroup && (
        <Panel title="Shares" note="12 months">
          <SharesTable
            caption={`Shares of ${data.name}, ${span}`}
            heading="Category"
            rows={data.categories.map((category) => ({ key: String(category.id), name: category.name, total: category.total }))}
            whole={data.spent.total}
            wholeName={data.name}
          />
        </Panel>
      )}
      <Panel title="Each month" note={data.usual ? "against a usual month" : undefined}>
        <EachMonth
          caption={`${data.name} by month, ${span}`}
          heading="Spent"
          months={data.months}
          values={data.spent.months}
          usual={data.usual}
          higherIsWorse
        />
      </Panel>
    </>
  );

  return (
    <div className={styles.stack}>
      <FigureRow figures={figures} />
      <ChartRow chart={chart} side={side} />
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
