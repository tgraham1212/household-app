import type { Meta, StoryObj } from "@storybook/react-vite";

import { CURRENCY } from "../fixtures/sample";
import { formatWholeUnits } from "../format/money";
import { ValueBreakdown } from "./ValueBreakdown";

const meta = {
  title: "Charts/ValueBreakdown",
  component: ValueBreakdown,
  args: {
    title: "Change in value",
    parts: [
      { label: "Value, Dec 24", minor: 20000000, color: "mark-muted" },
      { label: "Put in", minor: 2400000, color: "category-7" },
      { label: "Dividends", minor: 600000, color: "category-4" },
      { label: "Price changes", minor: 3200000, color: "category-5" },
    ],
    end: { label: "Now", minor: 26200000 },
    formatValue: (minor: number) => `$${formatWholeUnits(minor, CURRENCY)}`,
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof ValueBreakdown>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Two years: the start, money put in, dividends and price changes add up to the value now. */
export const TwoYears: Story = { name: "Two years" };

/** A fall in prices takes value away: it is written on the line and has no length on the bar. */
export const PricesFell: Story = {
  name: "Prices fell",
  args: {
    parts: [
      { label: "Value, Sep 26", minor: 26000000, color: "mark-muted" },
      { label: "Put in", minor: 300000, color: "category-7" },
      { label: "Dividends", minor: 120000, color: "category-4" },
      { label: "Price changes", minor: -900000, color: "category-5" },
    ],
    end: { label: "Now", minor: 25520000 },
  },
};
