import type { Meta, StoryObj } from "@storybook/react-vite";

import { debtsSample } from "../fixtures/sample";
import { DebtsScreen } from "./DebtsScreen";

const meta = {
  title: "Screens/DebtsScreen",
  component: DebtsScreen,
  args: { debts: debtsSample },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof DebtsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The home's mortgage first, a car loan whose lender gave no details, then two cards. */
export const LoansAndCards: Story = {};

/** No loans or cards yet. */
export const Nothing: Story = { args: { debts: { loans: [], cards: [], cards_owed: { minor: 0, currency: "USD" } } } };
