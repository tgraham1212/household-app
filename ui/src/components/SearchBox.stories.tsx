import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { SearchBox } from "./SearchBox";

const meta = {
  title: "Components/SearchBox",
  component: SearchBox,
  args: {
    label: "Search transactions",
    placeholder: "Search descriptions and amounts",
    value: "",
    onSearch: () => {},
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 320 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof SearchBox>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Empty: Story = { name: "empty" };

export const Searched: Story = { name: "searched", args: { value: "market" } };

/** Type, wait a moment, and the search is told below; Escape empties it. */
export const Typing: Story = {
  name: "typing",
  render: (args) => {
    const [told, setTold] = useState("");
    return (
      <div style={{ display: "grid", gap: "var(--space-3)" }}>
        <SearchBox {...args} value={told} onSearch={setTold} />
        <p>Told: “{told}”</p>
      </div>
    );
  },
};
