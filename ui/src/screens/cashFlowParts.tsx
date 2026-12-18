// Parts the Year grid, Calendar and By category views share: month names,
// figures in whole dollars, and a
// figure shaded against its row's usual month.

import type { CSSProperties, ReactNode } from "react";

import type { Amount } from "../api/client";
import { DataTable } from "../components/DataTable";
import { Money } from "../components/Money";
import { formatMoney, formatWholeUnits, MINUS } from "../format/money";
import { colorVar } from "../charts/theme";
import { shading } from "../tokens/tokens";
import { cashFlowColour } from "./cashFlowColours";
import styles from "./cashFlowParts.module.css";

const SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const LONG = new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric" });

function firstDay(month: string): Date {
  const [year, number] = month.split("-").map(Number);
  return new Date(year, number - 1, 1);
}

/** "2026-12" as "Dec". */
export function monthShort(month: string): string {
  return SHORT[Number(month.slice(5, 7)) - 1];
}

/** "2026-12" as "December 2026". */
export function monthLong(month: string): string {
  return LONG.format(firstDay(month));
}

/** The axis and pointer-box texts of a chart of amounts in one currency. */
export function moneyFormats(currency: string) {
  return {
    formatTick: (minor: number) => formatWholeUnits(Math.round(minor), currency),
    formatValue: (minor: number) => formatMoney(Math.round(minor), currency),
  };
}

/** An amount in whole units, quiet when it is nothing. */
export function Whole({ amount }: { amount: Amount }) {
  const money = <Money minor={amount.minor} currency={amount.currency} whole />;
  return amount.minor === 0 ? <span className={styles.quiet}>{money}</span> : money;
}

// Within 5% of usual is left plain; 30% and more takes the strongest shade.
const PLAIN_WITHIN = 0.05;
const STRONGEST_AT = 0.3;

/**
 * A month's figure in whole units, shaded warm when over its row's usual month
 * and cool when under. A month still under way, or a row with no usual month,
 * is left plain.
 */
export function ShadedWhole({ amount, usual, soFar = false }: { amount: Amount; usual: Amount | null; soFar?: boolean }) {
  const away = usual && usual.minor > 0 && !soFar ? amount.minor / usual.minor - 1 : 0;
  if (Math.abs(away) < PLAIN_WITHIN) {
    return (
      <span className={styles.cell}>
        <Whole amount={amount} />
      </span>
    );
  }
  const strength = Math.min(Math.abs(away), STRONGEST_AT) / STRONGEST_AT;
  const percent = shading.minPercent + (shading.maxPercent - shading.minPercent) * strength;
  return (
    <span
      className={styles.cell}
      data-shade={away > 0 ? "over" : "under"}
      style={{ "--shade": `${percent.toFixed(0)}%` } as CSSProperties}
    >
      <Whole amount={amount} />
    </span>
  );
}

/** What the shades mean, for the head of a shaded table. */
export function ShadeKey() {
  return (
    <span className={styles.key}>
      <span className={styles.swatch} data-shade="under" aria-hidden="true" />
      under usual
      <span className={styles.swatch} data-shade="over" aria-hidden="true" />
      over usual
    </span>
  );
}

/** A share of a whole as a percentage with one decimal; nothing when the whole is nothing. */
export function share(part: number, whole: number): string {
  return whole === 0 ? "" : `${((part * 100) / whole).toFixed(1)}%`;
}

/** A small square in the colour of the group or source at this place in the owner's order. */
export function ColourMark({ position }: { position: number }) {
  return <span className={styles.mark} style={{ background: colorVar(cashFlowColour(position)) }} aria-hidden="true" />;
}

/** The chart's panel (about two thirds) beside a column of smaller panels, as By category lays them out. */
export function ChartRow({ chart, side }: { chart: ReactNode; side: ReactNode }) {
  return (
    <div className={styles.chartRow}>
      <div className={styles.chartCell}>{chart}</div>
      <div className={styles.side}>{side}</div>
    </div>
  );
}

export interface ShareRow {
  key: string;
  name: string;
  total: Amount;
}

/** Each part's 12 months and share of the whole, with a thin bar; the first 7 take their colour. */
export function SharesTable({
  caption,
  heading,
  rows,
  whole,
  wholeName,
}: {
  caption: string;
  heading: string;
  rows: ShareRow[];
  whole: Amount;
  wholeName: string;
}) {
  const positioned = rows.map((row, position) => ({ ...row, position }));
  const biggest = Math.max(1, ...rows.map((row) => row.total.minor));
  return (
    <DataTable
      caption={caption}
      rows={positioned}
      rowKey={(row) => row.key}
      columns={[
        {
          id: "name",
          header: heading,
          rowHeader: true,
          cell: (row) => (
            <>
              <ColourMark position={row.position} />
              {row.name}
            </>
          ),
        },
        { id: "total", header: "12 months", align: "right", cell: (row) => <Money minor={row.total.minor} currency={row.total.currency} /> },
        { id: "share", header: "Share", align: "right", cell: (row) => <span className="figures">{share(row.total.minor, whole.minor)}</span> },
        {
          id: "bar",
          header: "",
          cell: (row) => (
            <span className={styles.track} aria-hidden="true">
              <span
                className={styles.bar}
                style={{
                  width: `${Math.max(0, (row.total.minor / biggest) * 100)}%`,
                  background: colorVar(cashFlowColour(row.position)),
                }}
              />
            </span>
          ),
        },
      ]}
      total={{
        name: wholeName,
        total: <Money minor={whole.minor} currency={whole.currency} />,
        share: rows.length > 0 ? <span className="figures">100.0%</span> : "",
      }}
    />
  );
}

/** "2026-03" as "Mar 2026". */
function monthWithYear(month: string): string {
  return `${monthShort(month)} ${month.slice(0, 4)}`;
}

/** A whole-dollar gap with its sign: "+12", "−1", or "0". */
function signedWhole(minor: number, currency: string): string {
  const dollars = Math.round(minor / 100);
  if (dollars === 0) return "0";
  return `${dollars > 0 ? "+" : MINUS}${formatWholeUnits(Math.abs(dollars) * 100, currency)}`;
}

/**
 * Each month's figure against the usual month, newest last. The month still under way is
 * marked "so far" and is not compared. With no usual month, only the figures show.
 */
export function EachMonth({
  caption,
  heading,
  months,
  values,
  usual,
  higherIsWorse = false,
}: {
  caption: string;
  heading: string;
  months: string[];
  values: Amount[];
  usual: Amount | null;
  /** True for spending, where a figure over the usual month is the bad direction. */
  higherIsWorse?: boolean;
}) {
  const soFar = months.length - 1;
  const rows = months.map((month, index) => ({ month, amount: values[index], index }));
  return (
    <DataTable
      caption={caption}
      rows={rows}
      rowKey={(row) => row.month}
      columns={[
        { id: "month", header: "Month", rowHeader: true, cell: (row) => (row.index === soFar ? `${monthShort(row.month)} so far` : monthWithYear(row.month)) },
        { id: "amount", header: heading, align: "right", cell: (row) => <Whole amount={row.amount} /> },
        ...(usual
          ? [
              {
                id: "against",
                header: "Against usual",
                align: "right" as const,
                cell: (row: (typeof rows)[number]) => {
                  if (row.index === soFar) return <span className={styles.quiet}>so far</span>;
                  const away = row.amount.minor - usual.minor;
                  const direction = Math.round(away / 100) === 0 ? "none" : (away > 0) === higherIsWorse ? "loss" : "gain";
                  return (
                    <span className={`figures ${styles.against}`} data-direction={direction}>
                      {signedWhole(away, usual.currency)}
                    </span>
                  );
                },
              },
            ]
          : []),
      ]}
    />
  );
}
