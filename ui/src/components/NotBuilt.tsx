// What a view shows before it is built (requirement 7.19): one quiet line.

import styles from "./NotBuilt.module.css";

export function NotBuilt() {
  return <p className={styles.line}>Not built yet.</p>;
}
