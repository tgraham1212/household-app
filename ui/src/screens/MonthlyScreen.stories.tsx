import type { Meta, StoryObj } from "@storybook/react-vite";

import { monthly, monthlyAddedLoan, monthlyNoHistory } from "../fixtures/projections";
import { MonthlyScreen } from "./MonthlyScreen";

const meta = {
  title: "Screens/MonthlyScreen",
  component: MonthlyScreen,
  args: { monthly },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof MonthlyScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Twelve whole months of history. */
export const UsualMonth: Story = {};

/** A loan payment not found in spending, added as a bill. */
export const AddedLoan: Story = { args: { monthly: monthlyAddedLoan } };

/** Not yet a whole month of history. */
export const NoHistory: Story = { args: { monthly: monthlyNoHistory } };
