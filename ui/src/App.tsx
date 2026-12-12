import { useEffect, useState } from "react";

import { getStatus, type Status } from "./api/client";
import styles from "./App.module.css";
import { AppHeader } from "./components/AppHeader";
import { Panel } from "./components/Panel";

type State =
  | { kind: "loading" }
  | { kind: "ready"; status: Status }
  | { kind: "engine-down" };

// The status screen: the header, then the app's version and the open profile.
// The header has no menu yet; section tabs appear when the first section exists.
export default function App() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    getStatus()
      .then((status) => {
        if (!cancelled) setState({ kind: "ready", status });
      })
      .catch(() => {
        if (!cancelled) setState({ kind: "engine-down" });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (state.kind === "loading") {
    return <p className={styles.page}>Starting…</p>;
  }

  if (state.kind === "engine-down") {
    return (
      <div className={styles.page}>
        <AppHeader profile={null} />
        <main>
          <Panel title="Status">
            <p role="alert">The engine is not running.</p>
          </Panel>
        </main>
      </div>
    );
  }

  const { status } = state;
  return (
    <div className={styles.page}>
      <AppHeader name={status.app} profile={status.profile} />
      <main>
        <Panel title="Status">
          <dl className={styles.facts}>
            <dt>Version</dt>
            <dd className="figures">{status.version}</dd>
            <dt>Open profile</dt>
            <dd>{status.profile ?? "No profile is open"}</dd>
          </dl>
        </Panel>
      </main>
    </div>
  );
}
