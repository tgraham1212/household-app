// The tokens page of the living style guide. It is drawn from the token list
// itself, so it cannot drift from the values the app uses.

import type { Meta, StoryObj } from "@storybook/react-vite";
import { wcagContrast } from "culori";
import type { CSSProperties } from "react";

import { tokenHex } from "./hex";
import { categoryColors, colors, fonts, pairings, spacing, textSizes, type ColorToken } from "./tokens";

const page: CSSProperties = {
  background: "var(--color-surface)",
  color: "var(--color-text)",
  fontFamily: "var(--font-body)",
  fontSize: "var(--text-base)",
  lineHeight: 1.35,
  padding: "var(--space-7) var(--space-8)",
  display: "flex",
  flexDirection: "column",
  gap: "var(--space-7)",
};
const heading: CSSProperties = {
  margin: 0,
  fontFamily: "var(--font-heading)",
  fontSize: "var(--text-lg)",
  fontWeight: 600,
  borderTop: "2px solid var(--color-text)",
  paddingTop: "var(--space-3)",
};
const quiet: CSSProperties = { color: "var(--color-text-quiet)", fontSize: "var(--text-sm)" };
const grid: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fill, minmax(230px, 1fr))",
  gap: "var(--space-5) var(--space-6)",
};
const figures: CSSProperties = { fontVariantNumeric: "tabular-nums" };

function Swatch({ token }: { token: ColorToken }) {
  const [l, c, h] = colors[token];
  const onSurface = wcagContrast(tokenHex(token), tokenHex("surface"));
  return (
    <div style={{ display: "flex", gap: "var(--space-5)", alignItems: "center" }}>
      <div
        style={{
          width: 44,
          height: 44,
          flex: "none",
          background: `var(--color-${token})`,
          border: "1px solid var(--color-rule-axis)",
        }}
      />
      <div style={{ display: "flex", flexDirection: "column", minWidth: 0 }}>
        <span style={{ fontWeight: 600 }}>{token}</span>
        <span style={{ ...quiet, ...figures }}>
          oklch({l} {c} {h}) {tokenHex(token)}
        </span>
        <span style={{ ...quiet, ...figures }}>{onSurface.toFixed(2)} to 1 on surface</span>
      </div>
    </div>
  );
}

function PairingRow({ foreground, background }: { foreground: ColorToken; background: string }) {
  return (
    <span
      style={{
        background,
        color: `var(--color-${foreground})`,
        padding: "var(--space-2) var(--space-4)",
        ...figures,
      }}
    >
      {foreground} 1,234.56
    </span>
  );
}

function TokensPage() {
  const tokens = Object.keys(colors) as ColorToken[];
  const plain = tokens.filter((token) => !categoryColors.includes(token));
  return (
    <div style={page}>
      <section style={{ display: "flex", flexDirection: "column", gap: "var(--space-5)" }}>
        <h2 style={heading}>Colours</h2>
        <div style={grid}>
          {plain.map((token) => (
            <Swatch key={token} token={token} />
          ))}
        </div>
      </section>

      <section style={{ display: "flex", flexDirection: "column", gap: "var(--space-5)" }}>
        <h2 style={heading}>Category colours, in their fixed order</h2>
        <div style={grid}>
          {categoryColors.map((token) => (
            <Swatch key={token} token={token} />
          ))}
        </div>
      </section>

      <section style={{ display: "flex", flexDirection: "column", gap: "var(--space-5)" }}>
        <h2 style={heading}>Text on its backgrounds</h2>
        <span style={quiet}>Every combination the screen uses. Each is checked to reach 4.5 to 1.</span>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-4)" }}>
          {pairings.text.flatMap(({ foreground, on }) =>
            on.map((background, index) => (
              <PairingRow
                key={`${foreground}-${index}`}
                foreground={foreground}
                background={
                  typeof background === "string"
                    ? `var(--color-${background})`
                    : `color-mix(in srgb, var(--color-${background.mix}) ${background.percent}%, var(--color-${background.into}))`
                }
              />
            )),
          )}
        </div>
      </section>

      <section style={{ display: "flex", flexDirection: "column", gap: "var(--space-5)" }}>
        <h2 style={heading}>Type</h2>
        <span style={{ fontFamily: "var(--font-heading)", fontSize: "var(--text-2xl)", fontWeight: 600 }}>
          Zilla Slab for headings
        </span>
        <span style={quiet}>{fonts.heading}</span>
        <span style={{ fontSize: "var(--text-md)" }}>
          Encode Sans Semi Condensed for everything else: 0123456789
        </span>
        <span style={quiet}>{fonts.body}</span>
        {Object.entries(textSizes).map(([name, size]) => (
          <span key={name} style={{ fontSize: `var(--text-${name})` }}>
            {name}, {size} pixels: Net worth $248,310.55
          </span>
        ))}
      </section>

      <section style={{ display: "flex", flexDirection: "column", gap: "var(--space-4)" }}>
        <h2 style={heading}>Spacing</h2>
        {Object.entries(spacing).map(([name, size]) => (
          <div key={name} style={{ display: "flex", alignItems: "center", gap: "var(--space-5)" }}>
            <span style={{ ...quiet, ...figures, width: 110 }}>
              step {name}, {size} pixels
            </span>
            <div style={{ width: `var(--space-${name})`, height: 12, background: "var(--color-accent)" }} />
          </div>
        ))}
      </section>
    </div>
  );
}

const meta = {
  title: "Tokens",
  component: TokensPage,
} satisfies Meta<typeof TokensPage>;

export default meta;

export const AllTokens: StoryObj<typeof meta> = {};
