import type { Meta, StoryObj } from "@storybook/react-vite";

import { holdingOpened, holdingsView, investmentHoldings } from "../fixtures/sample";
import { HoldingsChoice, HoldingsScreen } from "./HoldingsScreen";

const meta = {
  title: "Screens/Investments, Holdings",
  component: HoldingsScreen,
  args: { holdings: holdingsView, onOpen: () => {} },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)", display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
        <div style={{ alignSelf: "flex-end" }}>
          <HoldingsChoice accounts={args.holdings.accounts} by={args.holdings.by} onAccounts={() => {}} onBy={() => {}} />
        </div>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof HoldingsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Six holdings rolled up across three accounts. */
export const RolledUp: Story = { name: "rolled up" };

/** Apple opened: its gain by term, its price with the buys, and its lots by account. */
export const Opened: Story = { name: "a holding opened", args: { openedId: 2, opened: holdingOpened } };

/** Brokerage only: every figure covers its holdings alone. */
export const Brokerage: Story = { name: "brokerage only", args: { holdings: investmentHoldings("brokerage") } };

/** By account: each account's holdings under its name, with its total. */
export const ByAccount: Story = { name: "by account", args: { holdings: investmentHoldings("all", "account") } };

/** One holding lost value and another has no prices: its bar goes the other way, and its row reads "no prices". */
export const LossAndNoPrices: Story = {
  name: "a loss and no prices",
  args: {
    holdings: (() => {
      const base = investmentHoldings("all", "holding", 339900);
      const rows = base.rows.map((row) =>
        row.symbol === "COST"
          ? { ...row, gain: { minor: -12000, currency: "USD" }, gain_ratio: -2.2, line: [] }
          : row,
      );
      return { ...base, rows };
    })(),
  },
};

/** Cash held beside the holdings. */
export const WithCash: Story = { name: "with cash", args: { holdings: investmentHoldings("all", "holding", 339900) } };

/** What it is in with all three columns: All, Retirement and Brokerage. */
export const WhatItIsInThreeColumns: Story = { name: "what it is in, three columns", args: { holdings: investmentHoldings("all", "holding", 339900) } };

/** What it is in with a single column, as when Retirement is chosen. */
export const WhatItIsInOneColumn: Story = { name: "what it is in, one column", args: { holdings: investmentHoldings("retirement") } };
