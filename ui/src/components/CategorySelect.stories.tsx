import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { startingGroups } from "../fixtures/sample";
import { type CategoryChoice, CategorySelect } from "./CategorySelect";

const meta = {
  title: "Components/CategorySelect",
  component: CategorySelect,
  args: {
    label: "Category",
    groups: startingGroups,
    value: { kind: "category", id: 15 },
    onChange: () => {},
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 320 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof CategorySelect>;

export default meta;
type Story = StoryObj<typeof meta>;

export const ACategory: Story = { name: "a category" };

/** In the Register, a transaction may be left To sort. */
export const ToSort: Story = { name: "To sort", args: { value: null, noneLabel: "To sort", compact: true } };

/** In By category, a whole group may be chosen too. */
export const WholeGroups: Story = {
  name: "with whole groups",
  render: (args) => {
    const [value, setValue] = useState<CategoryChoice>({ kind: "group", id: 3 });
    return <CategorySelect {...args} value={value} onChange={setValue} wholeGroups />;
  },
};
