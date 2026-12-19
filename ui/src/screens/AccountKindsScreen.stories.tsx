import type { Meta, StoryObj } from "@storybook/react-vite";

import { accounts, funds } from "../fixtures/sample";
import { AccountKindsScreen } from "./AccountKindsScreen";

const meta = {
  title: "Screens/Settings, Account kinds",
  component: AccountKindsScreen,
  args: {
    accounts: accounts.map((account) =>
      account.id === 2
        ? { ...account, kind: "savings" as const, kind_set_by_owner: true }
        : account.id === 6
          ? { ...account, investment_type: "brokerage" as const, investment_type_set_by_owner: true }
          : account,
    ),
    onSetKind: () => {},
    funds,
    onSetType: () => {},
    onSetFundKind: () => {},
  },
} satisfies Meta<typeof AccountKindsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Joint Checking set to Savings and the Rollover IRA to Brokerage by the owner; the rest follow their institution. */
export const Ordinary: Story = { name: "one set by the owner" };
