import type { Meta, StoryObj } from "@storybook/react-vite";

import { Refusal } from "../api/client";
import { LockedScreen } from "./LockedScreen";

const meta = {
  title: "Screens/Locked",
  component: LockedScreen,
  args: { profile: "home", onUnlock: async () => {}, onForgot: () => {}, onSwitch: () => {} },
} satisfies Meta<typeof LockedScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Shown after Lock, and after the PC was locked or asleep. */
export const Ordinary: Story = {};

export const WrongPassword: Story = {
  name: "wrong password",
  args: { initialRefusal: new Refusal(403, "That password does not open the home profile.", 8) },
};
