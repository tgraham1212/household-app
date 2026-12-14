import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { byCategory, byGroup, categoryChoices } from "../fixtures/sample";
import { ByCategoryChoice, type ByCategoryPick, ByCategoryScreen } from "./ByCategoryScreen";
import { TableOrCharts, type ShowAs } from "./cashFlowParts";

const meta = {
  title: "Screens/Cash flow, By category",
  component: ByCategoryScreen,
  args: { data: byGroup, show: "table" },
} satisfies Meta<typeof ByCategoryScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The group Food, split into its categories. */
export const AGroup: Story = { name: "a group, as a table" };

export const AGroupAsCharts: Story = { name: "a group, as charts", args: { show: "charts" } };

/** Groceries alone, against its usual month. */
export const ACategory: Story = { name: "a category, as a table", args: { data: byCategory } };

export const ACategoryAsCharts: Story = { name: "a category, as charts", args: { data: byCategory, show: "charts" } };

/** The two controls that sit at the right of the views row. */
export const HeaderControls: Story = {
  name: "with its header controls",
  render: () => {
    const [pick, setPick] = useState<ByCategoryPick>({ kind: "group", id: byGroup.group_id });
    const [show, setShow] = useState<ShowAs>("table");
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
        <div style={{ display: "flex", gap: "var(--space-5)", alignSelf: "flex-end" }}>
          <ByCategoryChoice groups={categoryChoices.groups} value={pick} onChange={setPick} />
          <TableOrCharts value={show} onChange={setShow} />
        </div>
        <ByCategoryScreen data={pick.kind === "group" ? byGroup : byCategory} show={show} />
      </div>
    );
  },
};
