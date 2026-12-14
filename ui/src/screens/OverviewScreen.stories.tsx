import type { Meta, StoryObj } from "@storybook/react-vite";

import { noHistory, overviewMtd, overviewYear } from "../fixtures/sample";
import { OverviewScreen } from "./OverviewScreen";

const meta = {
  title: "Screens/OverviewScreen",
  component: OverviewScreen,
  args: { overview: overviewMtd, onOpenGroup: () => {} },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof OverviewScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The month to date: what is still to come and what will be left at month end. */
export const MonthToDate: Story = { name: "month to date" };

/** A longer period: spending in each month against a usual month, in place of Coming up. */
export const TwelveMonths: Story = { name: "12 months", args: { overview: overviewYear } };

/** A profile whose history begins this month: there is no usual month yet. */
export const NoHistoryYet: Story = { name: "no history yet", args: { overview: noHistory.overview } };
