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
