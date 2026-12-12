import type { Meta, StoryObj } from "@storybook/react-vite";

import { AppIcon } from "./AppIcon";

const meta = {
  title: "Components/AppIcon",
  component: AppIcon,
  args: { size: 64 },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof AppIcon>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Icon: Story = {};

const quiet = { color: "var(--color-text-quiet)", fontSize: "var(--text-xs)" };

/** The sizes the icon is used at, down to a window title bar (16 pixels). */
export const Sizes: Story = {
  render: () => (
    <div style={{ display: "flex", alignItems: "flex-end", gap: "var(--space-6)" }}>
      {[64, 48, 32, 24, 16].map((size) => (
        <div
          key={size}
          style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "var(--space-3)" }}
        >
          <AppIcon size={size} />
          <span className="figures" style={quiet}>
            {size}
          </span>
        </div>
      ))}
    </div>
  ),
};

/** On a tile, as it appears in the browser tab. */
export const OnATile: Story = {
  render: () => (
    <div
      style={{
        width: 48,
        height: 48,
        borderRadius: 11,
        background: "var(--color-surface-band)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <AppIcon size={36} />
    </div>
  ),
};
