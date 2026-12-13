import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { profileNames } from "../fixtures/sample";
import { SelectField } from "./SelectField";

const meta = {
  title: "Components/SelectField",
  component: SelectField,
  args: { label: "Profile", options: profileNames, value: "home", onChange: () => {} },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 360 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof SelectField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Profiles: Story = {};

export const SwitchedOff: Story = { name: "switched off", args: { disabled: true } };

/** Choose another profile to see the list at work. */
export const Choosing: Story = {
  render: (args) => {
    const [value, setValue] = useState("home");
    return <SelectField {...args} value={value} onChange={setValue} />;
  },
};
