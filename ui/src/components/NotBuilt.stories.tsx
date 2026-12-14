import type { Meta, StoryObj } from "@storybook/react-vite";

import { NotBuilt } from "./NotBuilt";

const meta = {
  title: "Components/NotBuilt",
  component: NotBuilt,
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof NotBuilt>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = { name: "not built yet" };
