// Reset the password of a profile whose password is forgotten: with its
// recovery key, or on this PC with the owner's Windows account
// (requirements 8.8, 8.10 and 8.11).

import { useState, type FormEvent } from "react";

import { Refusal, type WayIn } from "../api/client";
import { Button } from "../components/Button";
import { Notice } from "../components/Notice";
import { Plate } from "../components/Plate";
import { TextField } from "../components/TextField";
import { NO_ANSWER } from "./attempt";
import { NOT_THE_SAME, PASSWORD_RULE } from "./NewProfileScreen";
import styles from "./screens.module.css";

type Field = "key" | "password" | "again";

export interface ResetPasswordScreenProps {
  /** The name of the profile whose password is being reset. */
  profile: string;
  onReset: (newPassword: string, wayIn: WayIn) => Promise<void>;
  onBack: () => void;
  /** For the living style guide: the screen as it is after a refusal. */
  initialRefusal?: { message: string; field: Field | null };
  /** For the living style guide: the screen with the Windows account chosen. */
  initialWindowsAccount?: boolean;
}

// Which field a refusal from the engine is about, going by its wording.
function fieldOf(refusal: Refusal): Field | null {
  if (refusal.message.includes("recovery key")) return "key";
  if (refusal.message.includes("password is at least")) return "password";
  return null;
}

export function ResetPasswordScreen({
  profile,
  onReset,
  onBack,
  initialRefusal,
  initialWindowsAccount = false,
}: ResetPasswordScreenProps) {
  const [recoveryKey, setRecoveryKey] = useState("");
  const [windowsAccount, setWindowsAccount] = useState(initialWindowsAccount);
  const [password, setPassword] = useState("");
  const [again, setAgain] = useState("");
  const [refused, setRefused] = useState<{ message: string; field: Field | null } | null>(
    initialRefusal ?? null,
  );
  const [busy, setBusy] = useState(false);

  const switchTo = (windows: boolean) => {
    setWindowsAccount(windows);
    setRefused(null);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (busy) return;
    if (password !== again) {
      setRefused({ message: NOT_THE_SAME, field: "again" });
      return;
    }
    setBusy(true);
    try {
      await onReset(password, windowsAccount ? { windowsAccount: true } : { recoveryKey });
    } catch (error) {
      const refusal = error instanceof Refusal ? error : new Refusal(0, NO_ANSWER);
      setRefused({ message: refusal.message, field: fieldOf(refusal) });
      setBusy(false);
    }
  };

  return (
    <Plate heading={`Reset the password for ${profile}`} width="medium">
      <form className={styles.form} onSubmit={submit} autoComplete="off" noValidate>
        {windowsAccount ? (
          <p>
            Using my Windows account <span className={styles.aside}>(this PC only)</span>.{" "}
            <Button kind="link" onClick={() => switchTo(false)}>
              Use the recovery key
            </Button>
          </p>
        ) : (
          <>
            <TextField
              label="Recovery key"
              value={recoveryKey}
              onChange={setRecoveryKey}
              wrong={refused?.field === "key"}
              autoFocus
            />
            <p>
              <Button kind="link" onClick={() => switchTo(true)}>
                No recovery key? Use my Windows account
              </Button>{" "}
              <span className={styles.aside}>(this PC only)</span>
            </p>
          </>
        )}
        <TextField
          label="New password"
          kind="password"
          value={password}
          onChange={setPassword}
          hint={PASSWORD_RULE}
          wrong={refused?.field === "password"}
        />
        <TextField
          label="New password again"
          kind="password"
          value={again}
          onChange={setAgain}
          wrong={refused?.field === "again"}
        />
        {refused && <Notice message={refused.message} />}
        <Button kind="main" type="submit" disabled={busy}>
          Set new password
        </Button>
      </form>
      <div className={styles.links}>
        <Button kind="link" onClick={onBack}>
          Back to sign in
        </Button>
      </div>
    </Plate>
  );
}
