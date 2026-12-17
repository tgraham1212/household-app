import type { Meta, StoryObj } from "@storybook/react-vite";

import { Refusal } from "../api/client";
import { history, historyBeforeImport, importResult, importResultOff } from "../fixtures/history";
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

/** Choose a file as the owner would, so the screen shows what the import answered. */
function chooseAFile(canvas: HTMLElement) {
  const input = canvas.querySelector<HTMLInputElement>('input[type="file"]');
  if (!input) return;
  const files = new DataTransfer();
  files.items.add(new File(["OFXHEADER:100"], "statement.ofx"));
  input.files = files.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

/** Rewards Card's older months imported from a bank's file. */
export const WithAnImport: Story = {};

/** Every account from Plaid only, before any import. */
export const NoImports: Story = { args: { history: historyBeforeImport } };

/**
 * The message of an import whose balance is off, with an account that matches none of the
 * owner's. The file is chosen on load so the message is already showing.
 */
export const BalanceOff: Story = {
  args: { onImport: () => Promise.resolve(importResultOff) },
  play: ({ canvasElement }) => chooseAFile(canvasElement),
};

/** A file the engine refuses, chosen on load. */
export const Refused: Story = {
  play: ({ canvasElement }) => chooseAFile(canvasElement),
  args: {
    onImport: () =>
      Promise.reject(
        new Refusal(422, "This is not an OFX file. Download it as OFX or QFX (Quicken) from the bank's website."),
      ),
  },
};
