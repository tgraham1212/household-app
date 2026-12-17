// Requirement 10.25: Settings > History offers the import of an OFX file, shows the last import's
// message, and shows each account's history with a way to remove each import.

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Refusal, type ImportResult } from "../api/client";
import { history, importResult, importResultOff, importResultRepeat } from "../fixtures/history";
import { HistoryScreen } from "./HistoryScreen";

afterEach(cleanup);

const handlers = (result: ImportResult = importResult) => ({
  onImport: vi.fn((_: Blob) => Promise.resolve(result)),
  onRemove: vi.fn((_: number) => Promise.resolve()),
});

const rowOf = (name: string) => screen.getByText(name).closest("div") as HTMLElement;
const chooseFile = (file = new Blob(["OFXHEADER:100"])) =>
  fireEvent.change(screen.getByLabelText("OFX file"), { target: { files: [file] } });

test("shows each account's history and its imports", async () => {
  const engine = handlers();
  render(<HistoryScreen history={history} {...engine} />);

  // Each account has a row with its name, last 4 digits and the day its history begins.
  expect(within(rowOf("Everyday Checking ...4410")).getByText("Since 17 Dec 2024")).toBeTruthy();
  expect(within(rowOf("Store Card ...3381")).getByText("Since 3 Jun 2024")).toBeTruthy();
  const rewards = rowOf("Rewards Card ...7702");
  expect(within(rewards).getByText("Since 18 Dec 2024")).toBeTruthy();

  // Rewards Card's bar shows imported months in the imported colour, before Plaid's.
  const imported = rewards.querySelector("rect[data-source=imported]");
  expect(imported?.getAttribute("fill")).toBe("var(--color-history-imported)");
  expect(rewards.querySelector("rect[data-source=plaid]")?.getAttribute("fill")).toBe("var(--color-history-plaid)");

  // Only Rewards Card has an import to remove; the others offer nothing to remove.
  expect(screen.getAllByRole("button", { name: /^Remove the import/ })).toHaveLength(1);
  expect(within(rewards).getByRole("button", { name: /^Remove the import/ })).toBeTruthy();

  // The scale and legend are shared.
  expect(screen.getByText("Jun 24")).toBeTruthy();
  expect(screen.getByText("From Plaid")).toBeTruthy();
  expect(screen.getByText("Imported")).toBeTruthy();
});

test("a chosen file is imported and its message shown under the button", async () => {
  const engine = handlers();
  render(<HistoryScreen history={history} {...engine} />);
  expect(screen.getByLabelText("OFX file").getAttribute("accept")).toBe(".ofx,.qfx");
  expect(screen.getByRole("button", { name: "Import an OFX file" })).toBeTruthy();

  const file = new Blob(["OFXHEADER:100"]);
  chooseFile(file);
  const line = await screen.findByText(
    "Imported 1,284 transactions for Rewards Card ...7702, 18 Dec 2024 to 15 Oct 2026. 1,031 took their vendor's usual category; 253 are in To sort. The balance agrees with Plaid's.",
  );
  expect(engine.onImport).toHaveBeenCalledWith(file);
  // A good message carries an "ok" mark.
  expect(within(line.closest("li") as HTMLElement).getByText("ok")).toBeTruthy();
});

test("a repeat, a balance that is off and a skipped account are each said in words", async () => {
  const repeat = handlers(importResultRepeat);
  const { unmount } = render(<HistoryScreen history={history} {...repeat} />);
  chooseFile();
  await screen.findByText("Imported 0 transactions for Rewards Card ...7702. 1,284 were imported before and were skipped.");
  unmount();

  render(<HistoryScreen history={history} {...handlers(importResultOff)} />);
  chooseFile();
  const warning = await screen.findByText(/Its balance is off by \$12\.40 on 15 Dec 2026, so a transaction may be missing or doubled\./);
  // A warning carries a "!" mark, not colour alone.
  expect(within(warning.closest("li") as HTMLElement).getByText("!")).toBeTruthy();
  const skipped = screen.getByText("The account ending 7731 matches none of yours and was skipped.");
  expect(within(skipped.closest("li") as HTMLElement).getByText("!")).toBeTruthy();
});

test("a refused file shows the engine's own words", async () => {
  const onImport = vi.fn(() => Promise.reject(new Refusal(422, "This is not an OFX file.")));
  render(<HistoryScreen history={history} onImport={onImport} onRemove={vi.fn()} />);
  chooseFile();
  expect((await screen.findByRole("alert")).textContent).toContain("This is not an OFX file.");
});

test("removing an import asks once, naming the account and its days", async () => {
  const engine = handlers();
  render(<HistoryScreen history={history} {...engine} />);

  fireEvent.click(screen.getByRole("button", { name: /^Remove the import/ }));
  expect(engine.onRemove).not.toHaveBeenCalled();
  expect(screen.getByText("Remove the Rewards Card import, 18 Dec 2024 to 15 Oct 2026, and its 1,284 transactions?")).toBeTruthy();

  // Keeping it asks nothing further and removes nothing.
  fireEvent.click(screen.getByRole("button", { name: "Keep it" }));
  expect(screen.queryByText(/and its 1,284 transactions/)).toBeNull();
  expect(engine.onRemove).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: /^Remove the import/ }));
  fireEvent.click(screen.getByRole("button", { name: "Remove it" }));
  await waitFor(() => expect(engine.onRemove).toHaveBeenCalledWith(1));
  expect(engine.onRemove).toHaveBeenCalledTimes(1);
});
