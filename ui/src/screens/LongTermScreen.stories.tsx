import type { Meta, StoryObj } from "@storybook/react-vite";

import { longTerm, longTermHeld, longTermNoHistory } from "../fixtures/projections";
import { LongTermScreen } from "./LongTermScreen";

const meta = {
  title: "Screens/LongTermScreen",
  component: LongTermScreen,
  args: { longTerm },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof LongTermScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Every part grows; the mortgage is paid off in June 2041. */
export const Growing: Story = {};

/** Parts held level, and cash falling below zero in year 14. */
export const HeldAndShort: Story = { args: { longTerm: longTermHeld } };

/** Not yet a whole month of history. */
export const NoHistory: Story = { args: { longTerm: longTermNoHistory } };
