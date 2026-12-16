// Settings, Connections (requirement 10.16): each connection with when it was
// last refreshed and what needs attention; the last refresh's result; adding
// the logins already on this PC; connecting a new institution, and renewing.

import type { Connections, TakenOver } from "../api/client";
import { Button } from "../components/Button";
import { DataTable } from "../components/DataTable";
import { Notice } from "../components/Notice";
import { Panel } from "../components/Panel";
import { formatDay, formatMoment } from "../format/dates";
import styles from "./views.module.css";

export interface ConnectionsScreenProps {
  state: Connections;
  /** What adding the earlier logins came to, when it has just been done. */
  takenOver?: Pick<TakenOver, "taken" | "refused"> | null;
  onTakeOver: () => void;
  onConnect: () => void;
  onRenew: (connectionId: number) => void;
}

function Mark() {
  return (
    <span aria-hidden="true" className={styles.mark}>
      !
    </span>
  );
}

function used(state: Connections): string {
  return `${state.logins_used} of ${state.login_limit} logins used`;
}

export function ConnectionsScreen({ state, takenOver = null, onTakeOver, onConnect, onRenew }: ConnectionsScreenProps) {
  const { refresh, linking } = state;
  const left = state.login_limit - state.logins_used;
  return (
    <div className={styles.stack}>
      {state.waiting > 0 && (
        <Panel title={`${state.waiting} ${state.waiting === 1 ? "login" : "logins"} made earlier on this PC`} note={used(state)}>
          <div className={styles.row}>
            <Button kind="main" onClick={onTakeOver}>
              Add them to this profile
            </Button>
            <span className={styles.quiet}>Nothing is read until you choose Refresh.</span>
          </div>
        </Panel>
      )}

      {takenOver && takenOver.taken.length > 0 && <p role="status">Added: {takenOver.taken.join(", ")}.</p>}
      {takenOver?.refused.map((reason) => <Notice key={reason} message={reason} />)}

      {refresh.state === "running" && (
        <p role="status" className={styles.quiet}>
          {refresh.step ? `${refresh.step}.` : refresh.institution ? `Refreshing ${refresh.institution}.` : "Refreshing."}
        </p>
      )}
      {refresh.state === "finished" && (
        <Panel title="Last refresh" note={refresh.result.at ? formatMoment(refresh.result.at) : undefined}>
          <div className={styles.stack}>
            <p role="status">{refresh.result.message}</p>
            {refresh.result.prices && <p>{refresh.result.prices}</p>}
            {refresh.result.home_values && <p>{refresh.result.home_values}</p>}
            {refresh.result.connections.length > 0 && (
              <DataTable
                caption="What the last refresh read"
                rows={refresh.result.connections}
                rowKey={(row) => row.institution}
                columns={[
                  { id: "institution", header: "Institution", rowHeader: true, cell: (row) => row.institution },
                  {
                    id: "result",
                    header: "Result",
                    cell: (row) => (
                      <>
                        {!row.ok && <Mark />}
                        {row.message}
                        {row.notes.map((note) => (
                          <span key={note} className={styles.quiet}>
                            {" "}
                            {note}
                          </span>
                        ))}
                      </>
                    ),
                  },
                ]}
              />
            )}
          </div>
        </Panel>
      )}

      {linking.state === "waiting" && (
        <p role="status" className={styles.quiet}>
          Waiting for Plaid's page in your browser.
        </p>
      )}
      {linking.state === "finished" &&
        (linking.ok ? <p role="status">{linking.message}</p> : <Notice message={linking.message} />)}

      <Panel title="Connections" note={used(state)}>
        {state.connections.length === 0 ? (
          <p className={styles.quiet}>None yet.</p>
        ) : (
          <DataTable
            caption="Connections"
            rows={state.connections}
            rowKey={(row) => String(row.id)}
            columns={[
              { id: "institution", header: "Institution", rowHeader: true, cell: (row) => row.institution },
              {
                id: "refreshed",
                header: "Last refreshed",
                cell: (row) => (row.refreshed_at ? formatMoment(row.refreshed_at) : <span className={styles.quiet}>Never</span>),
              },
              {
                id: "ends",
                header: "Permission ends",
                cell: (row) => (row.permission_ends_on ? formatDay(row.permission_ends_on) : ""),
              },
              {
                id: "attention",
                header: "Needs attention",
                cell: (row) =>
                  row.attention.length === 0 ? (
                    <span className={styles.quiet}>Nothing</span>
                  ) : (
                    <ul className={styles.notes}>
                      {row.attention.map((note) => (
                        <li key={note}>
                          <Mark />
                          {note}
                        </li>
                      ))}
                    </ul>
                  ),
              },
              {
                id: "renew",
                header: "",
                align: "right",
                cell: (row) =>
                  row.attention.length > 0 && row.connected_here && state.can_connect ? (
                    <Button kind="link" disabled={linking.state === "waiting"} onClick={() => onRenew(row.id)}>
                      Renew
                    </Button>
                  ) : null,
              },
            ]}
          />
        )}
      </Panel>

      {state.can_connect && (
        <Panel title="Add">
          <div className={styles.row}>
            <Button disabled={left <= 0 || linking.state === "waiting"} onClick={onConnect}>
              Connect an institution
            </Button>
            <span className={styles.quiet}>
              {left > 0
                ? `Opens your browser. Uses 1 of the ${left} ${left === 1 ? "login" : "logins"} left, for good.`
                : `All ${state.login_limit} logins are used.`}
            </span>
          </div>
        </Panel>
      )}
    </div>
  );
}
