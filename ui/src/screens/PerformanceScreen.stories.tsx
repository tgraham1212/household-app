import type { Meta, StoryObj } from "@storybook/react-vite";

import { brokerage, performance } from "../fixtures/sample";
import { PerformanceChoice, PerformanceScreen } from "./PerformanceScreen";

const meta = {
  title: "Screens/Investments, Performance",
  component: PerformanceScreen,
  args: { performance },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)", display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
        <div style={{ alignSelf: "flex-end" }}>
          <PerformanceChoice
            performance={args.performance}
            period={args.performance.period}
            accounts={args.performance.accounts}
            onPeriod={() => {}}
            onAccounts={() => {}}
          />
        </div>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof PerformanceScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Two years of three accounts against the S&P 500. */
export const TwoYears: Story = { name: "two years" };

/** An account whose value worked out from its activity is far from its balance is named. */
export const Checked: Story = {
  name: "an account named by the check",
  args: {
    performance: {
      ...performance,
      checks: [
        {
          account: brokerage,
          day: "2026-03-02",
          rebuilt: { minor: 4800000, currency: "USD" },
          balance: { minor: 5000000, currency: "USD" },
        },
      ],
    },
  },
};

/** No investment accounts yet. */
export const None: Story = {
  name: "no investment accounts",
  args: { performance: { ...performance, by_account: { ...performance.by_account, groups: [] } } },
};
