import type { Meta, StoryObj } from "@storybook/react-vite";

import { income } from "../fixtures/sample";
import { IncomeScreen } from "./IncomeScreen";

const meta = {
  title: "Screens/Cash flow, Income",
  component: IncomeScreen,
  args: { income, show: "table" },
} satisfies Meta<typeof IncomeScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

export const AsTable: Story = { name: "as a table" };

export const AsCharts: Story = { name: "as charts", args: { show: "charts" } };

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
      deposits: [],
    },
  },
};
