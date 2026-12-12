import { useEffect, useState } from "react";

import { getStatus, type Status } from "./api/client";

type State =
  | { kind: "loading" }
  | { kind: "ready"; status: Status }
  | { kind: "engine-down" };

// The status screen. It is deliberately unstyled: appearance belongs to the
// living style guide, which is the next change.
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
    return <p>Starting…</p>;
  }

  if (state.kind === "engine-down") {
    return (
      <main>
        <h1>Household</h1>
        <p role="alert">The engine is not running.</p>
      </main>
    );
  }

  const { status } = state;
  return (
    <main>
      <h1>{status.app}</h1>
      <dl>
        <dt>Version</dt>
        <dd>{status.version}</dd>
        <dt>Open profile</dt>
        <dd>{status.profile ?? "No profile is open"}</dd>
      </dl>
    </main>
  );
}
