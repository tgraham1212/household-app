import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, netWorth, projection } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { TrendChart } from "./TrendChart";

const meta = {
  title: "Charts/TrendChart",
  component: TrendChart,
  args: {
    title: "Net worth",
    seriesName: "Net worth",
    points: netWorth,
    formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
    formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
  },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 820 }}>
        <Panel title={args.title} note="dollars, at each month's end">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof TrendChart>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The dashed line is the middle of the projection; the band is its likely range. */
export const WithAProjection: Story = { args: { projection } };

/** A quiet dashed level to compare against, named at its end; it is not a projection. */
export const WithAReference: Story = {
  args: {
    reference: {
      name: "usual month",
      points: netWorth.map(({ label, value }, index) => ({ label, value: Math.round(value * (0.7 + index * 0.02)) })),
    },
  },
};

/** One series needs no legend: the title says what the line is. */
export const WhatHasHappened: Story = {};
