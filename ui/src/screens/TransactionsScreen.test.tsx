// Requirement 10.14: the transactions view lists an account's transactions.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Transaction, TransactionPage } from "../api/client";
import { accounts, allAccountsPage, transactionPage } from "../fixtures/sample";
import { AccountPicker, TransactionsScreen } from "./TransactionsScreen";

afterEach(cleanup);

function transaction(id: number, posted_on: string, pending = false): Transaction {
  return {
    id,
    account_id: 1,
    posted_on,
    description: `Purchase ${id}`,
    merchant: null,
    vendor: `Purchase ${id}`,
    bank_label: "FOOD_AND_DRINK_GROCERIES",
    category: { id: 21, name: "Groceries", group_id: 3, group: "Food", counts_as: "spending" },
    category_from: "bank",
    repeats: null,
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

test("all accounts together, each transaction naming its account", () => {
  render(<TransactionsScreen accounts={accounts} page={allAccountsPage} onChoose={() => {}} onPage={() => {}} />);

  expect(screen.getByRole("heading", { name: "All accounts" })).toBeTruthy();
  expect(screen.getByRole("columnheader", { name: "Account" })).toBeTruthy();
  const rows = screen.getAllByRole("row").slice(1);
  expect(rows.length).toBe(6);
  expect(rows[0].textContent).toContain("Everyday Checking …4417");
  expect(rows[1].textContent).toContain("Rewards Card …7751");
  expect(rows[4].textContent).toContain("Joint Checking …2093");
  expect(screen.getByText("1 to 6 of 3,862")).toBeTruthy();
});

test("one account's transactions leave out the account column", () => {
  render(<TransactionsScreen accounts={accounts} page={transactionPage} onChoose={() => {}} onPage={() => {}} />);
  expect(screen.queryByRole("columnheader", { name: "Account" })).toBeNull();
});

test("the picker offers all accounts first, then each account", () => {
  const onChoose = vi.fn();
  render(<AccountPicker accounts={accounts} chosenId={null} onChoose={onChoose} />);
  const picker = screen.getByRole("combobox", { name: "Account" }) as HTMLSelectElement;

  expect(picker.options.length).toBe(accounts.length + 1);
  expect(picker.options[0].textContent).toBe("All accounts");
  expect(picker.value).toBe("all");
  fireEvent.change(picker, { target: { value: String(accounts[1].id) } });
  expect(onChoose).toHaveBeenLastCalledWith(accounts[1].id);
  fireEvent.change(picker, { target: { value: "all" } });
  expect(onChoose).toHaveBeenLastCalledWith(null);
});

test("a missing category or amount is shown as such", () => {
  render(<TransactionsScreen accounts={accounts} page={transactionPage} onChoose={() => {}} onPage={() => {}} />);

  expect(screen.getByText("Cash withdrawal").closest("tr")?.textContent).toContain("to sort");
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
