// Parts the Year grid, Calendar and By category views share: month names,
// the Table or Charts choice for the header, figures in whole dollars, and a
// figure shaded against its row's usual month.

import type { CSSProperties } from "react";

import type { Amount } from "../api/client";
import { Money } from "../components/Money";
import { Switch } from "../components/Switch";
import { formatMoney, formatWholeUnits } from "../format/money";
import { shading } from "../tokens/tokens";
import styles from "./cashFlowParts.module.css";

export type ShowAs = "table" | "charts";

const SHOW_AS = [
  { id: "table", label: "Table" },
  { id: "charts", label: "Charts" },
] as const;

/** The Table or Charts choice, shown at the right of the views row. */
export function TableOrCharts({ value, onChange }: { value: ShowAs; onChange: (value: ShowAs) => void }) {
  return <Switch label="Show as" options={SHOW_AS} value={value} onChange={onChange} />;
}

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
