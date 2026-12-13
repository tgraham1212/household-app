// Requirement 10.14: the transactions view lists an account's transactions.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Transaction, TransactionPage } from "../api/client";
import { accounts, transactionPage } from "../fixtures/sample";
import { TransactionsScreen } from "./TransactionsScreen";

afterEach(cleanup);

function transaction(id: number, posted_on: string, pending = false): Transaction {
  return {
    id,
    posted_on,
    description: `Purchase ${id}`,
    merchant: null,
    category: "Groceries",
    pending,
    amount: { minor: -1000 - id, currency: "USD" },
  };
}

test("lists transactions newest first with date, description, category and amount", () => {
  // 2 pending and 40 posted, as the engine sends them: newest first.
  const listed: Transaction[] = [transaction(42, "2026-12-12", true), transaction(41, "2026-12-11", true)];
  for (let day = 40; day >= 1; day -= 1) {
    listed.push(transaction(day, `2026-11-${String(Math.min(day, 30)).padStart(2, "0")}`));
  }
  const page: TransactionPage = { ...transactionPage, transactions: listed, total: 42, page: 1, pages: 1, history_begins_on: "2026-10-14" };
  render(<TransactionsScreen accounts={accounts} page={page} onChoose={() => {}} onPage={() => {}} />);

  const rows = screen.getAllByRole("row").slice(1);
  expect(rows.length).toBe(42);
  expect(rows[0].textContent).toBe("12 Dec 2026Purchase 42 pendingGroceries−$10.42");
  expect(rows[1].textContent).toContain("Purchase 41 pending");
  expect(rows[2].textContent).toBe("30 Nov 2026Purchase 40Groceries−$10.40");
  expect(rows.filter((row) => row.textContent?.includes("pending")).length).toBe(2);
  expect(screen.getByText(/History begins 14 Oct 2026/)).toBeTruthy();
});

test("a missing category or amount is shown as such", () => {
  render(<TransactionsScreen accounts={accounts} page={transactionPage} onChoose={() => {}} onPage={() => {}} />);

  expect(screen.getByText("Cash withdrawal").closest("tr")?.textContent).toContain("none");
  expect(screen.getByText("Tall Pines Hardware").closest("tr")?.textContent).toContain("not given");
});

test("moves a page at a time, and goes no further than the newest or the oldest", () => {
  const onPage = vi.fn();
  const { rerender } = render(<TransactionsScreen accounts={accounts} page={transactionPage} onChoose={() => {}} onPage={onPage} />);

  expect(screen.getByText("1 to 6 of 1,214")).toBeTruthy();
  expect((screen.getByRole("button", { name: "Newer" }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Older" }));
  expect(onPage).toHaveBeenCalledWith(2);

  rerender(<TransactionsScreen accounts={accounts} page={{ ...transactionPage, page: 13 }} onChoose={() => {}} onPage={onPage} />);
  expect((screen.getByRole("button", { name: "Older" }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Newer" }));
  expect(onPage).toHaveBeenLastCalledWith(12);
});
