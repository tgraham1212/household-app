// Builds the two files generated from the token list: the stylesheet of CSS
// variables and the browser-tab icon. `npm run tokens` writes them; a test
// fails if the committed files differ from what this module produces.

import { tokenHex } from "./hex.ts";
import { icon, ICON_GRID } from "./icon.ts";
import { colors, fonts, radius, shading, spacing, textSizes, type Oklch } from "./tokens.ts";

const HEADER = "/* Generated from tokens.ts by `npm run tokens`. Do not edit by hand. */";

function oklchCss([l, c, h]: Oklch): string {
  return `oklch(${l} ${c} ${h})`;
}

export function tokensCss(): string {
  const lines = [
    ...Object.entries(colors).map(([name, value]) => `--color-${name}: ${oklchCss(value)};`),
    `--shade-min: ${shading.minPercent}%;`,
    `--shade-max: ${shading.maxPercent}%;`,
    ...Object.entries(fonts).map(([name, value]) => `--font-${name}: ${value};`),
    ...Object.entries(textSizes).map(([name, value]) => `--text-${name}: ${value}px;`),
    ...Object.entries(spacing).map(([name, value]) => `--space-${name}: ${value}px;`),
    `--radius: ${radius}px;`,
  ];
  return `${HEADER}\n:root {\n${lines.map((line) => `  ${line}`).join("\n")}\n}\n`;
}

// The icon in the accent colour on a dark tile, so it shows on a light or a
// dark browser tab.
export function faviconSvg(): string {
  const ink = tokenHex("accent");
  const tile = tokenHex("surface-band");
  const { roof, chimney, door, rules } = icon;
  const rect = (r: { x: number; y: number; width: number; height: number }) =>
    `<rect x="${r.x}" y="${r.y}" width="${r.width}" height="${r.height}" fill="${ink}"/>`;
  return [
    `<!-- Generated from tokens.ts by \`npm run tokens\`. Do not edit by hand. -->`,
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${ICON_GRID} ${ICON_GRID}">`,
    `<rect width="${ICON_GRID}" height="${ICON_GRID}" rx="7" fill="${tile}"/>`,
    `<g transform="translate(4 4) scale(0.75)">`,
    `<path d="${roof.path}" fill="none" stroke="${ink}" stroke-width="${roof.strokeWidth}" stroke-linecap="round" stroke-linejoin="round"/>`,
    `<path d="${chimney.path}" fill="${ink}"/>`,
    rect(door),
    ...rules.map(rect),
    `</g>`,
    `</svg>`,
    ``,
  ].join("\n");
}
