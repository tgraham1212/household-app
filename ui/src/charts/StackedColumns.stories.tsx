import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, months, spendingSeries } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { StackedColumns } from "./StackedColumns";

const meta = {
  title: "Charts/StackedColumns",
  component: StackedColumns,
  args: {
    title: "Spending by category",
    labels: months,
    series: spendingSeries,
    formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
    formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
  },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 700 }}>
        <Panel title={args.title} note="dollars, 12 months to November">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof StackedColumns>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Seven categories, each named in the legend beside its colour. */
export const SevenCategories: Story = {};

/** With one series there is nothing to tell apart, so there is no legend. */
export const OneSeries: Story = {
  args: { title: "Groceries", series: spendingSeries.filter(({ name }) => name === "Groceries") },
};
