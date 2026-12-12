// The colour checks behind requirements 7.2 to 7.6.
//
// Each check returns a list of findings (plain sentences naming the token and
// the problem). An empty list means the rule is met. tokens.test.ts runs them
// on the real tokens and on deliberately broken copies, to prove each can fail.

import {
  differenceEuclidean,
  displayable,
  filterDeficiencyDeuter,
  filterDeficiencyProt,
  filterDeficiencyTrit,
  interpolate,
  wcagContrast,
  type Color,
} from "culori";

import type { Background, Oklch, Pairing } from "./tokens.ts";

export type Palette = Readonly<Record<string, Oklch>>;

export const TEXT_MINIMUM = 4.5;
export const MARK_MINIMUM = 3;
export const MAX_CATEGORIES = 8;
// Smallest allowed OKLab difference (times 100) between neighbouring category
// colours, as seen with each form of colour blindness.
export const COLOUR_BLIND_MINIMUM = 8;

function toColor([l, c, h]: Oklch): Color {
  return { mode: "oklch", l, c, h };
}

function describe(background: Background): string {
  return typeof background === "string"
    ? background
    : `${background.percent}% ${background.mix} mixed into ${background.into}`;
}

function resolve(palette: Palette, background: Background): Color {
  if (typeof background === "string") return toColor(palette[background]);
  const mix = interpolate(
    [toColor(palette[background.into]), toColor(palette[background.mix])],
    "rgb",
  );
  return mix(background.percent / 100);
}

// Requirement 7.2: every token is three OKLCH numbers a standard screen can show.
export function gamutFindings(palette: Palette): string[] {
  const findings: string[] = [];
  for (const [name, value] of Object.entries(palette)) {
    const [l, c, h] = value;
    const wellFormed =
      value.length === 3 &&
      value.every((part) => Number.isFinite(part)) &&
      l >= 0 && l <= 1 && c >= 0 && h >= 0 && h < 360;
    if (!wellFormed) {
      findings.push(`${name} is not an OKLCH value (lightness 0 to 1, chroma 0 and up, hue 0 to 360).`);
    } else if (!displayable(toColor(value))) {
      findings.push(`${name} is outside the sRGB range; lower its chroma.`);
    }
  }
  return findings;
}

// Requirements 7.3 and 7.4: each foreground reaches the minimum ratio on each of its backgrounds.
export function contrastFindings(
  palette: Palette,
  pairings: readonly Pairing[],
  minimum: number,
): string[] {
  const findings: string[] = [];
  for (const { foreground, on } of pairings) {
    for (const background of on) {
      const ratio = wcagContrast(toColor(palette[foreground]), resolve(palette, background));
      if (ratio < minimum) {
        findings.push(
          `${foreground} on ${describe(background)} has a contrast ratio of ` +
            `${ratio.toFixed(2)} to 1; it needs at least ${minimum} to 1.`,
        );
      }
    }
  }
  return findings;
}

// Requirement 7.5: between 1 and 8 category colours, each a different token.
export function categoryFindings(palette: Palette, order: readonly string[]): string[] {
  const findings: string[] = [];
  if (order.length < 1 || order.length > MAX_CATEGORIES) {
    findings.push(`There are ${order.length} category colours; there must be between 1 and ${MAX_CATEGORIES}.`);
  }
  order.forEach((name, position) => {
    if (!(name in palette)) findings.push(`Category colour ${name} is not a token.`);
    if (order.indexOf(name) !== position) findings.push(`Category colour ${name} is listed twice.`);
  });
  return findings;
}

const SIMULATIONS = [
  ["protanopia", filterDeficiencyProt(1)],
  ["deuteranopia", filterDeficiencyDeuter(1)],
  ["tritanopia", filterDeficiencyTrit(1)],
] as const;

// Requirement 7.6: neighbouring category colours stay apart for colour-blind readers.
export function colourBlindFindings(palette: Palette, order: readonly string[]): string[] {
  const findings: string[] = [];
  const difference = differenceEuclidean("oklab");
  for (let i = 0; i + 1 < order.length; i++) {
    const [first, second] = [order[i], order[i + 1]];
    for (const [name, simulate] of SIMULATIONS) {
      const apart =
        difference(simulate(toColor(palette[first])), simulate(toColor(palette[second]))) * 100;
      if (apart < COLOUR_BLIND_MINIMUM) {
        findings.push(
          `${first} and ${second} differ by ${apart.toFixed(1)} under ${name}; ` +
            `they need at least ${COLOUR_BLIND_MINIMUM}.`,
        );
      }
    }
  }
  return findings;
}
