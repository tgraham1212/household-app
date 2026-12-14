// Ask the engine for a screen's data (design Decision 7 of frame-cash-flow).
// The question is asked again whenever one of its inputs changes, such as the
// period chosen or the refresh counter, and an answer that arrives after the
// screen has closed or moved on is dropped.

import { useEffect, useState } from "react";

/**
 * The engine's latest answer to `ask`, or null until the first one arrives.
 * With `ask` null nothing is asked. A failure is passed to `onFailed`.
 */
export function useEngine<T>(
  ask: (() => Promise<T>) | null,
  inputs: readonly unknown[],
  onFailed: (error: unknown) => void,
): T | null {
  const [answer, setAnswer] = useState<T | null>(null);

  useEffect(() => {
    if (ask === null) return;
    let current = true;
    ask().then(
      (found) => current && setAnswer(() => found),
      (error: unknown) => current && onFailed(error),
    );
    return () => {
      current = false;
    };
    // The inputs stand for everything `ask` depends on.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ask === null, ...inputs]);

  return answer;
}
