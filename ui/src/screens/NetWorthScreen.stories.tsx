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

/** A card held at its earliest balance for the first months is named under the line. */
export const PartHeld: Story = { args: { netWorth: netWorthHeld } };
