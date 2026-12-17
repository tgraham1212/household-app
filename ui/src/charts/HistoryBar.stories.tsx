import type { Meta, StoryObj } from "@storybook/react-vite";

import { HistoryBar } from "./HistoryBar";

const meta = {
  title: "Charts/HistoryBar",
  component: HistoryBar,
  args: { title: "History by account", fromMonth: "2024-06", toMonth: "2026-12" },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 900 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof HistoryBar>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Accounts with Plaid's days only. */
export const PlaidOnly: Story = {
  args: {
    rows: [
      { key: "1", name: "Everyday Checking ...4410", plaidFrom: "2024-12-17", plaidTo: "2026-12-13", imports: [] },
      { key: "7", name: "Store Card ...3381", plaidFrom: "2024-06-03", plaidTo: "2026-12-02", imports: [] },
    ],
  },
};

/** One account with an import before Plaid's days. */
export const PlaidAndOneImport: Story = {
  args: {
    rows: [
      { key: "1", name: "Everyday Checking ...4410", plaidFrom: "2024-12-17", plaidTo: "2026-12-13", imports: [] },
      {
        key: "3",
        name: "Rewards Card ...7702",
        plaidFrom: "2026-10-16",
        plaidTo: "2026-12-12",
        imports: [{ id: 1, first_day: "2024-12-18", last_day: "2026-10-15", transactions: 1284 }],
      },
    ],
  },
};

/** An account with two imports, one either side of a gap. */
export const TwoImports: Story = {
  args: {
    rows: [
      {
        key: "3",
        name: "Rewards Card ...7702",
        plaidFrom: "2026-10-16",
        plaidTo: "2026-12-12",
        imports: [
          { id: 1, first_day: "2024-06-04", last_day: "2025-03-31", transactions: 612 },
          { id: 2, first_day: "2025-06-01", last_day: "2026-10-15", transactions: 905 },
        ],
      },
    ],
  },
};
