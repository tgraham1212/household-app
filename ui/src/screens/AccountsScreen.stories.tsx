import type { Meta, StoryObj } from "@storybook/react-vite";

import { accountMonths, accounts, holdings, transactionPage } from "../fixtures/sample";
import { AccountsScreen } from "./AccountsScreen";

const meta = {
  title: "Screens/Assets, Accounts",
  component: AccountsScreen,
  args: {
    accounts,
    chosenId: 1,
    detail: { kind: "transactions", page: transactionPage },
    months: accountMonths,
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
  args: {
    chosenId: 5,
    detail: { kind: "holdings", account: holdings[0] },
    // An account with no transactions has no money in or out, only balances.
    months: {
      account_id: 5,
      months: accounts[4].months
        .map(({ month, balance }, step) => ({ month, in: null, out: null, balance, so_far: step === 11 }))
        .reverse(),
    },
  },
};

export const Empty: Story = { name: "before anything is connected", args: { accounts: [], chosenId: null, detail: null, months: null } };
