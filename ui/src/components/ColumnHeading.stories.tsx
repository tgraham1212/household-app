import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import type { SortOrder } from "../api/client";
import { ColumnHeading, MenuCheck, MenuChoice, MenuGroup, ariaSort } from "./ColumnHeading";
import tableStyles from "./DataTable.module.css";

const meta = {
  title: "Components/ColumnHeading",
  component: ColumnHeading,
  args: { label: "Amount", sorted: null, onSort: () => {} },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", minHeight: 320 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof ColumnHeading>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Plain: Story = { name: "not sorted" };

export const Sorted: Story = { name: "sorted, largest out first", args: { sorted: "asc" } };

export const Filtered: Story = {
  name: "a filter on",
  args: { label: "Category", filtered: true, menu: () => <p>The category checklist</p> },
};

/** A row of headings as a table draws them: choose one to sort, again to turn it around. */
export const Headings: Story = {
  name: "a row of headings",
  render: () => {
    const [sort, setSort] = useState<{ column: string; order: SortOrder }>({ column: "Date", order: "desc" });
    const [gain, setGain] = useState<"gains" | "losses" | "any">("losses");
    const [ticked, setTicked] = useState<string[]>(["Groceries", "Dining out"]);
    const choose = (column: string) =>
      setSort(sort.column === column ? { column, order: sort.order === "asc" ? "desc" : "asc" } : { column, order: column === "Date" ? "desc" : "asc" });
    const sortedBy = (column: string) => (sort.column === column ? sort.order : null);
    return (
      <table className={tableStyles.table}>
        <thead>
          <tr>
            {["Date", "Description", "Amount"].map((column) => (
              <th key={column} scope="col" className={tableStyles.heading} data-align="left" aria-sort={ariaSort(sortedBy(column))}>
                <ColumnHeading label={column} sorted={sortedBy(column)} onSort={() => choose(column)} />
              </th>
            ))}
            <th scope="col" className={tableStyles.heading} data-align="left">
              <ColumnHeading
                label="Category"
                sorted={sortedBy("Category")}
                filtered={ticked.length > 0}
                menu={() => (
                  <>
                    <MenuCheck label="Sort by group, then category" checked={sort.column === "Category"} onChange={() => choose("Category")} />
                    <MenuCheck label="Food" checked={ticked.length === 3} mixed={ticked.length > 0} onChange={(on) => setTicked(on ? ["Groceries", "Dining out", "Fast food & coffee"] : [])} />
                    {["Groceries", "Dining out", "Fast food & coffee"].map((name) => (
                      <MenuCheck
                        key={name}
                        indent
                        label={name}
                        checked={ticked.includes(name)}
                        onChange={(on) => setTicked(on ? [...ticked, name] : ticked.filter((one) => one !== name))}
                      />
                    ))}
                  </>
                )}
              />
            </th>
            <th scope="col" className={tableStyles.heading} data-align="right">
              <ColumnHeading
                label="Gain"
                sorted={sortedBy("Gain")}
                filtered={gain !== "any"}
                menu={(close) => (
                  <MenuGroup label="Show">
                    {(["gains", "losses", "any"] as const).map((choice) => (
                      <MenuChoice
                        key={choice}
                        checked={gain === choice}
                        onChoose={() => {
                          setGain(choice);
                          close();
                        }}
                      >
                        {choice === "gains" ? "Gains" : choice === "losses" ? "Losses" : "Any"}
                      </MenuChoice>
                    ))}
                  </MenuGroup>
                )}
              />
            </th>
          </tr>
        </thead>
      </table>
    );
  },
};
