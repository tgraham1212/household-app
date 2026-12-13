// Locked: the engine has closed the profile and holds nothing of it. The
// password opens it again (requirements 8.12 to 8.14).

import type { FormEvent } from "react";

import type { Refusal } from "../api/client";
import { Button } from "../components/Button";
import { Plate } from "../components/Plate";
import { TextField } from "../components/TextField";
import { PasswordRefused, useAttempt } from "./attempt";
import styles from "./screens.module.css";

export interface LockedScreenProps {
  /** The name of the locked profile. */
  profile: string;
  onUnlock: (password: string) => Promise<void>;
  onForgot: () => void;
  onSwitch: () => void;
  /** For the living style guide: the screen as it is after a refusal. */
  initialRefusal?: Refusal;
}

export function LockedScreen({ profile, onUnlock, onForgot, onSwitch, initialRefusal }: LockedScreenProps) {
  const attempt = useAttempt(onUnlock, initialRefusal);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void attempt.send();
  };

  return (
    <Plate heading={`${profile} is locked`}>
      <form className={styles.form} onSubmit={submit} autoComplete="off" noValidate>
        <TextField
          label="Password"
          kind="password"
          value={attempt.password}
          onChange={attempt.setPassword}
          wrong={attempt.refusal !== null}
          autoFocus
        />
        {attempt.refusal && <PasswordRefused refusal={attempt.refusal} wait={attempt.wait} />}
        <Button kind="main" type="submit" disabled={attempt.busy || attempt.wait > 0}>
          {attempt.wait > 0 ? `Try again in ${attempt.wait} s` : "Unlock"}
        </Button>
      </form>
      <div className={styles.links}>
        <Button kind="link" onClick={onForgot}>
          Forgot the password?
        </Button>
        <Button kind="link" onClick={onSwitch}>
          Switch profile
        </Button>
      </div>
    </Plate>
  );
}
