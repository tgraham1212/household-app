import type { Meta, StoryObj } from "@storybook/react-vite";

import { connections, connectionsWaiting, refreshResult } from "../fixtures/sample";
import { ConnectionsScreen } from "./ConnectionsScreen";

const meta = {
  title: "Screens/Settings, Connections",
  component: ConnectionsScreen,
  args: { state: connections, onTakeOver: () => {}, onConnect: () => {}, onRenew: () => {} },
} satisfies Meta<typeof ConnectionsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Ordinary: Story = { name: "with two to fix" };

export const FirstVisit: Story = { name: "first visit, logins waiting", args: { state: connectionsWaiting } };

export const Running: Story = {
  name: "while a refresh runs",
  args: { state: { ...connections, refresh: { state: "running", institution: "Lakeshore Bank" } } },
};

export const Finished: Story = {
  name: "after a refresh",
  args: { state: { ...connections, refresh: { state: "finished", result: refreshResult } } },
};

export const Linking: Story = {
  name: "waiting for Plaid's page",
  args: { state: { ...connections, linking: { state: "waiting", what: "connect" } } },
};
