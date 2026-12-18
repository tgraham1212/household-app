// Cash flow, By category with Income chosen (requirement 11.19): income from each
// source in each of the 12 months to this one, each source's total and share, each
// month against a usual month of income, and the deposits of the 12 months. It lays
// out like every other By category choice: figures, the chart beside a column of
// "Shares" over "Each month", then the list beneath.

import type { Income, Transaction } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { StackedColumns } from "../charts/StackedColumns";
import { DataTable } from "../components/DataTable";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatDay } from "../format/dates";
import { colourSeries } from "./cashFlowColours";
import { ChartRow, EachMonth, moneyFormats, monthLong, monthShort, SharesTable } from "./cashFlowParts";
import styles from "./ByCategoryScreen.module.css";
import { AmountOrNot } from "./views";

export interface ByCategoryIncomeProps {
  income: Income;
}

const plural = (count: number, one: string, many = `${one}s`) => `${count} ${count === 1 ? one : many}`;

export function ByCategoryIncome({ income }: ByCategoryIncomeProps) {
  const currency = income.total.total.currency;
  const last = income.months.length - 1;
  const span = `${monthLong(income.months[0])} to ${monthLong(income.months[last])}`;
  // With nothing in yet, the latest month shown stands in.
  const latestMonth = income.latest_month ?? income.months[last];
  const latestIndex = Math.max(0, income.months.indexOf(latestMonth));
  const latestDeposits = income.latest_deposits.length;

  const figures = [
    {
      label: `Income in ${monthLong(latestMonth).split(" ")[0]}`,
      value: <Money minor={income.total.months[latestIndex].minor} currency={currency} />,
      note: latestDeposits === 0 ? "no deposits so far" : `${plural(latestDeposits, "deposit")} so far`,
    },
    {
      label: "Usual month",
      value: income.usual_month ? <Money minor={income.usual_month.minor} currency={currency} /> : "not yet",
      note: income.usual_month
        ? `over ${plural(income.usual_rests_on, "month")}`
        : "no whole month of history yet",
    },
    {
      label: "12 months",
      value: <Money minor={income.total.total.minor} currency={currency} />,
      note: plural(income.sources.length, "source"),
    },
  ];

  const chart = (
    <Panel title="Income" note={span}>
      {income.sources.length === 0 ? (
        <p className={styles.quiet}>No income in the last 12 months.</p>
      ) : (
        <ChartBox height={300} fallbackWidth={1040} grow="row">
          {(size) => (
            <StackedColumns
              title="Income"
              labels={income.months.map(monthShort)}
              series={colourSeries(
                income.sources.map((source) => ({ name: source.source, values: source.months.map((m) => m.minor) })),
              )}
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
      <Panel title="Shares" note="12 months">
        <SharesTable
          caption="Shares of income, 12 months"
          heading="Source"
          rows={income.sources.map((source) => ({ key: source.source, name: source.source, total: source.total }))}
          whole={income.total.total}
          wholeName="Income"
        />
      </Panel>
      <Panel title="Each month" note={income.usual_month ? "against a usual month" : undefined}>
        <EachMonth
          caption={`Income by month, ${span}`}
          heading="Income"
          months={income.months}
          values={income.total.months}
          usual={income.usual_month}
        />
      </Panel>
    </>
  );

  return (
    <div className={styles.stack}>
      <FigureRow figures={figures} />
      <ChartRow chart={chart} side={side} />
      <Panel title="Deposits" note={`${income.deposits.length} in 12 months`}>
        {income.deposits.length === 0 ? (
          <p className={styles.quiet}>No deposits in these 12 months.</p>
        ) : (
          <DataTable
            caption="Deposits of the last 12 months"
            rows={income.deposits}
            rowKey={(row: Transaction) => String(row.id)}
            columns={[
              { id: "date", header: "Date", cell: (row) => formatDay(row.posted_on) },
              { id: "from", header: "From", rowHeader: true, cell: (row) => row.vendor },
              { id: "account", header: "Account", cell: (row) => row.account ?? "" },
              { id: "amount", header: "Amount", align: "right", cell: (row) => <AmountOrNot amount={row.amount} /> },
            ]}
          />
        )}
      </Panel>
    </div>
  );
}
