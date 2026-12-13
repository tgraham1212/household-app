// The gear and the padlock of the header's Settings and Lock buttons, drawn
// like the app icon. Both are decoration: the button around each carries its name.

import { gearIcon, ICON_GRID, padlockIcon } from "../tokens/icon";

export interface HeaderIconProps {
  /** Width and height in pixels. */
  size?: number;
}

export function GearIcon({ size = 18 }: HeaderIconProps) {
  return (
    <svg width={size} height={size} viewBox={`0 0 ${ICON_GRID} ${ICON_GRID}`} aria-hidden="true">
      <path d={gearIcon.path} fill="currentColor" fillRule="evenodd" />
    </svg>
  );
}

export function PadlockIcon({ size = 18 }: HeaderIconProps) {
  const { shackle, body } = padlockIcon;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${ICON_GRID} ${ICON_GRID}`} aria-hidden="true">
      <path d={shackle.path} fill="none" stroke="currentColor" strokeWidth={shackle.strokeWidth} strokeLinecap="round" />
      <path d={body.path} fill="currentColor" fillRule="evenodd" />
    </svg>
  );
}
