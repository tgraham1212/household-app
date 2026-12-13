// Requirement 10.15: the holdings view lists every position.

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { HoldingsAccount } from "../api/client";
import { holdings } from "../fixtures/sample";
import { HoldingsScreen } from "./HoldingsScreen";

afterEach(cleanup);

test("lists each position with symbol, quantity, price, value and cost basis", () => {
  // 3 positions in one investment account and 2 in another.
  const two: HoldingsAccount[] = [
    { ...holdings[0], positions: holdings[0].positions.slice(0, 3), total: { minor: 12529458, currency: "USD" } },
    { ...holdings[1], positions: holdings[1].positions.slice(0, 2), total: { minor: 8305803, currency: "USD" } },
  ];
  render(<HoldingsScreen accounts={two} />);

  const tables = screen.getAllByRole("table");
  expect(tables.length).toBe(2);
  const [first, second] = tables.map((table) => within(table).getAllByRole("row"));
  expect(first.length).toBe(1 + 3 + 1);
  expect(second.length).toBe(1 + 2 + 1);
  expect(first[1].textContent).toBe("NFTSXNorthfield Total Stock Index412.118$168.4211 Dec 2026$69,408.91$51,200.00");
  expect(first[4].textContent).toContain("$125,294.58");
  expect(second[3].textContent).toContain("$83,058.03");
  expect(screen.getByRole("heading", { name: "Brokerage …3306" })).toBeTruthy();
});

test("a security without a symbol shows its name and not given", () => {
  render(<HoldingsScreen accounts={[holdings[1]]} />);

  const cash = screen.getByText("Cash").closest("tr") as HTMLElement;
  expect(cash.textContent?.startsWith("not givenCash")).toBe(true);
});

test("says so when there are no investment accounts", () => {
  render(<HoldingsScreen accounts={[]} />);

  expect(screen.getByText("No investment accounts yet.")).toBeTruthy();
});
