// The change in value over a period on one line: where it started, plus each
// part, equals where it is now, above a thin bar whose parts are in proportion.
// Answers "where did the growth come from?" quietly, without a chart of its own.

import { Fragment } from "react";

import type { ColorToken } from "../tokens/tokens";
import styles from "./ValueBreakdown.module.css";
import { colorVar } from "./theme";

export interface BreakdownPart {
  label: string;
  /** In minor units. */
  minor: number;
  color: ColorToken;
}

export interface ValueBreakdownProps {
  /** What the breakdown shows, read out by screen readers. */
  title: string;
  /** The value at the start first, then each part added to it. */
  parts: BreakdownPart[];
  /** What it all comes to. */
  end: { label: string; minor: number };
  /** Turns an amount into text. */
  formatValue: (minor: number) => string;
}

export function ValueBreakdown({ title, parts, end, formatValue }: ValueBreakdownProps) {
  // A part that took value away has no length on the bar; the line still says how much.
  const lengths = parts.map((part) => Math.max(0, part.minor));
  const whole = lengths.reduce((sum, length) => sum + length, 0);
  return (
    <figure className={`${styles.breakdown} figures`} aria-label={title}>
      <p className={styles.line}>
        {parts.map((part, index) => (
          <Fragment key={part.label}>
            {index > 0 && <span className={styles.sign}>+</span>}
            <span className={styles.part}>
              <span className={styles.swatch} style={{ background: colorVar(part.color) }} aria-hidden="true" />
              <span className={styles.label}>{part.label}</span>
              <strong>{formatValue(part.minor)}</strong>
            </span>
          </Fragment>
        ))}
        <span className={styles.sign}>=</span>
        <span className={styles.part}>
          <span className={styles.label}>{end.label}</span>
          <strong>{formatValue(end.minor)}</strong>
        </span>
      </p>
      <div className={styles.bar} aria-hidden="true">
        {parts.map((part, index) =>
          lengths[index] > 0 ? (
            <span
              key={part.label}
              data-part={part.label}
              className={styles.segment}
              style={{ flexGrow: lengths[index] / whole, background: colorVar(part.color) }}
            />
          ) : null,
        )}
      </div>
    </figure>
  );
}
