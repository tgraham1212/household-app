import type { Meta, StoryObj } from "@storybook/react-vite";

import { monthly, monthlyAddedLoan, monthlyNoHistory, monthlyThreeMonths } from "../fixtures/projections";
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

/** Three whole months of history: the usual month rests on 3. */
export const ThreeMonths: Story = { args: { monthly: monthlyThreeMonths } };

/** A cushion of two years, far past the usual 3 to 6 months. */
export const LongCushion: Story = {
  args: { monthly: { ...monthly, cushion: { ...monthly.cushion, months: 24.1 } } },
};

/** A loan payment not found in spending, added as a bill. */
export const AddedLoan: Story = { args: { monthly: monthlyAddedLoan } };

/** Not yet a whole month of history. */
export const NoHistory: Story = { args: { monthly: monthlyNoHistory } };
