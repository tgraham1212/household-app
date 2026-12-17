import type { Meta, StoryObj } from "@storybook/react-vite";

import type { Transaction } from "../api/client";
import { categoryRef, startingGroups } from "../fixtures/sample";
import { TransactionPanel } from "./TransactionPanel";

const corner: Transaction = {
  id: 3410,
  account_id: 4,
  account: "Rewards Card",
  posted_on: "2026-12-07",
  description: "CORNER MARKET 0412",
  merchant: null,
  vendor: "Corner Market",
  bank_label: "GENERAL_MERCHANDISE_SUPERSTORES",
  category: categoryRef("Personal supplies"),
  category_from: "bank",
  repeats: null,
  pending: false,
  amount: { minor: -5830, currency: "USD" },
};

const meta = {
  title: "Screens/Cash flow, Register panel",
  component: TransactionPanel,
  args: {
    transaction: corner,
    groups: startingGroups,
    account: "Rewards Card",
    onReach: async () => 23,
    onSave: () => {},
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 420 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof TransactionPanel>;

export default meta;
type Story = StoryObj<typeof meta>;

export const OneTime: Story = { name: "a one-time transaction" };

/** Still to sort: Every time waits for a category. */
export const ToSort: Story = {
  name: "to sort",
  args: { transaction: { ...corner, id: 3409, vendor: "Tall Pines Hardware", description: "TALL PINES HARDWARE 0031", category: null, category_from: "none" } },
};

/** From a bank's file: no bank label, so the vendor's usual category was used. */
export const VendorsUsual: Story = {
  name: "from the vendor's usual category",
  args: { transaction: { ...corner, id: 3408, bank_label: null, category_from: "usual" } },
};

export const Recurring: Story = {
  name: "a recurring transaction",
  args: {
    transaction: {
      ...corner,
      id: 3411,
      vendor: "Streamline TV",
      description: "STREAMLINE TV",
      bank_label: "ENTERTAINMENT_TV_AND_MOVIES",
      category: categoryRef("Streaming TV"),
      repeats: "monthly",
      amount: { minor: -1799, currency: "USD" },
    },
  },
};
