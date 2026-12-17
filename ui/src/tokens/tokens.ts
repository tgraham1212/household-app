// The app's design tokens: the single list of colours, typefaces, sizes and
// spacing every screen draws on (requirements 7.1 to 7.6).
//
// Stylesheets read these as CSS variables from tokens.css, which is generated
// from this file by `npm run tokens`. Code that needs a plain colour value
// uses tokenHex() in hex.ts. See docs/style-guide.md.
//
// Colours are OKLCH: lightness (0 to 1), chroma (0 and up), hue (0 to 360).
// To fix a contrast problem, change lightness and keep chroma and hue.

export type Oklch = readonly [lightness: number, chroma: number, hue: number];

export const colors = {
  // Backgrounds
  surface: [0.165, 0.014, 165], // page and panel background
  "surface-band": [0.205, 0.018, 165], // alternate table rows, tiles, strips
  "surface-selected": [0.29, 0.022, 120], // selected row or cell: surface with 15% accent mixed in
  // Lines
  "rule-hair": [0.29, 0.018, 165], // hairlines, control outlines at rest
  "rule-grid": [0.26, 0.016, 165], // chart grid lines
  "rule-axis": [0.44, 0.02, 165], // table header rule, chart axis
  "rule-control": [0.54, 0.02, 165], // outlines of fields and buttons: rule-axis, lightened to reach 3 to 1
  // Text
  text: [0.94, 0.02, 95], // main text; also the "paper" fill of the current tab
  "text-quiet": [0.76, 0.025, 130], // secondary text, column headings
  // Meaning
  accent: [0.86, 0.085, 92], // icon, current-view underline, focus ring, main chart series
  gain: [0.86, 0.1, 175], // increases
  loss: [0.7, 0.16, 32], // decreases
  "mark-muted": [0.52, 0.025, 165], // reference lines, "usual" bars, the "Other" category
  "diverge-cool": [0.78, 0.1, 235], // below-usual shading
  "diverge-warm": [0.76, 0.13, 55], // above-usual shading
  // Chart categories, always in this order
  "category-1": [0.56, 0.106, 250.2],
  "category-2": [0.681, 0.105, 190],
  "category-3": [0.5592, 0.1046, 69.9],
  "category-4": [0.599, 0.105, 220],
  "category-5": [0.62, 0.105, 95],
  "category-6": [0.53, 0.105, 340],
  "category-7": [0.694, 0.105, 24.5],
  // Kinds of spending (Projections): the hues of categories 1 to 3; a lighter step for Discretionary
  "kind-scheduled": [0.56, 0.106, 250.2],
  "kind-scheduled-light": [0.74, 0.07, 250.2],
  "kind-everyday": [0.681, 0.105, 190],
  "kind-everyday-light": [0.83, 0.06, 190],
  "kind-one-time": [0.5592, 0.1046, 69.9],
  "kind-one-time-light": [0.75, 0.075, 69.9],
  // A projection's range: the band between low and high, and the low and high lines
  "range-band": [0.24, 0.03, 92],
  "range-edge": [0.6, 0.045, 92],
  // An account's history (Settings › History): the days from Plaid, and the days imported from
  // a bank's file. The values of categories 2 and 5, which the palette validator passes as a
  // pair on both surfaces (colour-blind separation 14).
  "history-plaid": [0.681, 0.105, 190],
  "history-imported": [0.62, 0.105, 95],
} as const satisfies Record<string, Oklch>;

export type ColorToken = keyof typeof colors;

// The fixed order in which categories take their colours (requirement 7.5).
export const categoryColors: readonly ColorToken[] = [
  "category-1",
  "category-2",
  "category-3",
  "category-4",
  "category-5",
  "category-6",
  "category-7",
];

// The colour of the category at a position in the order (first is 0). The same
// position gives the same colour on every chart. Positions past the end of the
// list share the muted colour and are labelled "Other".
export function categoryColor(position: number): ColorToken {
  return categoryColors[position] ?? "mark-muted";
}

// The parts of a month's change in net worth, each in a fixed category colour. Saved and
// markets are as in the chosen mock-up; home values takes category 6, which keeps apart from
// both for colour-blind readers (the palette validator passes the three on both surfaces).
export const netWorthPartColors = {
  saved: "category-5",
  markets: "category-2",
  home_values: "category-6",
} as const satisfies Record<string, ColorToken>;

// A loan's payments by year: principal in category 2, interest quiet, as in the mock-up.
export const loanPartColors = {
  principal: "category-2",
  interest: "mark-muted",
} as const satisfies Record<string, ColorToken>;

// The kinds of spending, Essential then Discretionary, in the order the usual month shows them.
export const kindColors = {
  scheduled: { essential: "kind-scheduled", discretionary: "kind-scheduled-light" },
  everyday: { essential: "kind-everyday", discretionary: "kind-everyday-light" },
  one_time: { essential: "kind-one-time", discretionary: "kind-one-time-light" },
} as const satisfies Record<string, { essential: ColorToken; discretionary: ColorToken }>;

export const kindOrder: readonly ColorToken[] = [
  "kind-scheduled",
  "kind-everyday",
  "kind-one-time",
  "kind-scheduled-light",
  "kind-everyday-light",
  "kind-one-time-light",
];

// Table cells are shaded by mixing this much of a diverging colour into the
// surface, from the faintest shading to the strongest.
export const shading = { minPercent: 10, maxPercent: 40 } as const;

// A background is a token, or a mix of one token into another.
export type Background =
  | ColorToken
  | { readonly mix: ColorToken; readonly into: ColorToken; readonly percent: number };

export interface Pairing {
  readonly foreground: ColorToken;
  readonly on: readonly Background[];
}

const strongestShade = (color: ColorToken): Background => ({
  mix: color,
  into: "surface",
  percent: shading.maxPercent,
});

// Every combination of colours the screen uses. The contrast tests walk these
// lists, so a new combination is covered by adding one line here.
export const pairings = {
  // Text: at least 4.5 to 1 (requirement 7.3).
  text: [
    {
      foreground: "text",
      on: [
        "surface",
        "surface-band",
        "surface-selected",
        strongestShade("diverge-cool"),
        strongestShade("diverge-warm"),
      ],
    },
    { foreground: "text-quiet", on: ["surface", "surface-band", "surface-selected"] },
    { foreground: "accent", on: ["surface", "surface-band"] },
    { foreground: "gain", on: ["surface", "surface-band", "surface-selected"] },
    { foreground: "loss", on: ["surface", "surface-band", "surface-selected"] },
    { foreground: "surface", on: ["text"] }, // lettering on the current tab
  ],
  // Chart marks and focus rings: at least 3 to 1 (requirement 7.4).
  marks: [
    { foreground: "accent", on: ["surface", "surface-band", "surface-selected"] }, // also the focus ring
    { foreground: "gain", on: ["surface", "surface-band"] },
    { foreground: "loss", on: ["surface", "surface-band"] },
    { foreground: "mark-muted", on: ["surface", "surface-band"] },
    { foreground: "text", on: ["surface", "surface-band"] }, // a holding's price line
    // A month's net change is a text line too. Where it crosses the bars of its parts it is
    // ringed in the surface colour, so it is always seen against the surface.
    { foreground: "text-quiet", on: ["surface", "surface-band"] }, // the S&P 500, dashed, beside the accounts
    { foreground: "diverge-cool", on: ["surface"] },
    { foreground: "diverge-warm", on: ["surface"] },
    ...categoryColors.map((foreground) => ({
      foreground,
      on: ["surface", "surface-band"] as const,
    })),
    ...kindOrder.map((foreground) => ({
      foreground,
      on: ["surface", "surface-band"] as const,
    })),
    // A projection: the expected line over its range band, the low and high lines beside it.
    { foreground: "accent", on: ["range-band"] },
    { foreground: "range-edge", on: ["surface", "surface-band", "range-band"] },
    // An account's history bar, and its legend swatches.
    { foreground: "history-plaid", on: ["surface", "surface-band"] },
    { foreground: "history-imported", on: ["surface", "surface-band"] },
  ],
  // Outlines of fields and buttons: at least 3 to 1 (requirement 7.18).
  outlines: [
    { foreground: "rule-control", on: ["surface", "surface-band"] }, // at rest, and switched off
    { foreground: "loss", on: ["surface", "surface-band"] }, // a field holding a wrong value
    { foreground: "text", on: ["surface"] }, // the main button is filled with the text colour
  ],
} as const satisfies Record<string, readonly Pairing[]>;

export const fonts = {
  heading: '"Zilla Slab", Georgia, serif',
  body: '"Encode Sans Semi Condensed", system-ui, sans-serif',
} as const;

// Type sizes in pixels.
export const textSizes = { xs: 11, sm: 12, base: 13, md: 14, lg: 18, xl: 24, "2xl": 30 } as const;

// Spacing steps in pixels.
export const spacing = { 1: 2, 2: 4, 3: 6, 4: 8, 5: 12, 6: 18, 7: 22, 8: 28 } as const;

// Corner radius in pixels. The Ledger look has square corners.
export const radius = 0;
