import { useCallback, useEffect, useRef, useState } from "react";

import {
  copyRecoveryKey,
  createProfile,
  forgetRecoveryKey,
  getStatus,
  listProfiles,
  lock,
  setNewPassword,
  signIn,
  type BackupStatus,
  type ProfileList,
  type Status,
} from "./api/client";
import styles from "./App.module.css";
import { AppHeader } from "./components/AppHeader";
import { Panel } from "./components/Panel";
import { LockedScreen } from "./screens/LockedScreen";
import { NewProfileScreen } from "./screens/NewProfileScreen";
import { RecoveryKeyScreen } from "./screens/RecoveryKeyScreen";
import { ResetPasswordScreen } from "./screens/ResetPasswordScreen";
import { SignInScreen } from "./screens/SignInScreen";

// How often the screen asks the engine whether the profile is still open. The
// engine closes it when the PC locks or sleeps; the screen must follow within
// 5 seconds (requirement 8.13).
export const STATUS_EVERY_MS = 2000;

type State =
  | { kind: "loading" }
  | { kind: "ready"; status: Status }
  | { kind: "engine-down" };

// Where the person has chosen to go from the sign-in or locked screen. The
// engine's state decides everything else.
type Detour =
  | { to: "new-profile" }
  | { to: "reset"; profile: string }
  | { to: "switch-profile" }
  | null;

const WHEN = new Intl.DateTimeFormat(undefined, { dateStyle: "long", timeStyle: "short" });

/** The one line the status panel gives the backup (requirement 9.8). */
export function backupLine(backup: BackupStatus | null): string {
  if (backup?.newest) return `Newest copy made ${WHEN.format(new Date(backup.newest))}`;
  return backup?.missed ?? "No backup was made at this sign-in.";
}

export default function App() {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [detour, setDetour] = useState<Detour>(null);
  const [list, setList] = useState<ProfileList | null>(null);
  // A new profile's recovery key, held only while its screen is shown.
  const recoveryKey = useRef<string | null>(null);

  const show = useCallback((status: Status) => {
    if (status.profile === null || !status.recovery_key_waiting) recoveryKey.current = null;
    if (status.profile !== null) setDetour(null);
    setState({ kind: "ready", status });
  }, []);

  const refresh = useCallback(
    () => getStatus().then(show, () => setState({ kind: "engine-down" })),
    [show],
  );

  useEffect(() => {
    void refresh();
  }, [refresh]);

  // While a profile is open, keep asking. When the engine reports it closed,
  // the state is replaced and nothing of the profile is left on the screen.
  const open = state.kind === "ready" && state.status.profile !== null;
  useEffect(() => {
    if (!open) return;
    const timer = setInterval(() => void refresh(), STATUS_EVERY_MS);
    return () => clearInterval(timer);
  }, [open, refresh]);

  // The profile names, for the sign-in screen. Asked for whenever no profile is open.
  useEffect(() => {
    if (state.kind !== "ready" || open) return;
    let cancelled = false;
    listProfiles().then(
      (found) => {
        if (!cancelled) setList(found);
      },
      () => {
        if (!cancelled) setState({ kind: "engine-down" });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [state.kind, open]);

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
  const openWith = async (profile: string, password: string) => show(await signIn(profile, password));

  if (status.profile !== null && status.recovery_key_waiting) {
    return (
      <RecoveryKeyScreen
        profile={status.profile}
        recoveryKey={recoveryKey.current}
        onCopy={copyRecoveryKey}
        onContinue={async () => {
          await forgetRecoveryKey();
          recoveryKey.current = null;
          await refresh();
        }}
      />
    );
  }

  if (status.profile !== null) {
    return (
      <div className={styles.page}>
        <AppHeader name={status.app} profile={status.profile} onLock={() => void lock().then(show, () => setState({ kind: "engine-down" }))} />
        <main>
          <Panel title="Status">
            <dl className={styles.facts}>
              <dt>Version</dt>
              <dd className="figures">{status.version}</dd>
              <dt>Open profile</dt>
              <dd>{status.profile}</dd>
              <dt>Backup</dt>
              <dd>{backupLine(status.backup)}</dd>
            </dl>
          </Panel>
        </main>
      </div>
    );
  }

  // No profile is open: one of the screens on the plate (requirement 7.17).
  if (detour?.to === "reset") {
    const profile = detour.profile;
    return (
      <ResetPasswordScreen
        profile={profile}
        onReset={async (newPassword, wayIn) => show(await setNewPassword(profile, newPassword, wayIn))}
        onBack={() => setDetour(null)}
      />
    );
  }

  if (list === null) {
    return <p className={styles.page}>Starting…</p>;
  }

  if (detour?.to === "new-profile" || list.profiles.length === 0) {
    return (
      <NewProfileScreen
        onCreate={async (name, password) => {
          const created = await createProfile(name, password);
          recoveryKey.current = created.recovery_key;
          await refresh();
        }}
        onBack={list.profiles.length > 0 ? () => setDetour(null) : undefined}
      />
    );
  }

  if (status.locked !== null && detour?.to !== "switch-profile") {
    const profile = status.locked;
    return (
      <LockedScreen
        profile={profile}
        onUnlock={(password) => openWith(profile, password)}
        onForgot={() => setDetour({ to: "reset", profile })}
        onSwitch={() => setDetour({ to: "switch-profile" })}
      />
    );
  }

  return (
    <SignInScreen
      list={list}
      onSignIn={openWith}
      onForgot={(profile) => setDetour({ to: "reset", profile })}
      onNewProfile={() => setDetour({ to: "new-profile" })}
    />
  );
}
