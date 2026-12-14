import type { Meta, StoryObj } from "@storybook/react-vite";

import { Button } from "./Button";

const meta = {
  title: "Components/Button",
  component: Button,
  args: { children: "Sign in" },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 360 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Button>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The one action a screen is for: a filled "paper" button. */
export const Main: Story = { args: { kind: "main" } };

/** Any other action. */
export const Plain: Story = { args: { kind: "plain", children: "Copy" } };

/** Switched off, here while a wait runs down. */
export const SwitchedOff: Story = {
  name: "switched off",
  args: { kind: "main", disabled: true, children: "Try again in 8 s" },
};

/** A quiet action, written as underlined words. */
/** The shorter button, for a table row or a side panel. */
export const Compact: Story = { args: { kind: "plain", children: "Recurring", compact: true } };

export const Link: Story = { args: { kind: "link", children: "Forgot the password?" } };

/** Buttons that grow share a row equally. */
export const SharingARow: Story = {
  name: "sharing a row",
  render: () => (
    <div style={{ display: "flex", gap: 10 }}>
      <Button grow>Copy</Button>
      <Button grow>Print</Button>
    </div>
  ),
};
