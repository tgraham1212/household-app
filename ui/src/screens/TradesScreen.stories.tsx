import type { Meta, StoryObj } from "@storybook/react-vite";

import { userEvent, within } from "storybook/test";

import { tradesSample, tradesView } from "../fixtures/sample";
import { TRADES_UNNARROWED, TradesChoice, TradesScreen } from "./TradesScreen";

const meta = {
  title: "Screens/Investments, Trades",
  component: TradesScreen,
  args: { trades: tradesSample },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)", display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
        <div style={{ alignSelf: "flex-end" }}>
          <TradesChoice
            trades={args.trades}
            accounts={args.trades.accounts}
            term={args.trades.term}
            sold={args.trades.sold}
            onAccounts={() => {}}
            onTerm={() => {}}
            onSold={() => {}}
            narrow={args.narrow}
            onNarrow={() => {}}
          />
        </div>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof TradesScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Every trade of the last two years, with the tax on the Brokerage ones. */
export const LastTwoYears: Story = { name: "last two years" };

/** Brokerage and long term only. */
export const LongTermBrokerage: Story = { name: "brokerage, long term", args: { trades: tradesView("brokerage", "long") } };

/** Nothing becomes long term soon, and one trade has no cost. */
export const NothingSoon: Story = {
  name: "nothing soon, a trade without a cost",
  args: {
    trades: {
      ...tradesSample,
      soon: [],
      figures: { ...tradesSample.figures, left_out: 1 },
    },
  },
};

/** No trades sold in the year chosen. */
export const None: Story = {
  name: "no trades",
  args: { trades: { ...tradesView("all", "any", "2024"), years: tradesSample.years } },
};

/** A search for "aapl": the figures, the dots, By group and the list cover its trades; the count and Clear all show. */
export const Searched: Story = {
  name: "a search on",
  args: {
    trades: tradesView("all", "any", "last-2-years", { q: "aapl" }),
    narrow: { ...TRADES_UNNARROWED, q: "aapl" },
  },
};

/** The Gain heading open on Losses, the largest loss first. */
export const GainMenu: Story = {
  name: "the Gain menu open on losses",
  args: {
    trades: tradesView("all", "any", "last-2-years", { gain: "losses" }),
    narrow: { ...TRADES_UNNARROWED, gain: "losses", sort: "gain", order: "asc" },
  },
  play: async ({ canvasElement }) => {
    await userEvent.click(within(canvasElement).getByRole("button", { name: /^Gain,/ }));
  },
};
