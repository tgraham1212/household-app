// Figures across the top of a screen, separated by hairlines. A figure may
// carry a small chart beside it and a quiet note beneath.

import type { CSSProperties, ReactNode } from "react";

import styles from "./FigureRow.module.css";

export interface Figure {
  label: string;
  value: ReactNode;
  /** A quiet line beneath, such as a change or what the figure rests on. */
  note?: ReactNode;
  /** A small chart beside the value. */
  chart?: ReactNode;
}

export interface FigureRowProps {
  figures: readonly Figure[];
  /**
   * Keep each figure on one line, side by side; on a narrow window the figures
   * fall onto two lines rather than wrapping inside a figure.
   */
  noWrap?: boolean;
}

export function FigureRow({ figures, noWrap = false }: FigureRowProps) {
  return (
    <dl
      className={styles.row}
      data-layout={noWrap ? "no-wrap" : undefined}
      style={noWrap ? ({ "--figures": figures.length } as CSSProperties) : undefined}
    >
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
