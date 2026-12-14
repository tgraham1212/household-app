import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { Switch } from "./Switch";

const meta = {
  title: "Components/Switch",
  component: Switch,
  args: {
    label: "Show as",
    options: [
      { id: "table", label: "Table" },
      { id: "charts", label: "Charts" },
    ],
    value: "table",
    onChange: () => {},
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Switch>;

export default meta;
type Story = StoryObj<typeof meta>;

export const TableOrCharts: Story = { name: "Table or Charts" };

export const RegisterFilters: Story = {
  name: "Register filters",
  args: {
    label: "Show",
    options: [
      { id: "all", label: "All" },
      { id: "to_sort", label: "To sort (3)" },
      { id: "recurring", label: "Recurring" },
      { id: "one_time", label: "One-time" },
    ],
    value: "to_sort",
  },
};

/** Click an option to choose it. */
export const Choosing: Story = {
  render: (args) => {
    const [value, setValue] = useState("table");
    return <Switch {...args} value={value} onChange={setValue} />;
  },
};
