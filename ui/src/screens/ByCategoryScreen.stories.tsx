import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { byCategory, byGroup, categoryChoices, income } from "../fixtures/sample";
import { ByCategoryIncome } from "./ByCategoryIncome";
import { ByCategoryChoice, type ByCategoryPick, ByCategoryScreen } from "./ByCategoryScreen";

const meta = {
  title: "Screens/Cash flow, By category",
  component: ByCategoryScreen,
  args: { data: byGroup },
} satisfies Meta<typeof ByCategoryScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The group Food: its categories stacked by month, their shares, and each month against the usual. */
export const AGroup: Story = { name: "a group" };

/** Groceries alone, against its usual month. */
export const ACategory: Story = { name: "a category", args: { data: byCategory } };

/** The choice that sits at the right of the views row, with Income first. */
export const HeaderControl: Story = {
  name: "with its header choice",
  render: () => {
    const [pick, setPick] = useState<ByCategoryPick>({ kind: "group", id: byGroup.group_id });
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
        <div style={{ display: "flex", alignSelf: "flex-end" }}>
          <ByCategoryChoice groups={categoryChoices.groups} value={pick} onChange={setPick} />
        </div>
        {pick.kind === "income" ? (
          <ByCategoryIncome income={income} />
        ) : (
          <ByCategoryScreen data={pick.kind === "group" ? byGroup : byCategory} />
        )}
      </div>
    );
  },
};
