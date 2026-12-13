// A message that something was refused. It carries a "!" mark as well as the
// loss colour, so it does not depend on colour alone (requirement 7.18), and
// it is announced to screen readers when it appears.

import type { ReactNode } from "react";

import styles from "./Notice.module.css";

export interface NoticeProps {
  /** What was refused, in one sentence. */
  message: string;
  /** What to do next, such as how long to wait. */
  children?: ReactNode;
}

export function Notice({ message, children }: NoticeProps) {
  return (
    <div role="alert" className={styles.notice}>
      <span aria-hidden="true" className={styles.mark}>
        !
      </span>
      <div>
        <p className={styles.message}>{message}</p>
        {children && <p className={styles.next}>{children}</p>}
      </div>
    </div>
  );
}
