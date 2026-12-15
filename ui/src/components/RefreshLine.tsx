// The refresh line at the right of the header: when the data was last
// refreshed, the Refresh button, and a mark when connections need attention.
// While a refresh runs, the button is switched off and the line says what is
// being read.

import { formatMoment } from "../format/dates";
import styles from "./RefreshLine.module.css";

export interface RefreshLineProps {
  /** When the data was last refreshed (an ISO time), or null when never. */
  refreshedAt: string | null;
  /** A refresh is running. */
  running?: boolean;
  /** The institution being read while a refresh runs, when known. */
  reading?: string | null;
  /** A step of the refresh after the institutions, said as it is, such as "Reading Zillow's home values". */
  step?: string | null;
  /** How many connections need attention. */
  toFix?: number;
  onRefresh?: () => void;
  /** Called when the attention mark is chosen: it leads to the connections. */
  onFix?: () => void;
}

export function RefreshLine({ refreshedAt, running = false, reading = null, step = null, toFix = 0, onRefresh, onFix }: RefreshLineProps) {
  let said: string;
  if (running) said = step ?? (reading ? `Refreshing ${reading}` : "Refreshing");
  else if (refreshedAt) said = `Refreshed ${formatMoment(refreshedAt, false)}`;
  else said = "Never refreshed";
  return (
    <div className={styles.line}>
      <span className={styles.said} role="status">
        {said}
      </span>
      {!running && toFix > 0 && (
        <button
          type="button"
          className={styles.fix}
          aria-label={`${toFix} to fix: ${toFix === 1 ? "a connection needs" : "connections need"} attention`}
          onClick={onFix}
        >
          <span aria-hidden="true" className={styles.mark}>
            !
          </span>
          {toFix} to fix
        </button>
      )}
      <button type="button" className={styles.refresh} disabled={running} onClick={onRefresh}>
        Refresh
      </button>
    </div>
  );
}
