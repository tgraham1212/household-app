// Names beside their colours, for charts (requirement 7.13): a colour is
// never the only thing that says which series is which.

import type { ColorToken } from "../tokens/tokens";
import styles from "./Legend.module.css";

export interface LegendItem {
  /** The series' name. */
  label: string;
  /** The colour token the series is drawn in. */
  color: ColorToken;
  /** How the series is drawn: a filled shape, a dot, a line, a dashed line or a faint band. */
  mark?: "box" | "dot" | "line" | "dashed" | "band";
}

export interface LegendProps {
  items: LegendItem[];
  /** What the legend is for, read out by screen readers. */
  label?: string;
}

export function Legend({ items, label = "Legend" }: LegendProps) {
  return (
    <ul className={styles.legend} aria-label={label}>
      {items.map(({ label: name, color, mark = "box" }) => (
        <li key={name} className={styles.item}>
          <span
            className={styles.mark}
            data-mark={mark}
            data-color={color}
            style={{ color: `var(--color-${color})` }}
            aria-hidden="true"
          />
          {name}
        </li>
      ))}
    </ul>
  );
}
