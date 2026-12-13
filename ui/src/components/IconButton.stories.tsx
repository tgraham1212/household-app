import type { Meta, StoryObj } from "@storybook/react-vite";

import { GearIcon, PadlockIcon } from "./HeaderIcons";
import { IconButton } from "./IconButton";

const meta = {
  title: "Components/IconButton",
  component: IconButton,
  args: { label: "Settings", children: <GearIcon /> },
} satisfies Meta<typeof IconButton>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Settings: Story = {};

/** While Settings is open, its button is filled like the current tab. */
export const Current: Story = { name: "current", args: { current: true } };

export const Lock: Story = { args: { label: "Lock", children: <PadlockIcon /> } };
