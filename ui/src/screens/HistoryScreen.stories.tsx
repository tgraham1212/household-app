import type { Meta, StoryObj } from "@storybook/react-vite";

import { Refusal } from "../api/client";
import { history, historyBeforeImport, importResult } from "../fixtures/history";
import { HistoryScreen } from "./HistoryScreen";

const meta = {
  title: "Screens/HistoryScreen",
  component: HistoryScreen,
  args: {
    history,
    onImport: () => Promise.resolve(importResult),
    onRemove: () => Promise.resolve(),
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof HistoryScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Rewards Card's older months imported from a bank's file. */
export const WithAnImport: Story = {};

/** Every account from Plaid only, before any import. */
export const NoImports: Story = { args: { history: historyBeforeImport } };

/** A file the engine refuses. */
export const Refused: Story = {
  args: {
    onImport: () =>
      Promise.reject(
        new Refusal(422, "This is not an OFX file. Download it as OFX or QFX (Quicken) from the bank's website."),
      ),
  },
};
