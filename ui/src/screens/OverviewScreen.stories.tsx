import type { Meta, StoryObj } from "@storybook/react-vite";
import { userEvent, within } from "storybook/test";

import { categoryChoices, noHistory, overviewMtd, overviewYear, recentTransactions } from "../fixtures/sample";
import { OverviewScreen } from "./OverviewScreen";

const meta = {
  title: "Screens/OverviewScreen",
  component: OverviewScreen,
  args: {
    overview: overviewMtd,
    onOpenGroup: () => {},
    groups: categoryChoices.groups,
    onReach: async () => 3,
    onSave: () => {},
  },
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

/** The month to date: what is still to come and what will be left at month end. Each
 * category can be changed in place; the 3 transactions to sort are counted, and the one
 * among the latest is marked. */
export const MonthToDate: Story = { name: "month to date" };

/** A longer period: spending in each month against a usual month, in place of Coming up. */
export const TwelveMonths: Story = { name: "12 months", args: { overview: overviewYear } };

/** A profile whose history begins this month: there is no usual month yet. */
export const NoHistoryYet: Story = { name: "no history yet", args: { overview: noHistory.overview } };

/** Nothing left to sort: no count, no "Only to sort", no marked rows. */
export const NothingToSort: Story = {
  name: "nothing to sort",
  args: {
    overview: {
      ...overviewMtd,
      latest: recentTransactions.map((row) => (row.category ? row : { ...row, category: recentTransactions[0].category })),
      to_sort_count: 0,
      latest_to_sort: [],
    },
  },
};

/** "Only to sort" ticked: the latest transactions still to sort. */
export const OnlyToSort: Story = {
  name: "only to sort",
  play: async ({ canvasElement }) => {
    await userEvent.click(within(canvasElement).getByRole("checkbox", { name: "Only to sort" }));
  },
};
