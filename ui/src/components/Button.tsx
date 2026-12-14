// A button. "main" is the one action a screen is for, "plain" is any other,
// and "link" is a quiet action written as underlined words.

import type { ReactNode } from "react";

import styles from "./Button.module.css";

export interface ButtonProps {
  children: ReactNode;
  kind?: "main" | "plain" | "link";
  /** A submit button sends the form it is in when Enter is pressed. */
  type?: "button" | "submit";
  disabled?: boolean;
  /** Take an equal share of the row, beside other growing buttons. */
  grow?: boolean;
  /** The shorter button, for a table row or a side panel. */
  compact?: boolean;
  onClick?: () => void;
}

export function Button({
  children,
  kind = "plain",
  type = "button",
  disabled = false,
  grow = false,
  compact = false,
  onClick,
}: ButtonProps) {
  const classes = [styles[kind], grow ? styles.grow : "", compact ? styles.compact : ""].filter(Boolean).join(" ");
  return (
    <button type={type} className={classes} disabled={disabled} onClick={onClick}>
      {children}
    </button>
  );
}
