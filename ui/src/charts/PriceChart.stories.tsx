import type { Meta, StoryObj } from "@storybook/react-vite";

import { holdingOpened } from "../fixtures/sample";
import { PriceChart } from "./PriceChart";

const meta = {
  title: "Charts/PriceChart",
  component: PriceChart,
  args: {
    title: "AAPL over 24 months",
    prices: holdingOpened.prices.map(({ on, close }) => ({ day: on, close: Number(close) })),
    buys: holdingOpened.buys.map((buy) => ({
      day: buy.on,
      price: Number(buy.price),
      what: `${buy.shares} shares`,
    })),
    average: 162,
    formatTick: (value: number) => `$${Math.round(value)}`,
    formatValue: (value: number) => `$${value.toFixed(2)}`,
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", background: "var(--color-surface-band)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof PriceChart>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Apple's price, with a dot at each of 3 buys and a dashed line at the average paid. */
export const WithBuys: Story = { name: "With buys" };

/** Held only from before the history: no buys to mark, and no average known. */
export const NothingBought: Story = { name: "Nothing bought", args: { buys: [], average: null } };
