import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { WordChoice } from "./WordChoice";

const ACCOUNTS = [
  { id: "all", word: "All", name: "All accounts" },
  { id: "retirement", word: "Retirement" },
  { id: "brokerage", word: "Brokerage" },
] as const;

type Accounts = (typeof ACCOUNTS)[number]["id"];

const meta = {
  title: "Components/WordChoice",
  component: WordChoice<Accounts>,
  args: { label: "Accounts", options: ACCOUNTS, value: "all", onChange: () => {} },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof WordChoice<Accounts>>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The investment views' account filter, All chosen. */
export const AllAccounts: Story = { name: "All accounts" };

/** Click a word to move the marker. */
export const Choosing: Story = {
  render: (args) => {
    const [value, setValue] = useState<Accounts>("brokerage");
    return <WordChoice {...args} value={value} onChange={setValue} />;
  },
};
