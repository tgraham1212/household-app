// Projections › Monthly (requirements 14.1 to 14.10; docs/projections.md; mock-up round 5 B):
// the usual month's figures, each month by kind against income, the usual month as steps
// (or a table), cash over the next 12 months, the cushion, and the one-time costs.

import { useState } from "react";

import type { Monthly, UsualPart } from "../api/client";
import { CashAhead } from "../charts/CashAhead";
import { CushionBar } from "../charts/CushionBar";
import { StackedColumns } from "../charts/StackedColumns";
import { shortMonth } from "../charts/theme";
import { ChartBox } from "../charts/ChartBox";
import { stepsHeight, UsualSteps, type UsualStep } from "../charts/UsualSteps";
import { DataTable } from "../components/DataTable";
import { FigureRow } from "../components/FigureRow";
import { Panel } from "../components/Panel";
import { WordChoice } from "../components/WordChoice";
import { formatShortDay, formatDay } from "../format/dates";
import { formatMoney, MINUS } from "../format/money";
import { kindColors } from "../tokens/tokens";
import styles from "./MonthlyScreen.module.css";
import { dollars, percentText } from "./investmentParts";

export interface MonthlyScreenProps {
  monthly: Monthly;
}

type Usual = NonNullable<Monthly["usual"]>;

const KIND_NAMES = { scheduled: "Scheduled bills", everyday: "Everyday", one_time: "One-time" } as const;
const KINDS = ["scheduled", "everyday", "one_time"] as const;
const SHOW_OPTIONS = [
  { id: "steps", word: "Steps" },
  { id: "table", word: "Table" },
] as const;

const STEPS_TITLE = "A usual month, from income to what is left";

const months = (count: number) => `${count} ${count === 1 ? "month" : "months"}`;

/** Whole dollars on a chart's axis: $2,500, then $12.5k from $10,000 up. */
function tick(minor: number): string {
  const whole = minor / 100;
  if (Math.abs(whole) < 10000) return dollars(minor);
  return `${whole < 0 ? MINUS : ""}$${Number((Math.abs(whole) / 1000).toFixed(1))}k`;
}

const part = (usual: Usual, kind: UsualPart["kind"], essential: boolean) =>
  usual.parts.find((each) => each.kind === kind && each.essential === essential)?.amount.minor ?? 0;

/** The rows of a usual month, from income down to what the cash grows by. */
export function usualSteps(usual: Usual): UsualStep[] {
  const income = usual.income.minor;
  let left = income;
  const steps: UsualStep[] = [
    { label: "Income, scheduled", text: dollars(income), span: [0, income], kind: "whole" },
  ];
  const cost = (label: string, minor: number, color: UsualStep["color"]) => {
    const to = Math.max(0, left);
    left -= minor;
    steps.push({ label, text: `${MINUS}${dollars(minor)}`, span: [Math.max(0, left), to], kind: "part", color });
  };
  const subtotal = (label: string, text: string) =>
    steps.push({ label, text, span: [0, Math.max(0, left)], kind: "subtotal" });

  for (const kind of KINDS) cost(`${KIND_NAMES[kind]}, essential`, part(usual, kind, true), kindColors[kind].essential);
  subtotal("Essentials covered", dollars(income - usual.essential.minor));
  for (const kind of KINDS) cost(`${KIND_NAMES[kind]}, discretionary`, part(usual, kind, false), kindColors[kind].discretionary);
  subtotal("Left over", dollars(usual.left_over.minor));
  cost("Moved to investments", usual.to_investments.minor, "mark-muted");
  subtotal("Cash grows by", dollars(usual.cash_growth.minor, true));
  return steps;
}

function Figures({ monthly, usual }: { monthly: Monthly; usual: Usual }) {
  const { cushion, set_aside: setAside } = monthly;
  return (
    <FigureRow
      figures={[
        { label: "Income, a usual month", value: dollars(usual.income.minor), note: "recurring money in" },
        { label: "Spending", value: dollars(usual.spending.minor), note: `${dollars(usual.essential.minor)} essential` },
        {
          label: "Left over",
          value: dollars(usual.left_over.minor),
          note: usual.left_over_percent === null ? "no income" : `${percentText(usual.left_over_percent, false)} of income`,
        },
        {
          label: "One-time, set aside",
          value: setAside ? dollars(setAside.minor) : "not known",
          note: `a month, ${monthly.months_used}-month average`,
        },
        {
          label: "Cushion",
          value: cushion.months === null ? "not known" : `${cushion.months} months`,
          note: "of essential spending",
        },
      ]}
    />
  );
}

function EachMonth({ monthly }: { monthly: Monthly }) {
  const rows = monthly.months;
  const ahead = rows.filter((row) => row.ahead).length;
  const past = rows.length - ahead;
  const series = (kind: (typeof KINDS)[number]) => rows.map((row) => row[kind].minor);
  return (
    <Panel title="Each month" note={`${months(past)} and ${ahead} ahead`}>
      <ChartBox height={280} fallbackWidth={1180} grow="window">
        {(size) => (
          <StackedColumns
            title="Spending by kind in each month, against income"
            labels={rows.map((row) => shortMonth(`${row.month}-01`))}
            series={KINDS.map((kind) => ({
              name: KIND_NAMES[kind],
              color: kindColors[kind].essential,
              values: series(kind),
            }))}
            line={{ name: "Income", color: "text", values: rows.map((row) => row.income.minor) }}
            ahead={ahead}
            formatTick={tick}
            formatValue={(minor) => formatMoney(minor, "USD")}
            {...size}
          />
        )}
      </ChartBox>
    </Panel>
  );
}

function UsualMonth({ monthly, usual }: { monthly: Monthly; usual: Usual }) {
  const [show, setShow] = useState<"steps" | "table">("steps");
  const steps = usualSteps(usual);
  return (
    <Panel title="A usual month" note={`last ${months(monthly.months_used)}`}>
      <div className={styles.switch}>
        <WordChoice label="Show as" options={SHOW_OPTIONS} value={show} onChange={setShow} />
      </div>
      <div>
        {show === "steps" ? (
          <ChartBox height={stepsHeight(steps.length)} fallbackWidth={700}>
            {(size) => <UsualSteps title={STEPS_TITLE} steps={steps} width={size.width} />}
          </ChartBox>
        ) : (
          <DataTable
            caption={STEPS_TITLE}
            rows={steps}
            rowKey={(step) => step.label}
            columns={[
              { id: "step", header: "Step", rowHeader: true, cell: (step) => step.label },
              { id: "amount", header: "Amount", align: "right", cell: (step) => step.text },
            ]}
          />
        )}
      </div>
      {monthly.added_loans.length > 0 && (
        <ul className={styles.notes} aria-label="Loan payments added as bills">
          {monthly.added_loans.map((name) => (
            <li key={name}>{name}: payment added as a bill.</li>
          ))}
        </ul>
      )}
    </Panel>
  );
}

function Cash({ monthly }: { monthly: Monthly }) {
  const { cash_ahead: ahead, cushion } = monthly;
  return (
    <Panel title="Cash, the next 12 months" note={`from ${dollars(cushion.cash.minor)} today`}>
      {ahead.some((point) => point.bills.length > 0) && (
        <p className={styles.key}>
          <svg className={styles.ring} width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
            <circle cx="6" cy="6" r="4.5" />
          </svg>
          A month with bills beyond the usual, sized by their total
        </p>
      )}
      <ChartBox height={230} fallbackWidth={500}>
        {(size) => (
          <CashAhead
            title="Cash over the next 12 months"
            points={ahead.map((point, index) => ({
              label: index === 0 ? formatShortDay(point.on) : shortMonth(point.on),
              value: point.cash.minor,
              bills: point.bills.map((bill) => ({ name: bill.name, amount: bill.amount.minor })),
            }))}
            level={cushion.line ? { name: "3 months of essentials", value: cushion.line.minor } : undefined}
            formatTick={tick}
            formatValue={dollars}
            {...size}
          />
        )}
      </ChartBox>
    </Panel>
  );
}

function Cushion({ months: cushion }: { months: number }) {
  return (
    <Panel title="Cushion" note={`${cushion} months`}>
      <ChartBox height={58} fallbackWidth={500}>
        {(size) => <CushionBar months={cushion} formatMonths={(count) => `${count} months`} width={size.width} />}
      </ChartBox>
    </Panel>
  );
}

function OneTime({ monthly }: { monthly: Monthly }) {
  const { rows, total } = monthly.one_time;
  const count = rows.reduce((sum, row) => sum + row.count, 0);
  const span = months(monthly.months_used);
  return (
    <Panel title="One-time costs" note={`${count} in the last ${span}`}>
      {rows.length === 0 ? (
        <p className={styles.quiet}>None.</p>
      ) : (
        <div className={styles.scroll}>
          <DataTable
            caption={`One-time costs of the last ${span}`}
            rows={rows}
            rowKey={(row) => `${row.on ?? "group"} ${row.name}`}
            columns={[
              {
                id: "when",
                header: "When",
                rowHeader: true,
                cell: (row) => (row.on === null ? `${row.count} payments` : formatDay(row.on)),
              },
              { id: "what", header: "What", cell: (row) => row.name },
              { id: "category", header: "Category", cell: (row) => row.category ?? "" },
              {
                id: "essential",
                header: "",
                cell: (row) => <span className={styles.quiet}>{row.essential ? "essential" : "discretionary"}</span>,
              },
              {
                id: "amount",
                header: "Amount",
                align: "right",
                cell: (row) => <span title={formatMoney(row.amount.minor, row.amount.currency)}>{dollars(row.amount.minor)}</span>,
              },
            ]}
            total={{ when: span, amount: <span title={formatMoney(total.minor, total.currency)}>{dollars(total.minor)}</span> }}
          />
        </div>
      )}
    </Panel>
  );
}

export function MonthlyScreen({ monthly }: MonthlyScreenProps) {
  const { usual, cushion } = monthly;
  if (usual === null) {
    return (
      <Panel title="Monthly">
        <p className={styles.quiet}>Not yet a whole month of history.</p>
      </Panel>
    );
  }
  return (
    <div className={styles.stack}>
      <Figures monthly={monthly} usual={usual} />
      <EachMonth monthly={monthly} />
      <div className={styles.columns}>
        <UsualMonth monthly={monthly} usual={usual} />
        <div className={styles.column}>
          {monthly.cash_ahead.length > 0 && <Cash monthly={monthly} />}
          {cushion.months !== null && <Cushion months={cushion.months} />}
        </div>
      </div>
      <OneTime monthly={monthly} />
    </div>
  );
}
