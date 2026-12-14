import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, performance } from "../fixtures/sample";
import { formatWholeUnits, MINUS } from "../format/money";
import { categoryColor } from "../tokens/tokens";
import { ReturnChart } from "./ReturnChart";

const percent = (value: number) => `${value > 0 ? "+" : value < 0 ? MINUS : ""}${Math.abs(value).toFixed(1)}%`;
const thousands = (minor: number) => `$${formatWholeUnits(Math.round(minor / 1000), CURRENCY)}k`;
const lines = performance.chart.lines;

const meta = {
  title: "Charts/ReturnChart",
  component: ReturnChart,
  args: {
    title: "Return",
    days: performance.chart.days,
    lines: lines.map((line, position) => ({
      name: line.account.name,
      color: categoryColor(position),
      values: line.returns,
    })),
    reference: { name: "S&P 500", values: performance.chart.market },
    formatTick: percent,
    formatValue: percent,
    zeroLine: true,
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Panel title="Return" note="since Dec 24">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof ReturnChart>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Three accounts' returns over 2 years against the S&P 500, dashed. */
export const AgainstTheMarket: Story = { name: "Against the market" };

/** The same accounts by value in dollars: no S&P 500 line, and no line at zero. */
export const Value: Story = {
  args: {
    title: "Value",
    lines: lines.map((line, position) => ({
      name: line.account.name,
      color: categoryColor(position),
      values: line.values,
    })),
    reference: undefined,
    zeroLine: false,
    formatTick: thousands,
    formatValue: thousands,
  },
};
