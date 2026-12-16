import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { monthly } from "../fixtures/projections";
import { usualSteps } from "../screens/MonthlyScreen";
import { UsualSteps } from "./UsualSteps";

const meta = {
  title: "Charts/UsualSteps",
  component: UsualSteps,
  args: {
    title: "A usual month, from income to what is left",
    steps: usualSteps(monthly.usual!),
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 720 }}>
        <Panel title="A usual month" note="last 12 months">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof UsualSteps>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Income, the three essential kinds, what that covers, the three discretionary kinds, what is left over, money moved to investments, and what the cash grows by. */
export const FromIncomeToCash: Story = {};

/** A month that spends more than it earns: no bar runs below zero. */
export const SpendingPastIncome: Story = {
  args: {
    steps: usualSteps({
      ...monthly.usual!,
      income: { minor: 300000, currency: "USD" },
      left_over: { minor: -153100, currency: "USD" },
      cash_growth: { minor: -253100, currency: "USD" },
    }),
  },
};
