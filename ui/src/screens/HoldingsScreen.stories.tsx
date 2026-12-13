import type { Meta, StoryObj } from "@storybook/react-vite";

import { holdings } from "../fixtures/sample";
import { HoldingsScreen } from "./HoldingsScreen";

const meta = {
  title: "Screens/Investments, Holdings",
  component: HoldingsScreen,
  args: { accounts: holdings },
} satisfies Meta<typeof HoldingsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

export const TwoAccounts: Story = { name: "two accounts" };

export const None: Story = { name: "no investment accounts", args: { accounts: [] } };
