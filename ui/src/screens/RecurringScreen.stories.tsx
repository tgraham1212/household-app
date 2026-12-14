import type { Meta, StoryObj } from "@storybook/react-vite";

import { recurring, recurringSorted } from "../fixtures/sample";
import { RecurringScreen } from "./RecurringScreen";

const meta = {
  title: "Screens/Cash flow, Recurring",
  component: RecurringScreen,
  args: { recurring, onMark: () => {} },
} satisfies Meta<typeof RecurringScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Two vendors wait to be marked Recurring or One-time. */
export const ToSort: Story = { name: "2 vendors to sort" };

/** Nothing waits, so there is no to-sort list. */
export const AllSorted: Story = { name: "nothing to sort", args: { recurring: recurringSorted } };
