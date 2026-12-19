// Requirement 10.14: the transactions view lists an account's transactions.
// Requirements 11.21 and 11.22: it filters, says what repeats, and changes a category beside the list.

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { RegisterNarrowing, Transaction, TransactionPage, VendorHistory } from "../api/client";
import { accounts, allAccountsPage, categoryRef, marketPage, startingGroups, transactionPage, vendorHistory, vendorSeenOnce } from "../fixtures/sample";
import { AccountPicker, RegisterFilters, RegisterVendor, REGISTER_UNNARROWED, TransactionsScreen } from "./TransactionsScreen";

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

test("the picker offers all accounts first, then each account that has transactions", () => {
  const onChoose = vi.fn();
  render(<AccountPicker accounts={accounts} chosenId={null} onChoose={onChoose} />);
  const picker = screen.getByRole("combobox", { name: "Account" }) as HTMLSelectElement;

  expect(picker.options.length).toBe(accounts.filter((account) => account.transactions > 0).length + 1);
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

const withVendor = (answer: VendorHistory, onShowVendor = vi.fn()) => (
  <TransactionsScreen
    accounts={accounts}
    page={page([row(3790, answer.vendor, "Groceries")])}
    onChoose={() => {}}
    onPage={() => {}}
    groups={startingGroups}
    chosenId={3790}
    onChooseRow={() => {}}
    onReach={async () => 0}
    onSave={() => {}}
    onVendor={async () => answer}
    onShowVendor={onShowVendor}
  />
);

test("shows the chosen transaction's vendor", async () => {
  const { unmount } = render(withVendor(vendorHistory));
  expect(await screen.findByText("76 times")).toBeTruthy();
  const panel = screen.getByText("76 times").closest("section")!;
  expect(within(panel).getByText("since Jan 2025")).toBeTruthy();
  expect(within(panel).getByText("$43.08")).toBeTruthy();
  expect(within(panel).getByText("about every week")).toBeTruthy();
  // The 12 months' total, with the main category beneath.
  expect(within(panel).getByText("12 months")).toBeTruthy();
  expect(within(panel).getByText("Groceries")).toBeTruthy();
  // A bar for each month, in a chart that grows with the window.
  expect(panel.querySelector('[data-chart-box][data-chart-grow="window"]')).not.toBeNull();
  // The 8 latest other visits.
  const others = within(within(panel).getByRole("table", { name: "Other times at Saturday Market" }));
  expect(others.getAllByRole("row").slice(1)).toHaveLength(8);
  expect(others.getAllByRole("columnheader").map((head) => head.textContent)).toEqual(["Date", "Account", "Amount"]);
  unmount();

  // Seen once: no rhythm and no other visits.
  render(withVendor(vendorSeenOnce));
  expect(await screen.findByText("1 time")).toBeTruthy();
  const once = screen.getByText("1 time").closest("section")!;
  expect(within(once).queryByText(/about every/)).toBeNull();
  expect(within(once).getByText("No other visits.")).toBeTruthy();
  expect(within(once).queryByRole("button", { name: /Show all/ })).toBeNull();
});

test("lists one vendor's transactions on request", async () => {
  const onShowVendor = vi.fn();
  const { unmount } = render(withVendor(vendorHistory, onShowVendor));
  fireEvent.click(await screen.findByRole("button", { name: "Show all 76 in the list" }));
  expect(onShowVendor).toHaveBeenCalledWith({ key: "saturday market", direction: "out" });
  unmount();

  // The header names the vendor beside the filters, and clears it.
  const onClear = vi.fn();
  render(<RegisterVendor vendor="Saturday Market" onClear={onClear} />);
  expect(screen.getByText("Saturday Market")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Clear" }));
  expect(onClear).toHaveBeenCalledTimes(1);
});

test("names only accounts with transactions", () => {
  const empty = accounts.filter((account) => account.transactions === 0);
  expect(empty.length).toBe(3);
  const { rerender } = render(<AccountPicker accounts={accounts} chosenId={null} onChoose={() => {}} />);
  const picker = screen.getByRole("combobox", { name: "Account" }) as HTMLSelectElement;
  const names = () => Array.from(picker.options).map((option) => option.textContent ?? "");
  expect(names()).toHaveLength(accounts.length - empty.length + 1);
  expect(names()[0]).toBe("All accounts");
  for (const account of empty) expect(names().some((name) => name.startsWith(account.name))).toBe(false);
  // A chosen account with none stays shown, so the screen does not jump.
  rerender(<AccountPicker accounts={accounts} chosenId={empty[0].id} onChoose={() => {}} />);
  expect(names()).toHaveLength(accounts.length - empty.length + 2);
  expect(picker.value).toBe(String(empty[0].id));
});

// The search, category filter and sort (requirements 11.40 to 11.43, search-and-filters).

function narrowed(narrow: Partial<RegisterNarrowing>, page: TransactionPage = marketPage, onNarrow = vi.fn()) {
  render(
    <TransactionsScreen
      accounts={accounts}
      page={page}
      onChoose={() => {}}
      onPage={() => {}}
      groups={startingGroups}
      onReach={async () => 0}
      onSave={() => {}}
      narrow={{ ...REGISTER_UNNARROWED, ...narrow }}
      onNarrow={onNarrow}
    />,
  );
  return onNarrow;
}

test("searches descriptions, vendors and amounts", () => {
  const onNarrow = narrowed({ q: "market" });
  const box = screen.getByRole("searchbox", { name: "Search transactions" }) as HTMLInputElement;
  expect(box.placeholder).toBe("Search descriptions and amounts");
  expect(box.value).toBe("market");
  expect(screen.getAllByRole("row").slice(1)).toHaveLength(marketPage.transactions.length);

  fireEvent.change(box, { target: { value: "48.33" } });
  fireEvent.keyDown(box, { key: "Enter" });
  expect(onNarrow).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, q: "48.33" });
  cleanup();

  // Nothing matches: the list says so, and the count reads 0 of the total.
  narrowed({ q: "zzz" }, { ...marketPage, transactions: [], total: 0 });
  expect(screen.getByText("No transactions match.")).toBeTruthy();
  expect(screen.getByText("0 of 3,862")).toBeTruthy();
});

test("sorts by group and filters by category", () => {
  const onNarrow = narrowed({ sort: "category", order: "asc", categories: [] });
  // Sorted by category: a small row names each group above its first row.
  const names = ["Housing", "Food", "Transportation"];
  for (const name of names) expect(screen.getAllByText(name)).toHaveLength(1);
  expect(screen.getAllByRole("row").slice(1).length).toBe(marketPage.transactions.length + names.length);

  fireEvent.click(screen.getByRole("button", { name: "Category, sorted ascending" }));
  const menu = within(screen.getByRole("dialog", { name: "Category" }));
  const sortBox = menu.getByRole("checkbox", { name: "Sort by group, then category" }) as HTMLInputElement;
  expect(sortBox.checked).toBe(true);
  fireEvent.click(sortBox);
  expect(onNarrow).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, sort: "date", order: "desc" });

  // Only spending and income groups are offered, in the owner's order.
  const offered = startingGroups.filter((group) => group.counts_as !== "not_counted");
  expect(menu.getAllByRole("checkbox").length).toBe(
    1 + offered.length + offered.reduce((sum, group) => sum + group.categories.length, 0),
  );
  expect(menu.getByText("Every category")).toBeTruthy();

  // Ticking a group ticks all its categories.
  const food = startingGroups.find((group) => group.name === "Food")!;
  fireEvent.click(menu.getByRole("checkbox", { name: "Food" }));
  expect(onNarrow).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, sort: "category", order: "asc", categories: food.categories.map((category) => category.id) });
  cleanup();

  // Three ticked: the heading shows a filter, the menu counts them, and a half-ticked group is mixed.
  const ticked = food.categories.map((category) => category.id);
  const again = narrowed({ categories: ticked.slice(0, 2) });
  fireEvent.click(screen.getByRole("button", { name: "Category, filtered" }));
  const open = within(screen.getByRole("dialog", { name: "Category" }));
  expect(open.getByText("2 categories")).toBeTruthy();
  const group = open.getByRole("checkbox", { name: "Food" }) as HTMLInputElement;
  expect(group.checked).toBe(false);
  expect(group.indeterminate).toBe(true);
  expect((open.getByRole("checkbox", { name: "Groceries" }) as HTMLInputElement).checked).toBe(true);
  // Unticking a ticked category leaves the others; Clear clears the categories only.
  fireEvent.click(open.getByRole("checkbox", { name: "Groceries" }));
  expect(again).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, categories: [ticked[1]] });
  fireEvent.click(open.getByRole("button", { name: "Clear" }));
  expect(again).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, categories: [] });
});

test("sorts by any heading", () => {
  const onNarrow = narrowed({});
  expect(screen.getByRole("columnheader", { name: /Date/ }).getAttribute("aria-sort")).toBe("descending");
  expect(screen.getByRole("columnheader", { name: /Amount/ }).getAttribute("aria-sort")).toBeNull();
  // A new column starts at its own first order: Amount, largest out first.
  fireEvent.click(screen.getByRole("button", { name: "Amount" }));
  expect(onNarrow).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, sort: "amount", order: "asc" });
  fireEvent.click(screen.getByRole("button", { name: "Description" }));
  expect(onNarrow).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, sort: "description", order: "asc" });
  fireEvent.click(screen.getByRole("button", { name: "Account" }));
  expect(onNarrow).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, sort: "account", order: "asc" });
  // The heading in use turns its order around; Date starts newest first.
  cleanup();
  const first = narrowed({});
  fireEvent.click(screen.getByRole("button", { name: "Date, sorted descending" }));
  expect(first).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, order: "asc" });
  cleanup();

  const second = narrowed({ sort: "amount", order: "asc" });
  expect(screen.getByRole("columnheader", { name: /Amount/ }).getAttribute("aria-sort")).toBe("ascending");
  expect(screen.getByRole("columnheader", { name: /Date/ }).getAttribute("aria-sort")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Amount, sorted ascending" }));
  expect(second).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, sort: "amount", order: "desc" });
  fireEvent.click(screen.getByRole("button", { name: "Date" }));
  expect(second).toHaveBeenLastCalledWith({ ...REGISTER_UNNARROWED, sort: "date", order: "desc" });
  // Repeats is not a heading that sorts.
  expect(screen.queryByRole("button", { name: "Repeats" })).toBeNull();
});

test("shows how many match and clears them", () => {
  // Nothing set: no count and no Clear all.
  narrowed({}, allAccountsPage);
  expect(screen.queryByRole("button", { name: "Clear all" })).toBeNull();
  expect(screen.queryByText("3,862 of 3,862")).toBeNull();
  cleanup();

  const onNarrow = narrowed({ q: "market" }, { ...marketPage, total: 26, of: 649 });
  expect(screen.getByText("26 of 649")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Clear all" }));
  expect(onNarrow).toHaveBeenLastCalledWith(REGISTER_UNNARROWED);
  cleanup();

  // A sort alone, or a category alone, is also something set.
  narrowed({ sort: "amount", order: "asc" }, allAccountsPage);
  expect(screen.getByText("3,862 of 3,862")).toBeTruthy();
  cleanup();
  narrowed({ categories: [1] }, { ...allAccountsPage, total: 230 });
  expect(screen.getByText("230 of 3,862")).toBeTruthy();
  expect(screen.getByText("1 to 6 of 230")).toBeTruthy();
});
