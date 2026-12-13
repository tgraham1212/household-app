// What the sign-in and locked screens share: one password attempt at a time,
// the engine's refusal, and the wait counting down (requirement 8.6).

import { useEffect, useState } from "react";

import { Refusal } from "../api/client";
import { Notice } from "../components/Notice";

export const NO_ANSWER = "The engine did not answer. Try again.";

/** Seconds left of a wait, counting down to 0. It is measured against the clock,
 *  so it stays right if the window was in the background for a while. */
export function useCountdown(initial = 0): [number, (seconds: number) => void] {
  const [until, setUntil] = useState(() => Date.now() + initial * 1000);
  const [left, setLeft] = useState(initial);
  useEffect(() => {
    const remaining = () => Math.max(0, Math.ceil((until - Date.now()) / 1000));
    setLeft(remaining());
    if (remaining() === 0) return;
    const timer = setInterval(() => {
      setLeft(remaining());
      if (remaining() === 0) clearInterval(timer);
    }, 250);
    return () => clearInterval(timer);
  }, [until]);
  const start = (seconds: number) => {
    setUntil(Date.now() + seconds * 1000);
    setLeft(seconds);
  };
  return [left, start];
}

export interface Attempt {
  password: string;
  setPassword: (password: string) => void;
  /** The last refusal, until the next attempt. */
  refusal: Refusal | null;
  /** Seconds before another password will be looked at. */
  wait: number;
  busy: boolean;
  /** Send the password. On a refusal the field is emptied and the wait starts. */
  send: () => Promise<void>;
}

export function useAttempt(
  submit: (password: string) => Promise<void>,
  initialRefusal: Refusal | null = null,
): Attempt {
  const [password, setPassword] = useState("");
  const [refusal, setRefusal] = useState<Refusal | null>(initialRefusal);
  const [wait, setWait] = useCountdown(initialRefusal?.waitSeconds ?? 0);
  const [busy, setBusy] = useState(false);

  const send = async () => {
    if (busy || wait > 0) return;
    setBusy(true);
    try {
      await submit(password);
      setRefusal(null);
    } catch (error) {
      const refused = error instanceof Refusal ? error : new Refusal(0, NO_ANSWER);
      setRefusal(refused);
      setWait(refused.waitSeconds ?? 0);
    } finally {
      // A password is never left in the field after it has been sent.
      setPassword("");
      setBusy(false);
    }
  };

  return { password, setPassword, refusal, wait, busy, send };
}

/** The refusal of a password, with the wait while one is running. */
export function PasswordRefused({ refusal, wait }: { refusal: Refusal; wait: number }) {
  // During a wait the engine does not look at the password at all (code 429).
  const message = refusal.code === 429 ? "That password was not tried." : refusal.message;
  return (
    <Notice message={message}>
      {wait > 0 ? `You can try again in ${wait} ${wait === 1 ? "second" : "seconds"}.` : undefined}
    </Notice>
  );
}
