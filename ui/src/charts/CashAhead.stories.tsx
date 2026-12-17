import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { monthly } from "../fixtures/projections";
import { formatShortDay } from "../format/dates";
import { formatMoney } from "../format/money";
import { CashAhead } from "./CashAhead";
import { shortMonth } from "./theme";

const points = monthly.cash_ahead.map((point, index) => ({
  label: index === 0 ? formatShortDay(point.on) : shortMonth(point.on),
  value: point.cash.minor,
  bills: point.bills.map((bill) => ({ name: bill.name, amount: bill.amount.minor })),
}));

const meta = {
  title: "Charts/CashAhead",
  component: CashAhead,
  args: {
    title: "Cash over the next 12 months",
    points,
    level: { name: "3 months of essentials", value: monthly.cushion.line!.minor },
    formatTick: (minor: number) => `$${Math.round(minor / 100).toLocaleString("en-US")}`,
    formatValue: (minor: number) => formatMoney(minor, "USD"),
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 560 }}>
        <Panel title="Cash, the next 12 months" note="from $24,120 today">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof CashAhead>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Bills paid less often than monthly are named where they fall due. */
export const WithBills: Story = {};

/** No bill every three months or every year: nothing is named. */
export const NoBills: Story = {
  args: { points: points.map((point) => ({ ...point, bills: [] })) },
};
