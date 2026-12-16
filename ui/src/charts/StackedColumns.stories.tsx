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

const spendingTotals = months.map((_, index) => spendingSeries.reduce((sum, { values }) => sum + values[index], 0));

/** A line across the columns, named in the legend beside the parts. */
export const WithALine: Story = {
  args: {
    title: "Spending against income",
    line: { name: "Income", color: "text", values: spendingTotals.map((total) => Math.round(total * 1.15)) },
  },
};

/** The last 3 periods have not happened yet: drawn fainter and marked "ahead". */
export const WithMonthsAhead: Story = { args: { title: "Spending, with 3 months ahead", ahead: 3 } };

/** With one series there is nothing to tell apart, so there is no legend. */
export const OneSeries: Story = {
  args: { title: "Groceries", series: spendingSeries.filter(({ name }) => name === "Groceries") },
};
