import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { Refusal, type Categories } from "../api/client";
import { categoryChoices } from "../fixtures/sample";
import { CategoriesScreen } from "./CategoriesScreen";

const done = (): Promise<unknown> => Promise.resolve();

const meta = {
  title: "Screens/Settings, Categories",
  component: CategoriesScreen,
  args: {
    choices: categoryChoices,
    onAddGroup: done,
    onChangeGroup: done,
    onAddCategory: done,
    onRenameCategory: done,
    onSetCategorySettings: done,
    onRemoveRule: done,
    onMatchLabel: done,
  },
} satisfies Meta<typeof CategoriesScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The 16 starting groups, two vendor rules, and the bank's labels seen; one label is still To sort. */
export const Ordinary: Story = { name: "starting groups" };

/** Before any vendor rule is set or any label is seen. */
export const Empty: Story = {
  name: "no rules or labels yet",
  args: { choices: { ...categoryChoices, vendor_rules: [], bank_labels: [] } },
};

/** A name already used is refused in the engine's words, beside the form that sent it. */
export const NameUsed: Story = {
  name: "a name already used",
  args: { onAddGroup: () => Promise.reject(new Refusal(409, "There is already a group called Food.")) },
};

/** Changes are kept in the story: move groups, change what they count as, add and rename. */
export const Changing: Story = {
  name: "changing",
  render: (args) => {
    const [choices, setChoices] = useState<Categories>(categoryChoices);
    const groups = choices.groups;
    let next = 100;
    return (
      <CategoriesScreen
        {...args}
        choices={choices}
        onChangeGroup={async (id, change) => {
          const moved = [...groups];
          const at = moved.findIndex((group) => group.id === id);
          const [group] = moved.splice(at, 1);
          const updated = { ...group, ...(change.name ? { name: change.name } : {}), ...(change.counts_as ? { counts_as: change.counts_as } : {}) };
          moved.splice(change.position ? change.position - 1 : at, 0, updated);
          setChoices({ ...choices, groups: moved });
        }}
        onAddGroup={async (name, countsAs) => {
          setChoices({ ...choices, groups: [...groups, { id: next++, name, counts_as: countsAs, categories: [] }] });
        }}
        onAddCategory={async (groupId, name) => {
          setChoices({
            ...choices,
            groups: groups.map((group) =>
              group.id === groupId ? { ...group, categories: [...group.categories, { id: next++, name, essential: false, everyday: false }] } : group,
            ),
          });
        }}
        onSetCategorySettings={async (categoryId, settings) => {
          setChoices({
            ...choices,
            groups: groups.map((group) => ({
              ...group,
              categories: group.categories.map((category) =>
                category.id === categoryId ? { ...category, ...settings } : category,
              ),
            })),
          });
        }}
        onRemoveRule={async (ruleId) => {
          setChoices({ ...choices, vendor_rules: choices.vendor_rules.filter((rule) => rule.id !== ruleId) });
        }}
      />
    );
  },
};
