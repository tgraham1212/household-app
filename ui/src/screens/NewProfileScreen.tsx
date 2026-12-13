// New profile: a name and a password, typed twice (requirements 3.4 and 8.4).

import { useState, type FormEvent } from "react";

import { Refusal } from "../api/client";
import { Button } from "../components/Button";
import { Notice } from "../components/Notice";
import { Plate } from "../components/Plate";
import { TextField } from "../components/TextField";
import { NO_ANSWER } from "./attempt";
import styles from "./screens.module.css";

export const NAME_RULE = "Letters, digits, hyphen and underscore.";
export const PASSWORD_RULE = "At least 12 characters.";
export const NOT_THE_SAME = "The two passwords are not the same.";

type Field = "name" | "password" | "again";

export interface NewProfileScreenProps {
  onCreate: (name: string, password: string) => Promise<void>;
  /** Back to the sign-in screen. Left out when there is no profile to sign in to. */
  onBack?: () => void;
  /** For the living style guide: the screen as it is after a refusal. */
  initialRefusal?: { message: string; field: Field };
}

// Which field a refusal from the engine is about, going by its code and wording.
function fieldOf(refusal: Refusal): Field | null {
  if (refusal.code === 409 || refusal.message.includes("profile name")) return "name";
  if (refusal.message.includes("password")) return "password";
  return null;
}

export function NewProfileScreen({ onCreate, onBack, initialRefusal }: NewProfileScreenProps) {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [again, setAgain] = useState("");
  const [refused, setRefused] = useState<{ message: string; field: Field | null } | null>(
    initialRefusal ?? null,
  );
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (busy) return;
    if (password !== again) {
      setRefused({ message: NOT_THE_SAME, field: "again" });
      return;
    }
    setBusy(true);
    try {
      await onCreate(name, password);
    } catch (error) {
      const refusal = error instanceof Refusal ? error : new Refusal(0, NO_ANSWER);
      setRefused({ message: refusal.message, field: fieldOf(refusal) });
      setBusy(false);
    }
  };

  return (
    <Plate heading="New profile">
      <form className={styles.form} onSubmit={submit} autoComplete="off" noValidate>
        <TextField
          label="Name"
          value={name}
          onChange={setName}
          hint={NAME_RULE}
          wrong={refused?.field === "name"}
          autoFocus
        />
        <TextField
          label="Password"
          kind="password"
          value={password}
          onChange={setPassword}
          hint={PASSWORD_RULE}
          wrong={refused?.field === "password"}
        />
        <TextField
          label="Password again"
          kind="password"
          value={again}
          onChange={setAgain}
          wrong={refused?.field === "again"}
        />
        {refused && <Notice message={refused.message} />}
        <Button kind="main" type="submit" disabled={busy}>
          Create profile
        </Button>
      </form>
      {onBack && (
        <div className={styles.links}>
          <Button kind="link" onClick={onBack}>
            Back to sign in
          </Button>
        </div>
      )}
    </Plate>
  );
}
