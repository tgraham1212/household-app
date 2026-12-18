// A titled part of a screen, opened by a rule across its top.

import { useId, type ReactNode } from "react";

import styles from "./Panel.module.css";

export interface PanelProps {
  /** The panel's heading. */
  title: string;
  /** A short quiet note at the right of the heading, such as the period shown. */
  note?: ReactNode;
  /** Something that sits beside the heading, such as a count and a way to clear it. */
  beside?: ReactNode;
  children: ReactNode;
}

export function Panel({ title, note, beside, children }: PanelProps) {
  const headingId = useId();
  return (
    <section className={styles.panel} aria-labelledby={headingId}>
      <div className={styles.head}>
        <h2 id={headingId} className={styles.title}>
          {title}
        </h2>
        {beside && <span className={styles.beside}>{beside}</span>}
        {note && <span className={styles.note}>{note}</span>}
      </div>
      {children}
    </section>
  );
}
