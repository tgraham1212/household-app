// Figures across the top of a screen, separated by hairlines. A figure may
// carry a small chart beside it and a quiet note beneath.

import type { ReactNode } from "react";

import styles from "./FigureRow.module.css";

export interface Figure {
  label: string;
  value: ReactNode;
  /** A quiet line beneath, such as a change or what the figure rests on. */
  note?: ReactNode;
  /** A small chart beside the value. */
  chart?: ReactNode;
}

export function FigureRow({ figures }: { figures: readonly Figure[] }) {
  return (
    <dl className={styles.row}>
      {figures.map(({ label, value, note, chart }) => (
        <div key={label} className={styles.figure}>
          <dt className={styles.label}>{label}</dt>
          <dd className={styles.body}>
            <span className={styles.valueLine}>
              <span className={`${styles.value} figures`}>{value}</span>
              {chart}
            </span>
            {note && <span className={styles.note}>{note}</span>}
          </dd>
        </div>
      ))}
    </dl>
  );
}
