// @vitest-environment node
// Requirements 7.2 to 7.6: the colour tokens meet the colour standard.
// Each rule is run on the real tokens, then on a broken copy to prove it can fail.

import { readFileSync } from "node:fs";

import { expect, test } from "vitest";

import {
  categoryFindings,
  colourBlindFindings,
  contrastFindings,
  gamutFindings,
  MARK_MINIMUM,
  TEXT_MINIMUM,
  type Palette,
} from "./checks";
import { faviconSvg, tokensCss } from "./generate";
import { oklchToHex, tokenHex } from "./hex";
import { categoryColor, categoryColors, colors, kindOrder, pairings } from "./tokens";

const withChange = (change: Palette): Palette => ({ ...colors, ...change });

test("every colour token is an OKLCH value inside sRGB", () => {
  expect(gamutFindings(colors)).toEqual([]);

  const tooVivid = gamutFindings(withChange({ "category-1": [0.56, 0.4, 250.2] }));
  expect(tooVivid).toEqual(["category-1 is outside the sRGB range; lower its chroma."]);
  const malformed = gamutFindings(withChange({ text: [94, 0.02, 95] }));
  expect(malformed[0]).toContain("text is not an OKLCH value");
});

test("text reaches 4.5 to 1 on every background it is used on", () => {
  expect(contrastFindings(colors, pairings.text, TEXT_MINIMUM)).toEqual([]);

  const faint = contrastFindings(withChange({ "text-quiet": [0.45, 0.025, 130] }), pairings.text, TEXT_MINIMUM);
  expect(faint.length).toBe(3);
  expect(faint[0]).toMatch(/^text-quiet on surface has a contrast ratio of \d\.\d\d to 1; it needs at least 4\.5 to 1\.$/);
});

test("text stays readable on the strongest cell shading", () => {
  const shaded = pairings.text[0].on.filter((background) => typeof background !== "string");
  expect(shaded.length).toBe(2);

  const paleText = contrastFindings(withChange({ text: [0.6, 0.02, 95] }), pairings.text, TEXT_MINIMUM);
  expect(paleText.some((finding) => finding.includes("40% diverge-warm mixed into surface"))).toBe(true);
});

test("chart marks and focus rings reach 3 to 1", () => {
  expect(contrastFindings(colors, pairings.marks, MARK_MINIMUM)).toEqual([]);

  const dark = contrastFindings(withChange({ "category-6": [0.4, 0.105, 340] }), pairings.marks, MARK_MINIMUM);
  expect(dark.length).toBe(2);
  expect(dark[0]).toContain("category-6 on surface has a contrast ratio of");
});

test("category colours are a fixed list of at most 8", () => {
  expect(categoryFindings(colors, categoryColors)).toEqual([]);
  expect(categoryColors.length).toBeGreaterThanOrEqual(1);
  expect(categoryColors.length).toBeLessThanOrEqual(8);

  // The same position always gives the same colour; positions past the list share one.
  expect(categoryColor(2)).toBe("category-3");
  expect(categoryColor(2)).toBe(categoryColor(2));
  expect(categoryColor(categoryColors.length)).toBe("mark-muted");

  const nine = [...categoryColors, "accent", "gain"];
  expect(categoryFindings(colors, nine)).toEqual([
    "There are 9 category colours; there must be between 1 and 8.",
  ]);
  expect(categoryFindings(colors, ["category-1", "category-1"])).toEqual([
    "Category colour category-1 is listed twice.",
  ]);
});

test("neighbouring category colours stay apart for colour-blind readers", () => {
  expect(colourBlindFindings(colors, categoryColors)).toEqual([]);

  const alike = colourBlindFindings(withChange({ "category-2": [0.57, 0.1, 245] }), categoryColors);
  expect(alike.length).toBeGreaterThanOrEqual(3);
  expect(alike[0]).toMatch(/^category-1 and category-2 differ by \d+\.\d under protanopia; they need at least 8\.$/);
});

test("the kinds of spending stay apart for colour-blind readers, in the order they are shown", () => {
  expect(colourBlindFindings(colors, kindOrder)).toEqual([]);
  expect(colourBlindFindings(colors, ["kind-scheduled", "kind-one-time"])).toEqual([]);

  const alike = colourBlindFindings(withChange({ "kind-everyday": [0.57, 0.1, 245] }), kindOrder);
  expect(alike[0]).toMatch(/^kind-scheduled and kind-everyday differ by \d+\.\d under /);
});

test("category tokens reproduce the approved hex values", () => {
  const approved = ["#4078b0", "#32ada7", "#9b6824", "#158eab", "#9a8532", "#93527f", "#d6827c"];
  expect(categoryColors.map(tokenHex)).toEqual(approved);
});

test("a token can be read as a plain colour value", () => {
  expect(tokenHex("surface")).toBe("#09100d");
  expect(tokenHex("accent")).toBe("#e5d090");
  expect(oklchToHex([1, 0, 0])).toBe("#ffffff");
});

test("generated files match the token list", () => {
  const committed = (path: string) =>
    readFileSync(new URL(path, import.meta.url), "utf8").replace(/\r\n/g, "\n");

  expect(committed("./tokens.css"), "run `npm run tokens`").toBe(tokensCss());
  expect(committed("../../public/favicon.svg"), "run `npm run tokens`").toBe(faviconSvg());
  expect(tokensCss()).toContain("--color-surface: oklch(0.165 0.014 165);");
});

test("field and button outlines reach 3 to 1", () => {
  expect(contrastFindings(colors, pairings.outlines, MARK_MINIMUM)).toEqual([]);

  // The mock-ups drew outlines in the table-rule colour, which falls short on both
  // backgrounds. That measurement is why rule-control exists.
  const asDrawn = contrastFindings(
    withChange({ "rule-control": colors["rule-axis"] }),
    pairings.outlines,
    MARK_MINIMUM,
  );
  expect(asDrawn.length).toBe(2);
  expect(asDrawn[0]).toMatch(/^rule-control on surface has a contrast ratio of \d\.\d\d to 1; it needs at least 3 to 1\.$/);
});
