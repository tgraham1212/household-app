// One recurring item's due days as a row of dots (requirement 11.33). Every row shares one
// month axis, from the 1st of the first month to the end of the last, so the dots of the rows
// line up under the month names in the table heading. The drawing is under 60 pixels tall, so
// the screen-fill check treats it as a mark, not a chart.

import type { RecurringItem } from "../api/client";
import { monthShort } from "./cashFlowParts";
import styles from "./RecurringDots.module.css";

const DAY = 86_400_000;
const SMALLEST = 2.5;
const LARGEST = 8;
const HEIGHT = 2 * LARGEST + 4;

const at = (iso: string) => Date.UTC(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1, Number(iso.slice(8, 10)));

/** The months the dots are drawn over, as "YYYY-MM", oldest first. */
export type Months = readonly string[];

/** How an item's dots are drawn: money in, a bill, or a transfer that is not counted. */
export type DotKind = "in" | "bill" | "transfer";

export function dotKind(item: RecurringItem): DotKind {
  if (item.counts_as === "not_counted") return "transfer";
  return item.counts_as === "income" ? "in" : "bill";
}

/** A dot's radius: its area grows with the amount, over the largest amount in the view. */
export function dotRadius(minor: number, largest: number): number {
  if (largest <= 0) return SMALLEST;
  return Math.min(LARGEST, Math.max(SMALLEST, LARGEST * Math.sqrt(minor / largest)));
}

/** The share of the axis a day is at, as a percentage. */
function place(on: string, months: Months): number {
  const first = at(`${months[0]}-01`);
  const [year, month] = months[months.length - 1].split("-").map(Number);
  const end = Date.UTC(year, month, 1);
  return ((at(on) + DAY / 2 - first) / (end - first)) * 100;
}

/** The month names across the table heading, each centred over its month. */
export function MonthAxis({ months }: { months: Months }) {
  return (
    <span className={styles.axis} aria-hidden="true">
      {months.map((month, step) => (
        <span key={month} style={{ left: `${((step + 0.5) / months.length) * 100}%` }}>
          {monthShort(month)}
        </span>
      ))}
    </span>
  );
}

export function RecurringDots({ item, months, largest }: { item: RecurringItem; months: Months; largest: number }) {
  if (months.length === 0) return null;
  const kind = dotKind(item);
  const radius = dotRadius(item.amount.minor, largest);
  return (
    <svg
      className={styles.dots}
      height={HEIGHT}
      role="img"
      aria-label={`${item.vendor}: due ${item.due.length} ${item.due.length === 1 ? "time" : "times"} in 12 months`}
      data-kind={kind}
    >
      <line className={styles.base} x1="0" x2="100%" y1={HEIGHT / 2} y2={HEIGHT / 2} />
      {item.due.map((on) => (
        <circle key={on} className={styles.dot} data-on={on} cx={`${place(on, months)}%`} cy={HEIGHT / 2} r={radius} />
      ))}
    </svg>
  );
}
