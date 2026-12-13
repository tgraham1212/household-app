import type { Meta, StoryObj } from "@storybook/react-vite";

import { accounts, allAccountsPage, transactionPage } from "../fixtures/sample";
import { AccountPicker, TransactionsScreen } from "./TransactionsScreen";

const meta = {
  title: "Screens/Spending, Register",
  component: TransactionsScreen,
  args: { accounts, page: transactionPage, onChoose: () => {}, onPage: () => {} },
} satisfies Meta<typeof TransactionsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

export const AllAccounts: Story = { name: "all accounts", args: { page: allAccountsPage } };

export const OneAccount: Story = { name: "one account" };

export const NoTransactions: Story = {
  name: "no transactions yet",
  args: { page: { ...transactionPage, transactions: [], total: 0, pages: 1, history_begins_on: null } },
};

/** The account picker sits at the right of the views row. */
export const Picker: Story = {
  name: "account picker",
  render: () => <AccountPicker accounts={accounts} chosenId={null} onChoose={() => {}} />,
};
