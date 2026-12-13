import type { Meta, StoryObj } from "@storybook/react-vite";

import { accounts } from "../fixtures/sample";
import { AccountKindsScreen } from "./AccountKindsScreen";

const meta = {
  title: "Screens/Settings, Account kinds",
  component: AccountKindsScreen,
  args: {
    accounts: accounts.map((account) => (account.id === 2 ? { ...account, kind: "savings" as const, kind_set_by_owner: true } : account)),
    onSetKind: () => {},
  },
} satisfies Meta<typeof AccountKindsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Joint Checking has been set to Savings by the owner; the rest follow their institution. */
export const Ordinary: Story = { name: "one set by the owner" };
