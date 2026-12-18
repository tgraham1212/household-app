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

/** A main chart beside another panel: it is as tall as its row, here a row 520 pixels tall,
 * and never shorter than its smallest height. */
export const GrowsWithItsRow: Story = {
  args: { grow: "row" },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 900, height: 520, display: "flex", flexDirection: "column" }}>
        <Story />
      </div>
    ),
  ],
};

/** A main chart alone across the width: it takes the height left in the window, up to 1.5
 * times its smallest height (here 220 to 330 pixels). */
export const GrowsWithTheWindow: Story = {
  args: { grow: "window" },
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
