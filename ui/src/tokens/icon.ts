// The app icon: a house (roof, chimney, door) standing on an accountant's
// double rule. One drawing, on a 32-unit grid, shared by the AppIcon
// component and the generated browser-tab icon.

export const ICON_GRID = 32;

export const icon = {
  roof: { path: "M4 14.5L16 4.5L28 14.5", strokeWidth: 3 },
  chimney: { path: "M21 4H25V12L21 8.67Z" },
  door: { x: 13, y: 16, width: 6, height: 6 },
  rules: [
    { x: 4, y: 24, width: 24, height: 2 },
    { x: 4, y: 28, width: 24, height: 2 },
  ],
} as const;

// The header's two icon buttons, drawn on the same grid in the same manner:
// solid shapes, the roof's round-ended stroke and the door's square
// (chosen by the owner on 2026-12-13, round 3 of the accounts mock-ups).

/** Settings: an eight-tooth gear with a round hole. */
export const gearIcon = {
  path:
    "M13.64 5.77L13.81 2.17L18.19 2.17L18.36 5.77L21.56 7.10L24.23 4.67L27.33 7.77L24.90 10.44" +
    "L26.23 13.64L29.83 13.81L29.83 18.19L26.23 18.36L24.90 21.56L27.33 24.23L24.23 27.33" +
    "L21.56 24.90L18.36 26.23L18.19 29.83L13.81 29.83L13.64 26.23L10.44 24.90L7.77 27.33" +
    "L4.67 24.23L7.10 21.56L5.77 18.36L2.17 18.19L2.17 13.81L5.77 13.64L7.10 10.44L4.67 7.77" +
    "L7.77 4.67L10.44 7.10Z M11.5 16a4.5 4.5 0 1 0 9 0a4.5 4.5 0 1 0 -9 0Z",
} as const;

/** Lock: a padlock whose shackle is the roof's stroke and whose keyhole is the door. */
export const padlockIcon = {
  shackle: { path: "M10.5 15V10.5a5.5 5.5 0 0 1 11 0V15", strokeWidth: 3 },
  body: { path: "M6 14H26V28H6Z M13 18V24H19V18Z" },
} as const;
