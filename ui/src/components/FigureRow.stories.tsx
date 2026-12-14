import type { Meta, StoryObj } from "@storybook/react-vite";

import { FigureRow } from "./FigureRow";
import { Money } from "./Money";

const meta = {
  title: "Components/FigureRow",
  component: FigureRow,
  args: {
    figures: [
      { label: "Net worth", value: <Money minor={48211500} currency="USD" whole />, note: "up $1,240 this month" },
      { label: "Spent", value: <Money minor={214055} currency="USD" whole />, note: "usual by now $2,310" },
      { label: "Income", value: <Money minor={480000} currency="USD" whole /> },
      { label: "Left at month end", value: <Money minor={96400} currency="USD" whole />, note: "after $1,880 still to come" },
    ],
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof FigureRow>;

export default meta;
type Story = StoryObj<typeof meta>;

export const OverviewFigures: Story = { name: "Overview figures" };
