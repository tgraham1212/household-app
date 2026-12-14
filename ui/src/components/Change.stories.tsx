import type { Meta, StoryObj } from "@storybook/react-vite";

import { Change } from "./Change";

const meta = {
  title: "Figures/Change",
  component: Change,
  args: { percent: 4.2 },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Change>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Gain: Story = {};

export const Loss: Story = { args: { percent: -4.2 } };

/** A change that rounds to 0.0 has no sign, arrow or colour. */
/** Spending: a rise is the bad direction, so it takes the loss colour. */
export const SpendingRise: Story = { name: "spending rise", args: { percent: 8.5, riseIsLoss: true } };

export const NoChange: Story = { args: { percent: 0.04 } };

export const Column: Story = {
  render: () => (
    <div style={{ display: "inline-flex", flexDirection: "column", alignItems: "flex-end" }}>
      {[1.9, -28.0, 0, 12.4, -3.1].map((percent) => (
        <Change key={percent} percent={percent} />
      ))}
    </div>
  ),
};
