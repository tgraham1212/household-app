// Requirement 10.14: the transactions view lists an account's transactions.
// Requirements 11.21 and 11.22: it filters, says what repeats, and changes a category beside the list.

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Transaction, TransactionPage } from "../api/client";
import { accounts, allAccountsPage, categoryRef, startingGroups, transactionPage } from "../fixtures/sample";
import { AccountPicker, RegisterFilters, TransactionsScreen } from "./TransactionsScreen";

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

  expect(screen.getByText("Cash withdrawal").closest("tr")?.textContent).toContain("To sort");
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

function row(id: number, vendor: string, category: string | null, extra: Partial<Transaction> = {}): Transaction {
  return {
    ...transaction(id, "2026-12-07"),
    description: vendor.toUpperCase(),
    vendor,
    bank_label: "GENERAL_MERCHANDISE_SUPERSTORES",
    category: category === null ? null : categoryRef(category),
    category_from: category === null ? "none" : "bank",
    account: "Rewards Card",
    ...extra,
  };
}

const page = (transactions: Transaction[], show: TransactionPage["show"] = "all"): TransactionPage => ({
  ...allAccountsPage,
  transactions,
  total: transactions.length,
  to_sort: 3,
  show,
  pages: 1,
});

test("filters by to sort, recurring and one-time", () => {
  const onShow = vi.fn();
  render(<RegisterFilters show="all" toSort={3} onShow={onShow} />);
  const filters = within(screen.getByRole("group", { name: "Show" })).getAllByRole("button");
  expect(filters.map((filter) => filter.textContent)).toEqual(["All", "To sort (3)", "Recurring", "One-time"]);
  fireEvent.click(screen.getByRole("button", { name: "To sort (3)" }));
  fireEvent.click(screen.getByRole("button", { name: "Recurring" }));
  fireEvent.click(screen.getByRole("button", { name: "One-time" }));
  expect(onShow.mock.calls).toEqual([["to_sort"], ["recurring"], ["one_time"]]);
  cleanup();

  // To sort chosen: the engine sends only those 3, and each says so.
  const toSort = [row(3, "Fernwood Pharmacy", null), row(2, "Tall Pines Hardware", null), row(1, "Cash withdrawal", null)];
  render(<TransactionsScreen accounts={accounts} page={page(toSort, "to_sort")} onChoose={() => {}} onPage={() => {}} />);
  const rows = screen.getAllByRole("row").slice(1);
  expect(rows).toHaveLength(3);
  expect(rows.every((listed) => listed.textContent?.includes("To sort"))).toBe(true);
  cleanup();

  // A recurring transaction says how often it repeats.
  const streamline = row(4, "Streamline TV", "Streaming TV", { repeats: "monthly" });
  render(<TransactionsScreen accounts={accounts} page={page([streamline])} onChoose={() => {}} onPage={() => {}} />);
  expect(screen.getByRole("columnheader", { name: "Repeats" })).toBeTruthy();
  expect(screen.getByText("STREAMLINE TV").closest("tr")?.textContent).toContain("every month");

  // Nothing left to sort is said in words.
  cleanup();
  render(<TransactionsScreen accounts={accounts} page={page([], "to_sort")} onChoose={() => {}} onPage={() => {}} />);
  expect(screen.getByText("Nothing to sort.")).toBeTruthy();
});

test("changes a category beside the list", async () => {
  const corner = row(7, "Corner Market", "Personal supplies");
  const other = row(6, "Harbor Grill", "Dining out");
  const groceries = categoryRef("Groceries").id;
  const onSave = vi.fn();
  const onReach = vi.fn(async () => 23);
  const onChooseRow = vi.fn();
  const shown = (chosenId: number | null) => (
    <TransactionsScreen
      accounts={accounts}
      page={page([other, corner])}
      onChoose={() => {}}
      onPage={() => {}}
      groups={startingGroups}
      chosenId={chosenId}
      onChooseRow={onChooseRow}
      onReach={onReach}
      onSave={onSave}
    />
  );
  const { rerender } = render(shown(null));

  // The newest is shown until another is chosen.
  expect(screen.getByRole("heading", { name: "Harbor Grill" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "CORNER MARKET" }));
  expect(onChooseRow).toHaveBeenCalledWith(7);
  // A click anywhere in the row chooses it too.
  fireEvent.click(within(screen.getByRole("table")).getByText("Personal supplies"));
  expect(onChooseRow).toHaveBeenCalledTimes(2);
  expect(onChooseRow).toHaveBeenLastCalledWith(7);
  rerender(shown(7));
  expect(screen.getByRole("heading", { name: "Corner Market" })).toBeTruthy();
  expect(within(screen.getByRole("table")).getByText("CORNER MARKET").closest("tr")?.getAttribute("aria-current")).toBe("true");
  const details = screen.getByRole("heading", { name: "Corner Market" }).closest("section")!;
  expect(details.textContent).toContain("Rewards Card");
  expect(details.textContent).toContain("General merchandise, superstores");
  expect(details.textContent).toContain("No, one-time");
  const category = screen.getByRole("combobox", { name: "Category" }) as HTMLSelectElement;

  // Changed once: Groceries, not every time, then Save.
  fireEvent.change(category, { target: { value: `category:${groceries}` } });
  expect(onSave).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(onSave).toHaveBeenLastCalledWith(7, groceries, false);
  expect(onReach).not.toHaveBeenCalled();

  // Every time: the panel says how many others change, before Save.
  fireEvent.click(screen.getByRole("checkbox", { name: "Every time for Corner Market" }));
  expect(await screen.findByText("23 other transactions change too")).toBeTruthy();
  expect(onReach).toHaveBeenCalledWith(7, groceries);
  expect(onSave).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(onSave).toHaveBeenLastCalledWith(7, groceries, true);

  // To sort is where a transaction waits, not a category to choose.
  expect(within(category).queryByRole("option", { name: "To sort" })).toBeNull();

  // Cancelled: nothing is saved and the category is what it was.
  onSave.mockClear();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(onSave).not.toHaveBeenCalled();
  await waitFor(() => expect(category.value).toBe(`category:${categoryRef("Personal supplies").id}`));
  expect((screen.getByRole("checkbox", { name: "Every time for Corner Market" }) as HTMLInputElement).checked).toBe(false);
});

test("names where a category came from, including the vendor's usual (requirement 11.1)", () => {
  const sources: [Transaction["category_from"], string][] = [
    ["you", "You"],
    ["rule", "Your rule for this vendor"],
    ["bank", "The bank's label"],
    ["usual", "Vendor's usual"],
  ];
  for (const [from, words] of sources) {
    cleanup();
    render(
      <TransactionsScreen
        accounts={accounts}
        page={page([row(7, "Maple Street Market", "Groceries", { category_from: from })])}
        onChoose={() => {}}
        onPage={() => {}}
        groups={startingGroups}
        chosenId={7}
        onChooseRow={() => {}}
        onReach={async () => 0}
        onSave={() => {}}
      />,
    );
    const details = screen.getByRole("heading", { name: "Maple Street Market" }).closest("section")!;
    expect(within(details).getByText("Category from").nextElementSibling?.textContent).toBe(words);
  }

  // Still to sort: nothing to say about where it came from.
  cleanup();
  render(
    <TransactionsScreen
      accounts={accounts}
      page={page([row(8, "Fresh Vendor", null)])}
      onChoose={() => {}}
      onPage={() => {}}
      groups={startingGroups}
      chosenId={8}
      onChooseRow={() => {}}
      onReach={async () => 0}
      onSave={() => {}}
    />,
  );
  expect(screen.queryByText("Category from")).toBeNull();
});

// Placeholders for tests that the fuller-views change's requirements name; the build writes them.
test.todo("shows the chosen transaction's vendor");
test.todo("lists one vendor's transactions on request");
test.todo("names only accounts with transactions");
