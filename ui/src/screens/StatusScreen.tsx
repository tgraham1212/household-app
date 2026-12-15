// Settings, Status: the app's version, the open profile, the newest backup
// copy (requirement 9.8), and the requests sent to RentCast from this PC this
// month (requirement 13.7).

import type { BackupStatus, Status } from "../api/client";
import { Panel } from "../components/Panel";
import styles from "./views.module.css";

const WHEN = new Intl.DateTimeFormat(undefined, { dateStyle: "long", timeStyle: "short" });

/** The one line the app gives the backup (requirement 9.8). */
export function backupLine(backup: BackupStatus | null): string {
  if (backup?.newest) return `Newest copy made ${WHEN.format(new Date(backup.newest))}`;
  return backup?.missed ?? "No backup was made at this sign-in.";
}

export interface StatusScreenProps {
  status: Status;
}

export function StatusScreen({ status }: StatusScreenProps) {
  return (
    <Panel title="Status">
      <dl className={styles.status}>
        <dt>Version</dt>
        <dd className="figures">{status.version}</dd>
        <dt>Open profile</dt>
        <dd>{status.profile}</dd>
        <dt>Backup</dt>
        <dd>{backupLine(status.backup)}</dd>
        <dt>RentCast this month</dt>
        <dd className="figures">
          {status.rentcast.this_month} of {status.rentcast.free}, the app stops at {status.rentcast.stop_at}
        </dd>
      </dl>
    </Panel>
  );
}
