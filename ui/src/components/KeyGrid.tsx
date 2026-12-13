// A recovery key, set out as 8 groups of 4 characters in a 4 by 2 grid, large
// enough to copy down by hand without losing the place.

import styles from "./KeyGrid.module.css";

export interface KeyGridProps {
  /** The key as the engine issues it: 8 groups of 4 joined by hyphens. */
  recoveryKey: string;
}

const COLUMNS = 4;

export function KeyGrid({ recoveryKey }: KeyGridProps) {
  const groups = recoveryKey.split("-");
  return (
    <div role="group" aria-label={`Recovery key, ${groups.length} groups of 4`} className={styles.grid}>
      {groups.map((group, position) => {
        const row = Math.floor(position / COLUMNS);
        const banded = (row + (position % COLUMNS)) % 2 === 1;
        return (
          <span
            key={position}
            className={styles.group}
            data-banded={banded || undefined}
            data-first-row={row === 0 || undefined}
          >
            {group}
          </span>
        );
      })}
    </div>
  );
}
