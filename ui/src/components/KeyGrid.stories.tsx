import type { Meta, StoryObj } from "@storybook/react-vite";

import { RECOVERY_KEY } from "../fixtures/sample";
import { KeyGrid } from "./KeyGrid";

const meta = {
  title: "Components/KeyGrid",
  component: KeyGrid,
  args: { recoveryKey: RECOVERY_KEY },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 480 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof KeyGrid>;

export default meta;
type Story = StoryObj<typeof meta>;

/** An invented key. Real keys are shown once and are never part of the project. */
export const EightGroups: Story = { name: "8 groups of 4" };
