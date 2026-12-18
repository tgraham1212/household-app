import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, netWorth } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { ChartBox } from "./ChartBox";
import { TrendChart } from "./TrendChart";

const formats = {
  formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
  formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
};

const meta = {
  title: "Charts/ChartBox",
  component: ChartBox,
  args: {
    height: 220,
    fallbackWidth: 760,
    children: (size) => <TrendChart title="Net worth" seriesName="Net worth" points={netWorth} {...formats} {...size} />,
  },
} satisfies Meta<typeof ChartBox>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The chart reaches across its space, whatever its width. Its height stays at its smallest. */
export const FillsItsWidth: Story = {
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 900 }}>
        <Panel title="Net worth" note="1Y">
          <Story />
        </Panel>
      </div>
    ),
  ],
};

/** A screen's main chart: it takes the height its column gives it, here a column 520 pixels
 * tall, and is never shorter than its smallest height. */
export const GrowsWithItsColumn: Story = {
  args: { grow: true },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 900, height: 520, display: "flex", flexDirection: "column" }}>
        <Story />
      </div>
    ),
  ],
};
