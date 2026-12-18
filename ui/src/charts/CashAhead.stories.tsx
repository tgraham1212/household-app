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

/** A dot on each month with bills paid less often than monthly, sized by their total; the
 * names are in the box that follows the pointer. */
export const WithBills: Story = {};

/** No bill every three months or every year: no dots. */
export const NoBills: Story = {
  args: { points: points.map((point) => ({ ...point, bills: [] })) },
};

/** Five bills with long names in three months next to each other (#67): the dots grow with
 * each month's total, and no name is written on the chart. */
export const Crowded: Story = {
  args: {
    points: points.map((point, index) => ({
      ...point,
      bills:
        index === 6
          ? [
              { name: "Riverbend Water & Sewer District", amount: 18_600 },
              { name: "Northfield Homeowners Association", amount: 42_000 },
            ]
          : index === 7
            ? [{ name: "Northfield Tuition Payment Plan", amount: 320_000 }]
            : index === 8
              ? [
                  { name: "Lakeview Cabin Rentals and Lodging", amount: 95_000 },
                  { name: "Summit Auto Insurance Company", amount: 61_000 },
                ]
              : [],
    })),
  },
};
