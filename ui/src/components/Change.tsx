// A change shown as a signed percentage (requirements 7.7 and 7.8).
//
// A gain or loss is never told by colour alone: it always carries a plus or
// minus sign, and an arrow for a quick read.

import { MINUS } from "../format/money";
import styles from "./Change.module.css";

export interface ChangeProps {
  /** The change in percent, for example 4.2 for a rise of 4.2 percent. */
  percent: number;
  /** For spending, where a rise is the bad direction: a rise takes the loss colour and a fall the gain colour. */
  riseIsLoss?: boolean;
}

export type Direction = "gain" | "loss" | "none";

// The text and direction of a change. The sign is decided after rounding to
// 1 decimal place, so a change that rounds to 0.0 has no sign and no colour.
export function describeChange(percent: number): { text: string; direction: Direction } {
  const tenths = Math.round(Math.abs(percent) * 10);
  const digits = `${Math.floor(tenths / 10)}.${tenths % 10}%`;
  if (tenths === 0) return { text: digits, direction: "none" };
  return percent > 0
    ? { text: `+${digits}`, direction: "gain" }
    : { text: `${MINUS}${digits}`, direction: "loss" };
}

const ARROWS: Record<Direction, string> = { gain: "▲", loss: "▼", none: "" };

const SWAPPED: Record<Direction, Direction> = { gain: "loss", loss: "gain", none: "none" };

export function Change({ percent, riseIsLoss = false }: ChangeProps) {
  const { text, direction } = describeChange(percent);
  // The sign and arrow follow the number; the colour follows whether it is good news.
  const colour = riseIsLoss ? SWAPPED[direction] : direction;
  return (
    <span className={`figures ${styles.change}`} data-direction={colour}>
      {direction !== "none" && (
        <span className={styles.arrow} aria-hidden="true">
          {ARROWS[direction]}
        </span>
      )}
      <span>{text}</span>
    </span>
  );
}
