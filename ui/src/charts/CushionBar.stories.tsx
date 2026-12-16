import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CushionBar } from "./CushionBar";

const meta = {
  title: "Charts/CushionBar",
  component: CushionBar,
  args: { months: 7.2, formatMonths: (months: number) => `${months} months` },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 520 }}>
        <Panel title="Cushion" note="months">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof CushionBar>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Past the usual 3 to 6 months. */
export const PastUsual: Story = {};

/** Inside the usual range. */
export const InsideUsual: Story = { args: { months: 4.5 } };

/** Under the usual range. */
export const UnderUsual: Story = { args: { months: 1.4 } };

/** Far past the scale: the scale grows so the bar is not cut short. */
export const FarPastUsual: Story = { args: { months: 24.1 } };
