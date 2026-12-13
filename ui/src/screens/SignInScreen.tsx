// Sign in: choose a profile and type its password (requirement 8.3).

import { useState, type FormEvent } from "react";

import type { ProfileList, Refusal } from "../api/client";
import { Button } from "../components/Button";
import { Plate } from "../components/Plate";
import { SelectField } from "../components/SelectField";
import { TextField } from "../components/TextField";
import { PasswordRefused, useAttempt } from "./attempt";
import styles from "./screens.module.css";

export interface SignInScreenProps {
  /** The profile names, which was used last, and the demo profile's published password. */
  list: ProfileList;
  onSignIn: (profile: string, password: string) => Promise<void>;
  onForgot: (profile: string) => void;
  onNewProfile: () => void;
  /** For the living style guide: the screen as it is after a refusal. */
  initialRefusal?: Refusal;
}

export function SignInScreen({ list, onSignIn, onForgot, onNewProfile, initialRefusal }: SignInScreenProps) {
  const [profile, setProfile] = useState(list.last_used ?? list.profiles[0] ?? "");
  const attempt = useAttempt((password) => onSignIn(profile, password), initialRefusal);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void attempt.send();
  };

  return (
    <Plate>
      <form className={styles.form} onSubmit={submit} autoComplete="off" noValidate>
        <SelectField label="Profile" options={list.profiles} value={profile} onChange={setProfile} />
        <TextField
          label="Password"
          kind="password"
          value={attempt.password}
          onChange={attempt.setPassword}
          wrong={attempt.refusal !== null}
          hint={profile === list.demo.name ? `The demo password is ${list.demo.password}` : undefined}
          autoFocus
        />
        {attempt.refusal && <PasswordRefused refusal={attempt.refusal} wait={attempt.wait} />}
        <Button kind="main" type="submit" disabled={attempt.busy || attempt.wait > 0}>
          {attempt.wait > 0 ? `Try again in ${attempt.wait} s` : "Sign in"}
        </Button>
      </form>
      <div className={styles.links}>
        <Button kind="link" onClick={() => onForgot(profile)}>
          Forgot the password?
        </Button>
        <Button kind="link" onClick={onNewProfile}>
          New profile
        </Button>
      </div>
    </Plate>
  );
}
