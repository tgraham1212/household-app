// The recovery key of a profile that has just been created. It is shown once;
// Continue is offered only after the tick box says it has been saved
// (requirement 8.7).

import { useState } from "react";

import { Button } from "../components/Button";
import { Checkbox } from "../components/Checkbox";
import { KeyGrid } from "../components/KeyGrid";
import { Notice } from "../components/Notice";
import { Plate } from "../components/Plate";
import styles from "./screens.module.css";

export const SAVED = "I have saved this key. It will not be shown again.";

export interface RecoveryKeyScreenProps {
  /** The name of the new profile. */
  profile: string;
  /** The key, or null when the screen was reloaded and no longer holds it. */
  recoveryKey: string | null;
  /** Ask the engine to put the key on the clipboard. */
  onCopy: () => Promise<void>;
  /** The key has been saved: the engine forgets it and the profile is shown. */
  onContinue: () => Promise<void>;
  /** Print the screen. Left out, the browser's own print is used. */
  onPrint?: () => void;
}

export function RecoveryKeyScreen({ profile, recoveryKey, onCopy, onContinue, onPrint }: RecoveryKeyScreenProps) {
  const [saved, setSaved] = useState(false);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const run = async (action: () => Promise<void>, after?: () => void) => {
    setProblem(null);
    try {
      await action();
      after?.();
    } catch (error) {
      setProblem(error instanceof Error ? error.message : String(error));
    }
  };

  const proceed = async () => {
    setBusy(true);
    await run(onContinue);
    setBusy(false);
  };

  return (
    <Plate heading={`Recovery key for ${profile}`} width="wide">
      {recoveryKey && <KeyGrid recoveryKey={recoveryKey} />}
      <div className={`${styles.row} ${styles.screenOnly}`}>
        <Button grow onClick={() => void run(onCopy, () => setCopied(true))}>
          {copied ? "Copied" : "Copy"}
        </Button>
        <Button grow disabled={!recoveryKey} onClick={onPrint ?? (() => window.print())}>
          Print
        </Button>
      </div>
      {problem && <Notice message={problem} />}
      <div className={`${styles.form} ${styles.screenOnly}`}>
        <Checkbox label={SAVED} checked={saved} onChange={setSaved} />
        <Button kind="main" disabled={!saved || busy} onClick={() => void proceed()}>
          Continue
        </Button>
      </div>
    </Plate>
  );
}
