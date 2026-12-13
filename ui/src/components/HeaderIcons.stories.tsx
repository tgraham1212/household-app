import type { Meta, StoryObj } from "@storybook/react-vite";

import { GearIcon, PadlockIcon } from "./HeaderIcons";

const meta = {
  title: "Components/HeaderIcons",
  component: GearIcon,
} satisfies Meta<typeof GearIcon>;

export default meta;
type Story = StoryObj<typeof meta>;

/** At the sizes the app uses, beside each other. */
export const BothSizes: Story = {
  name: "gear and padlock",
  render: () => (
    <div style={{ display: "flex", gap: "var(--space-6)", alignItems: "end", color: "var(--color-text)" }}>
      <GearIcon size={18} />
      <PadlockIcon size={18} />
      <GearIcon size={48} />
      <PadlockIcon size={48} />
    </div>
  ),
};
