import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";
import { userEvent, within } from "storybook/test";

import { CategoryPicker, type CategoryPickerProps } from "./CategoryPicker";

const GROUPS = [
  { id: 1, name: "Housing", categories: [{ id: 11, name: "Mortgage/rent" }, { id: 12, name: "Maintenance & repairs" }] },
  {
    id: 2,
    name: "Food",
    categories: [
      { id: 21, name: "Groceries" },
      { id: 22, name: "Dining out" },
      { id: 23, name: "Coffee shops" },
    ],
  },
  {
    id: 3,
    name: "Entertainment",
    categories: [
      { id: 31, name: "Books" },
      { id: 32, name: "Games" },
      { id: 33, name: "Streaming TV" },
      { id: 34, name: "Concerts and live events" },
      { id: 35, name: "Hobbies" },
      { id: 36, name: "Sports" },
    ],
  },
  { id: 4, name: "Health", categories: [{ id: 41, name: "Gym" }, { id: 42, name: "Pharmacy" }] },
];

/** The picker as it sits in a table cell, keeping what was picked. */
function Live(props: CategoryPickerProps) {
  const [current, setCurrent] = useState(props.current);
  return (
    <CategoryPicker
      {...props}
      current={current}
      onPick={(id, everyTime) => {
        const found = GROUPS.flatMap((group) => group.categories).find((category) => category.id === id)!;
        setCurrent(found);
        props.onPick(id, everyTime);
      }}
    />
  );
}

const meta = {
  title: "Components/CategoryPicker",
  component: CategoryPicker,
  render: (args) => <Live {...args} />,
  args: {
    label: "Category of Noodle Garden, 11 Dec 2026",
    vendor: "Noodle Garden",
    current: { id: 22, name: "Dining out" },
    groups: GROUPS,
    onPick: () => {},
    onReach: async (categoryId: number) => (categoryId === 22 ? 0 : 7),
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", minHeight: 420 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof CategoryPicker>;

export default meta;
type Story = StoryObj<typeof meta>;

const openIt: Story["play"] = async ({ canvasElement }) => {
  await userEvent.click(within(canvasElement).getByRole("button"));
};

/** A category, with a small arrow to change it. */
export const Closed: Story = {};

/** A transaction still to sort asks for a category, in the accent colour. */
export const ToSort: Story = { name: "to sort", args: { current: null } };

/** Open: the groups as headings, the current category marked; the list scrolls inside. */
export const Open: Story = { play: openIt };

/** "Every time" ticked: how many other transactions change, for the active category. */
export const EveryTime: Story = {
  name: "every time ticked",
  play: async (context) => {
    await openIt(context);
    await userEvent.click(within(context.canvasElement).getByRole("checkbox"));
  },
};

/** Before the categories arrive, the category is plain text. */
export const NoCategoriesYet: Story = { name: "no categories yet", args: { groups: undefined } };
