import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { Switch } from "./Switch";

const meta = {
  title: "Components/Switch",
  component: Switch,
  args: {
    label: "Show",
    options: [
      { id: "all", label: "All" },
      { id: "to_sort", label: "To sort (3)" },
      { id: "recurring", label: "Recurring" },
      { id: "one_time", label: "One-time" },
    ],
    value: "all",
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

/** The Register's filters. */
export const RegisterFilters: Story = { name: "Register filters", args: { value: "to_sort" } };

/** Click an option to choose it. */
export const Choosing: Story = {
  render: (args) => {
    const [value, setValue] = useState("all");
    return <Switch {...args} value={value} onChange={setValue} />;
  },
};
