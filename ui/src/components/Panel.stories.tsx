import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "./Panel";

const meta = {
  title: "Components/Panel",
  component: Panel,
  args: {
    title: "Spending by category",
    children: <p>Tables and charts go here.</p>,
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 560 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Panel>;

export default meta;
type Story = StoryObj<typeof meta>;

export const TitleOnly: Story = {};

/** The note says what the panel covers, such as the period. */
export const WithANote: Story = { args: { note: "12 months to November" } };

/** Panels side by side line up along their top rules. */
export const SideBySide: Story = {
  render: () => (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-7)" }}>
      <Panel title="Net worth" note="18 months">
        <p>First panel.</p>
      </Panel>
      <Panel title="Cash flow" note="November">
        <p>Second panel.</p>
      </Panel>
    </div>
  ),
};
