import type { Meta, StoryObj } from "@storybook/react-vite";

import { accounts, holdings, transactionPage } from "../fixtures/sample";
import { AccountsScreen } from "./AccountsScreen";

const meta = {
  title: "Screens/Assets, Accounts",
  component: AccountsScreen,
  args: {
    accounts,
    chosenId: 1,
    detail: { kind: "transactions", page: transactionPage },
    onChoose: () => {},
    onOpenRegister: () => {},
    onOpenHoldings: () => {},
    onConnect: () => {},
  },
} satisfies Meta<typeof AccountsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

export const BankAccount: Story = { name: "a bank account chosen" };

export const InvestmentAccount: Story = {
  name: "an investment account chosen",
  args: { chosenId: 5, detail: { kind: "holdings", account: holdings[0] } },
};

export const Empty: Story = { name: "before anything is connected", args: { accounts: [], chosenId: null, detail: null } };
