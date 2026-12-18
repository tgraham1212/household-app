import type { Meta, StoryObj } from "@storybook/react-vite";

import { netWorthHeld, netWorthSample } from "../fixtures/sample";
import { NetWorthScreen } from "./NetWorthScreen";

const meta = {
  title: "Screens/NetWorthScreen",
  component: NetWorthScreen,
  args: { netWorth: netWorthSample },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof NetWorthScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Two years to 13 December 2026, with a home whose value follows Zillow's index. */
export const TwoYears: Story = {};

/** A card held at its earliest balance for the first months: the line is dashed until then,
 * and the key under it names the card. */
export const PartHeld: Story = { args: { netWorth: netWorthHeld } };

/** Eight accounts and loans held, the last until 31 July 2025: one key names them all. */
export const EightHeld: Story = {
  args: {
    netWorth: {
      ...netWorthSample,
      held: [
        { name: "Everyday Checking", kind: "account", worked_out_from: "2025-01-01" },
        { name: "Rainy Day Savings", kind: "account", worked_out_from: "2025-07-05" },
        { name: "Brokerage Account", kind: "investment", worked_out_from: "2025-07-31" },
        { name: "Retirement Account", kind: "investment", worked_out_from: "2025-07-31" },
        { name: "Roth IRA", kind: "investment", worked_out_from: "2025-07-31" },
        { name: "Rollover IRA", kind: "investment", worked_out_from: "2025-07-31" },
        { name: "Health Savings", kind: "account", worked_out_from: "2025-07-31" },
        { name: "Home Loan", kind: "loan", worked_out_from: "2025-07-31" },
      ],
    },
  },
};

/** A home at today's value because its ZIP code has no index keeps its sentence. */
export const HomeWithNoIndex: Story = {
  args: { netWorth: { ...netWorthSample, held: [{ name: "Cabin", kind: "property", worked_out_from: null }] } },
};
