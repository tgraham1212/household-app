// The Overview's periods as words (requirement 11.23), in the style of the
// views: the chosen one is underlined in the accent colour. Each button says
// its full name to a screen reader.

import styles from "./PeriodChoice.module.css";

export type Period = "MTD" | "3M" | "6M" | "YTD" | "1Y";

export const PERIODS: readonly { id: Period; name: string }[] = [
  { id: "MTD", name: "Month to date" },
  { id: "3M", name: "3 months" },
  { id: "6M", name: "6 months" },
  { id: "YTD", name: "Year to date" },
  { id: "1Y", name: "12 months" },
];

export interface PeriodChoiceProps {
  value: Period;
  onChange: (period: Period) => void;
}

export function PeriodChoice({ value, onChange }: PeriodChoiceProps) {
  return (
    <span role="group" aria-label="Period" className={styles.group}>
      {PERIODS.map(({ id, name }) => (
        <button
          key={id}
          type="button"
          className={styles.period}
          aria-pressed={id === value}
          aria-label={name}
          onClick={() => onChange(id)}
        >
          {id}
        </button>
      ))}
    </span>
  );
}
