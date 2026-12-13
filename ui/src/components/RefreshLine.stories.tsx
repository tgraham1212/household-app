import type { Meta, StoryObj } from "@storybook/react-vite";

import { RefreshLine } from "./RefreshLine";

const meta = {
  title: "Components/RefreshLine",
  component: RefreshLine,
  args: { refreshedAt: "2026-12-13T12:42:00Z", onRefresh: () => {}, onFix: () => {} },
} satisfies Meta<typeof RefreshLine>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Refreshed: Story = { name: "refreshed" };

export const Running: Story = { name: "while a refresh runs", args: { running: true, reading: "Lakeshore Bank" } };

export const ToFix: Story = { name: "with something to fix", args: { toFix: 1 } };

export const Never: Story = { name: "never refreshed", args: { refreshedAt: null } };
