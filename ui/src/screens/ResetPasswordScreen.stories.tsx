import type { Meta, StoryObj } from "@storybook/react-vite";

import { ResetPasswordScreen } from "./ResetPasswordScreen";

const meta = {
  title: "Screens/Reset password",
  component: ResetPasswordScreen,
  args: { profile: "home", onReset: async () => {}, onBack: () => {} },
} satisfies Meta<typeof ResetPasswordScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** With the recovery key. */
export const Ordinary: Story = {};

export const WrongKey: Story = {
  name: "wrong recovery key",
  args: { initialRefusal: { message: "That recovery key does not open the profile.", field: "key" } },
};

/** On this PC the owner's Windows account is another way in. */
export const WindowsAccount: Story = { name: "Windows account", args: { initialWindowsAccount: true } };

export const WindowsDeclined: Story = {
  name: "Windows did not confirm",
  args: {
    initialWindowsAccount: true,
    initialRefusal: {
      message: "Windows did not confirm that it is you, so the password was not changed.",
      field: null,
    },
  },
};
