import type { Meta, StoryObj } from "@storybook/react-vite";

import { Sparkline } from "./Sparkline";

const meta = {
  title: "Charts/Sparkline",
  component: Sparkline,
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Sparkline>;

export default meta;
type Story = StoryObj<typeof meta>;

/** A balance that rose over 12 months, with a dip. */
export const Rising: Story = {
  args: { values: [398000, 405100, 412300, 409800, 421400, 433000, 438900, 444200, 452800, 461100, 470500, 481236] },
};

/** A balance owed that fell. */
export const Falling: Story = {
  args: { values: [134000, 133500, 132900, 133400, 132100, 131700, 131000, 130600, 130100, 129700, 129000, 128419] },
};
