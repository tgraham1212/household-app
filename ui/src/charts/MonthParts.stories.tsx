import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, netWorthSample } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { netWorthPartColors } from "../tokens/tokens";
import { MonthParts } from "./MonthParts";

const { months } = netWorthSample;

const meta = {
  title: "Charts/MonthParts",
  component: MonthParts,
  args: {
    title: "What moved it",
    days: months.map(({ on }) => on),
    parts: [
      { name: "Saved", color: netWorthPartColors.saved, values: months.map(({ saved }) => saved.minor) },
      { name: "Markets", color: netWorthPartColors.markets, values: months.map(({ markets }) => markets.minor) },
      {
        name: "Home values",
        color: netWorthPartColors.home_values,
        values: months.map(({ home_values }) => home_values.minor),
      },
    ],
    change: months.map(({ change }) => change.minor),
    formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
    formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
  },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Panel title={args.title} note="each month">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof MonthParts>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Parts that added are above 0, parts that took away below; the line is the month's net change. */
export const TwoYears: Story = {};

/** With no property, home values is left out. */
export const NoHome: Story = {
  args: {
    parts: [
      { name: "Saved", color: netWorthPartColors.saved, values: months.map(({ saved }) => saved.minor) },
      { name: "Markets", color: netWorthPartColors.markets, values: months.map(({ markets }) => markets.minor) },
    ],
    change: months.map(({ saved, markets }) => saved.minor + markets.minor),
  },
};
