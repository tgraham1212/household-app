import type { Meta, StoryObj } from "@storybook/react-vite";

import { startingGroups, yearGrid } from "../fixtures/sample";
import { YearGridScreen } from "./YearGridScreen";

const food = startingGroups.find((group) => group.name === "Food")!;

const meta = {
  title: "Screens/Cash flow, Year grid",
  component: YearGridScreen,
  args: { grid: yearGrid },
} satisfies Meta<typeof YearGridScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The table on top; spending by group and income by source beneath it. */
export const Table: Story = { name: "table and charts" };

/** Food opened to its categories. */
export const FoodOpen: Story = { name: "Food opened", args: { initiallyOpen: [food.id] } };

