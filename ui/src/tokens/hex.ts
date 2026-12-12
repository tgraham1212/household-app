// Tokens as plain colour values, for code that cannot read CSS variables
// (a chart library that draws on a canvas, the browser-tab icon).

import { formatHex, modeOklch, modeRgb, useMode as registerMode } from "culori/fn";

import { colors, type ColorToken, type Oklch } from "./tokens.ts";

registerMode(modeOklch);
registerMode(modeRgb);

export function oklchToHex([l, c, h]: Oklch): string {
  return formatHex({ mode: "oklch", l, c, h });
}

export function tokenHex(token: ColorToken): string {
  return oklchToHex(colors[token]);
}
