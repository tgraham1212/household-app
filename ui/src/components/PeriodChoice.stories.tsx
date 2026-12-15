import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { type Period, PeriodChoice } from "./PeriodChoice";

const meta = {
  title: "Components/PeriodChoice",
  component: PeriodChoice<Period>,
  args: { value: "MTD", onChange: () => {} },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof PeriodChoice<Period>>;

export default meta;
type Story = StoryObj<typeof meta>;

export const MonthToDate: Story = { name: "month to date" };

export const YearToDate: Story = { name: "year to date", args: { value: "YTD" } };

/** Click a period to move the marker. */
export const Choosing: Story = {
  render: (args) => {
    const [value, setValue] = useState<Period>("MTD");
    return <PeriodChoice {...args} value={value} onChange={setValue} />;
  },
};
