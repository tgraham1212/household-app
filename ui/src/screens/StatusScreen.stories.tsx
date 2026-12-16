import type { Meta, StoryObj } from "@storybook/react-vite";

import { StatusScreen } from "./StatusScreen";

const STATUS = {
  app: "Household",
  version: "0.2.0",
  profile: "home",
  locked: null,
  recovery_key_waiting: false,
  backup: { newest: "2026-12-13T12:41:00Z", missed: null },
  rentcast: { this_month: 1, free: 50, stop_at: 10 },
};

const meta = {
  title: "Screens/Settings, Status",
  component: StatusScreen,
  args: { status: STATUS },
} satisfies Meta<typeof StatusScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Ordinary: Story = {};

export const Missed: Story = {
  name: "backup missed",
  args: { status: { ...STATUS, backup: { newest: null, missed: "No backup folder is set." } } },
};
