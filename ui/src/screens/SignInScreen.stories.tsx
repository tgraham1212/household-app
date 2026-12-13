import type { Meta, StoryObj } from "@storybook/react-vite";

import { Refusal } from "../api/client";
import { DEMO_HINT, profileNames } from "../fixtures/sample";
import { SignInScreen } from "./SignInScreen";

const meta = {
  title: "Screens/Sign in",
  component: SignInScreen,
  args: {
    list: { profiles: profileNames, last_used: "home", demo: DEMO_HINT },
    onSignIn: async () => {},
    onForgot: () => {},
    onNewProfile: () => {},
  },
} satisfies Meta<typeof SignInScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The profile used last is offered first. */
export const Ordinary: Story = {};

/** After a wrong password: one sentence, and the wait counting down. */
export const WrongPassword: Story = {
  name: "wrong password",
  args: { initialRefusal: new Refusal(403, "That password does not open the home profile.", 8) },
};

/** The demo profile's password is published, so the screen states it. */
export const DemoProfile: Story = {
  name: "demo profile",
  args: { list: { profiles: profileNames, last_used: "demo", demo: DEMO_HINT } },
};
