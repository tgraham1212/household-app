import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { TextField } from "./TextField";

const meta = {
  title: "Components/TextField",
  component: TextField,
  args: { label: "Name", value: "home", onChange: () => {} },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 360 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof TextField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Text: Story = {};

/** A rule the value must meet is stated under the field. */
export const WithAHint: Story = {
  name: "with a hint",
  args: { hint: "Letters, digits, hyphen and underscore." },
};

/** A password field hides what is typed. */
export const Password: Story = {
  args: { label: "Password", kind: "password", value: "an invented phrase", hint: "At least 12 characters." },
};

/** A refused value: the outline takes the loss colour. A Notice beside it says why. */
export const Wrong: Story = {
  args: { label: "Password", kind: "password", value: "", wrong: true },
};

export const SwitchedOff: Story = { name: "switched off", args: { disabled: true } };

/** Type in the field to see it at work. */
export const Typing: Story = {
  render: (args) => {
    const [value, setValue] = useState("");
    return <TextField {...args} value={value} onChange={setValue} />;
  },
};
