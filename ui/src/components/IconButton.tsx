// A small square button drawn with an icon and no words. Its name is read out
// by screen readers and shown as a tooltip. The current one is a filled
// "paper" button, like the current tab.

import type { ReactNode } from "react";

import styles from "./IconButton.module.css";

export interface IconButtonProps {
  /** What the button does, in a word or two: read out, and shown on hover. */
  label: string;
  /** The icon, such as GearIcon. */
  children: ReactNode;
  /** The place the button leads to is open. */
  current?: boolean;
  onClick?: () => void;
}

export function IconButton({ label, children, current = false, onClick }: IconButtonProps) {
  return (
    <button
      type="button"
      className={styles.button}
      aria-label={label}
      title={label}
      aria-current={current ? "page" : undefined}
      onClick={onClick}
    >
      {children}
    </button>
  );
}
