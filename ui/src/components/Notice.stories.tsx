import type { Meta, StoryObj } from "@storybook/react-vite";

import { Notice } from "./Notice";

const meta = {
  title: "Components/Notice",
  component: Notice,
  args: { message: "That password does not open the home profile." },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 360 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Notice>;

export default meta;
type Story = StoryObj<typeof meta>;

export const MessageOnly: Story = { name: "message only" };

/** With what to do next. */
export const WithAWait: Story = {
  name: "with a wait",
  args: { children: "You can try again in 8 seconds." },
};
