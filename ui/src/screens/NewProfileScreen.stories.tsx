import type { Meta, StoryObj } from "@storybook/react-vite";

import { NewProfileScreen, NOT_THE_SAME } from "./NewProfileScreen";

const meta = {
  title: "Screens/New profile",
  component: NewProfileScreen,
  args: { onCreate: async () => {}, onBack: () => {} },
} satisfies Meta<typeof NewProfileScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The two rules are stated under the fields they apply to. */
export const Ordinary: Story = {};

export const PasswordsDiffer: Story = {
  name: "passwords differ",
  args: { initialRefusal: { message: NOT_THE_SAME, field: "again" } },
};

export const NameTaken: Story = {
  name: "name taken",
  args: { initialRefusal: { message: "A profile named 'home' already exists.", field: "name" } },
};

/** With no profile to sign in to, there is no way back. */
export const FirstProfile: Story = { name: "first profile", args: { onBack: undefined } };
