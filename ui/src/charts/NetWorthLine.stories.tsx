import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, netWorthSample } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { NetWorthLine } from "./NetWorthLine";

const meta = {
  title: "Charts/NetWorthLine",
  component: NetWorthLine,
  args: {
    title: "Net worth",
    days: netWorthSample.month_ends.map(({ on }) => on),
    values: netWorthSample.month_ends.map(({ net_worth }) => net_worth.minor),
    formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
    formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
  },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Panel title={args.title} note="month ends">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof NetWorthLine>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Every month end is above 0, so the axis starts near the lowest, not at 0. */
export const TwoYears: Story = {};

/** A figure below 0 brings 0 onto the axis. */
export const ThroughZero: Story = {
  args: { values: netWorthSample.month_ends.map(({ net_worth }, month) => net_worth.minor - 52000000 + month * 300000) },
};
