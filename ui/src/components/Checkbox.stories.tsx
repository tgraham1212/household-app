import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { Checkbox } from "./Checkbox";

const meta = {
  title: "Components/Checkbox",
  component: Checkbox,
  args: {
    label: "I have saved this key. It will not be shown again.",
    checked: false,
    onChange: () => {},
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 480 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Checkbox>;

export default meta;
type Story = StoryObj<typeof meta>;

export const NotTicked: Story = { name: "not ticked" };

export const Ticked: Story = { args: { checked: true } };

/** Click the box or its sentence. */
export const Ticking: Story = {
  render: (args) => {
    const [checked, setChecked] = useState(false);
    return <Checkbox {...args} checked={checked} onChange={setChecked} />;
  },
};
