import type { Meta, StoryObj } from "@storybook/react-vite";

import { longTerm, longTermCashShort, longTermHeld, longTermHeldLevel, longTermNoHistory } from "../fixtures/projections";
import { LongTermScreen } from "./LongTermScreen";

const meta = {
  title: "Screens/LongTermScreen",
  component: LongTermScreen,
  args: { longTerm },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof LongTermScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Every part grows; the mortgage is paid off in June 2041. The view opens on 20 years. */
export const Growing: Story = { args: { onOpenAssumptions: () => {} } };

/** The same answer after choosing 5Y. */
export const FiveYears: Story = {
  args: { onOpenAssumptions: () => {} },
  play: async ({ canvasElement }) => {
    const button = canvasElement.querySelector<HTMLButtonElement>('button[aria-label="5 years"]');
    button?.click();
  },
};

/** A home with no growth figures and a loan with no schedule are held level, and named. */
export const HeldLevel: Story = { args: { longTerm: longTermHeldLevel } };

/** Cash spent down so that it falls below zero in year 14: named in the figures, drawn through 0. */
export const CashBelowZero: Story = { args: { longTerm: longTermCashShort } };

/** Parts held level, and cash falling below zero in year 14. */
export const HeldAndShort: Story = { args: { longTerm: longTermHeld } };

/** Not yet a whole month of history. */
export const NoHistory: Story = { args: { longTerm: longTermNoHistory } };
