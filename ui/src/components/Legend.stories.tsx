import type { Meta, StoryObj } from "@storybook/react-vite";

import { categoryLegend } from "../fixtures/sample";
import { Legend } from "./Legend";

const meta = {
  title: "Components/Legend",
  component: Legend,
  args: { items: categoryLegend, label: "Categories" },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Legend>;

export default meta;
type Story = StoryObj<typeof meta>;

/** All 7 category colours, in the fixed order categories take them. */
export const Categories: Story = {};

/** Lines and dashed lines get a mark of the same shape. */
export const LinesAndBands: Story = {
  args: {
    label: "Net worth series",
    items: [
      { label: "Net worth", color: "accent", mark: "line" },
      { label: "Projection", color: "accent", mark: "dashed" },
      { label: "Likely range", color: "accent", mark: "band" },
    ],
  },
};
