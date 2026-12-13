import type { Meta, StoryObj } from "@storybook/react-vite";

import { RECOVERY_KEY } from "../fixtures/sample";
import { RecoveryKeyScreen } from "./RecoveryKeyScreen";

const meta = {
  title: "Screens/Recovery key",
  component: RecoveryKeyScreen,
  args: {
    profile: "home",
    recoveryKey: RECOVERY_KEY,
    onCopy: async () => {},
    onContinue: async () => {},
    onPrint: () => {},
  },
} satisfies Meta<typeof RecoveryKeyScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** An invented key. Continue is switched off until the box is ticked. */
export const Ordinary: Story = {};

/** Copy could not reach the clipboard. */
export const CopyRefused: Story = {
  name: "copy refused",
  args: {
    onCopy: async () => {
      throw new Error("The clipboard is in use by another program. Try again.");
    },
  },
};

/** The window was reloaded before the key was confirmed: Copy still reaches it. */
export const AfterAReload: Story = { name: "after a reload", args: { recoveryKey: null } };
