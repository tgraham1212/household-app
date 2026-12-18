import type { Meta, StoryObj } from "@storybook/react-vite";

import { income } from "../fixtures/sample";
import { ByCategoryIncome } from "./ByCategoryIncome";

const meta = {
  title: "Screens/Cash flow, By category, Income",
  component: ByCategoryIncome,
  args: { income },
} satisfies Meta<typeof ByCategoryIncome>;

export default meta;
type Story = StoryObj<typeof meta>;

export const TwoSources: Story = { name: "two sources" };

export const NoUsualMonth: Story = {
  name: "no usual month yet",
  args: { income: { ...income, usual_month: null, usual_rests_on: 0 } },
};

export const NoIncome: Story = {
  name: "no income yet",
  args: {
    income: {
      ...income,
      sources: [],
      total: {
        months: income.total.months.map((amount) => ({ ...amount, minor: 0 })),
        total: { minor: 0, currency: "USD" },
      },
      latest_month: null,
      latest_deposits: [],
      deposits: [],
    },
  },
};
