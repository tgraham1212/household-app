import type { Meta, StoryObj } from "@storybook/react-vite";

import { startingGroups, yearGrid } from "../fixtures/sample";
import { YearGridScreen } from "./YearGridScreen";

const food = startingGroups.find((group) => group.name === "Food")!;

const meta = {
  title: "Screens/Cash flow, Year grid",
  component: YearGridScreen,
  args: { grid: yearGrid, show: "table" },
} satisfies Meta<typeof YearGridScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Table: Story = { name: "as a table" };

/** Food opened to its categories. */
export const FoodOpen: Story = { name: "Food opened", args: { initiallyOpen: [food.id] } };

/** The first 7 groups in their colours; the rest together as Other. */
export const Charts: Story = { name: "as charts", args: { show: "charts" } };
