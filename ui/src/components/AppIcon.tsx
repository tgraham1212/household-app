// The app icon: a house standing on an accountant's double rule.
// The drawing lives in tokens/icon.ts, shared with the browser-tab icon.

import { icon, ICON_GRID } from "../tokens/icon";
import styles from "./AppIcon.module.css";

export interface AppIconProps {
  /** Width and height in pixels. */
  size?: number;
  /** A spoken name. Leave out when the icon sits beside the app's name. */
  title?: string;
}

export function AppIcon({ size = 26, title }: AppIconProps) {
  const { roof, chimney, door, rules } = icon;
  return (
    <svg
      className={styles.icon}
      width={size}
      height={size}
      viewBox={`0 0 ${ICON_GRID} ${ICON_GRID}`}
      role={title ? "img" : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
    >
      <path
        d={roof.path}
        fill="none"
        stroke="currentColor"
        strokeWidth={roof.strokeWidth}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d={chimney.path} fill="currentColor" />
      <rect {...door} fill="currentColor" />
      {rules.map((rule) => (
        <rect key={rule.y} {...rule} fill="currentColor" />
      ))}
    </svg>
  );
}
