import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { tradesSample } from "../fixtures/sample";
import { TradeDots } from "./TradeDots";

const meta = {
  title: "Charts/TradeDots",
  component: TradeDots,
  args: {
    title: "Each trade",
    dots: tradesSample.trades.map((trade) => ({
      label: trade.symbol ?? trade.name,
      group: trade.account.type === "brokerage" ? "Brokerage" : "Retirement",
      days: trade.days_held,
      percent: trade.return ?? 0,
      paid: trade.paid?.minor ?? 0,
      details: [trade.account.name, `${trade.return}%`, `${trade.days_held} days`],
    })),
    groups: [
      { name: "Brokerage", color: "category-2" },
      { name: "Retirement", color: "category-1" },
    ],
    formatPercent: (value: number) => `${value}%`,
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 760 }}>
        <Panel title="Each trade" note="size shows the amount paid">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof TradeDots>;

export default meta;
type Story = StoryObj<typeof meta>;

/** 14 trades over 2 years: long-term trades sit right of the dashed line at 365 days. */
export const TwoYears: Story = { name: "Two years" };
