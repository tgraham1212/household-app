// Cash flow, Income (requirement 11.19): income from each source in each of
// the 12 months to this one, each source's 12-month total, and the deposits of
// the latest month, as a table or as charts.

import type { Amount, Income, Transaction } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { StackedColumns } from "../charts/StackedColumns";
import { DataTable } from "../components/DataTable";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatDay } from "../format/dates";
import { formatMoney, formatWholeUnits } from "../format/money";
import { colorVar } from "../charts/theme";
import { cashFlowColour, colourSeries } from "./cashFlowColours";
import type { ShowAs } from "./cashFlowParts";
import styles from "./IncomeScreen.module.css";
import { AmountOrNot } from "./views";

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

/** "2026-03" as "Mar", or in full as "March". */
function monthName(month: string, long = false): string {
  const name = MONTHS[Number(month.split("-")[1]) - 1] ?? month;
  return long ? name : name.slice(0, 3);
}

/** A share of a whole as a percentage with one decimal. */
function share(part: number, whole: number): string {
  return whole === 0 ? "" : `${((part * 100) / whole).toFixed(1)}%`;
}

export interface IncomeScreenProps {
  income: Income;
  /** A table or charts: chosen in the header with TableOrCharts. */
  show: ShowAs;
}

export function IncomeScreen({ income, show: showAs }: IncomeScreenProps) {
  const currency = income.total.total.currency;
  const whole = (amount: Amount) => <Money minor={amount.minor} currency={amount.currency} whole />;
  // With nothing in yet, the latest month shown stands in.
  const latestMonth = income.latest_month ?? income.months[income.months.length - 1];
  const latest = monthName(latestMonth, true);
  const latestIndex = income.months.indexOf(latestMonth);
  const latestTotal = latestIndex >= 0 ? income.total.months[latestIndex] : null;
  const deposits = income.deposits;
  const depositsTotal = deposits.reduce((sum, deposit) => sum + (deposit.amount?.minor ?? 0), 0);

  const months = (
    <Panel title="Income by source and month" note={showAs === "table" ? "dollars" : undefined}>
      {income.sources.length === 0 ? (
        <p className={styles.quiet}>No income in the last 12 months.</p>
      ) : showAs === "table" ? (
        <div className={styles.wide}>
          <DataTable
            caption="Income by source and month"
            rows={income.sources}
            rowKey={(row) => row.source}
            columns={[
              { id: "source", header: "Source", rowHeader: true, cell: (row) => row.source },
              ...income.months.map((month, index) => ({
                id: month,
                header: monthName(month),
                align: "right" as const,
                cell: (row: Income["sources"][number]) =>
                  row.months[index].minor === 0 ? <span className={styles.quiet}>·</span> : whole(row.months[index]),
              })),
              { id: "total", header: "12 months", align: "right", cell: (row) => whole(row.total) },
            ]}
            total={{
              source: "All income",
              ...Object.fromEntries(income.months.map((month, index) => [month, whole(income.total.months[index])])),
              total: whole(income.total.total),
            }}
          />
        </div>
      ) : (
        <ChartBox height={260} fallbackWidth={1100} grow="window">
          {(size) => (
            <StackedColumns
              title="Income by source and month"
              labels={income.months.map((month) => monthName(month))}
              series={colourSeries(
                income.sources.map((source) => ({ name: source.source, values: source.months.map((amount) => amount.minor) })),
              )}
              formatTick={(minor) => formatWholeUnits(Math.round(minor), currency)}
              formatValue={(minor) => formatMoney(Math.round(minor), currency)}
              {...size}
            />
          )}
        </ChartBox>
      )}
    </Panel>
  );

  return (
    <div className={styles.screen}>
      <div className={styles.top}>
        <div className={styles.figures}>
          <FigureRow
            figures={[
              { label: `Income in ${latest}`, value: latestTotal ? <AmountOrNot amount={latestTotal} /> : "" },
              { label: "Last 12 months", value: <AmountOrNot amount={income.total.total} /> },
            ]}
          />
        </div>
      </div>

      {months}

      <div className={styles.pair}>
        <Panel title="Sources" note="last 12 months">
          <DataTable
            caption="Income by source over the last 12 months"
            rows={income.sources.map((source, position) => ({ ...source, position }))}
            rowKey={(row) => row.source}
            columns={[
              {
                id: "source",
                header: "Source",
                rowHeader: true,
                cell: (row) => (
                  <>
                    <span
                      className={styles.swatch}
                      style={{ background: colorVar(cashFlowColour(row.position)) }}
                      aria-hidden="true"
                    />
                    {row.source}
                  </>
                ),
              },
              { id: "total", header: "Last 12 months", align: "right", cell: (row) => <AmountOrNot amount={row.total} /> },
              {
                id: "share",
                header: "Share",
                align: "right",
                cell: (row) => <span className="figures">{share(row.total.minor, income.total.total.minor)}</span>,
              },
            ]}
            total={{
              source: "All income",
              total: <AmountOrNot amount={income.total.total} />,
              share: income.sources.length > 0 ? <span className="figures">100.0%</span> : "",
            }}
          />
        </Panel>

        <Panel title={`Deposits in ${latest}`} note={deposits.length === 1 ? "1 deposit" : `${deposits.length} deposits`}>
          {deposits.length === 0 ? (
            <p className={styles.quiet}>No deposits yet this month.</p>
          ) : (
            <DataTable
              caption={`Deposits in ${latest}`}
              rows={deposits}
              rowKey={(row: Transaction) => String(row.id)}
              columns={[
                { id: "date", header: "Date", cell: (row) => formatDay(row.posted_on) },
                { id: "from", header: "From", rowHeader: true, cell: (row) => row.vendor },
                { id: "account", header: "Account", cell: (row) => row.account ?? "" },
                { id: "amount", header: "Amount", align: "right", cell: (row) => <AmountOrNot amount={row.amount} /> },
              ]}
              total={{
                date: "Total",
                amount: <Money minor={depositsTotal} currency={currency} />,
              }}
            />
          )}
        </Panel>
      </div>
    </div>
  );
}
