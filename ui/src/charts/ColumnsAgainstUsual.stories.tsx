import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, months, spending, usual } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { ColumnsAgainstUsual } from "./ColumnsAgainstUsual";

const meta = {
  title: "Charts/ColumnsAgainstUsual",
  component: ColumnsAgainstUsual,
  args: {
    title: "Dining",
    labels: months,
    values: spending.Dining,
    usual: usual("Dining"),
    formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
    formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
  },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 470 }}>
        <Panel title={args.title} note="dollars a month">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof ColumnsAgainstUsual>;

export default meta;
type Story = StoryObj<typeof meta>;

/** November's dining came in well under the usual month. */
export const BelowUsual: Story = {};

/** A month above the usual level stands over the dashed line. */
export const AboveUsual: Story = {
  args: { title: "Shopping", values: spending.Shopping, usual: usual("Shopping") },
};

/** A category that never changes sits exactly on its usual line. */
export const Steady: Story = {
  args: { title: "Housing", values: spending.Housing, usual: usual("Housing") },
};
