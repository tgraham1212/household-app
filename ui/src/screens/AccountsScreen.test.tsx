// Requirement 10.13: the accounts view lists every account by kind.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Account } from "../api/client";
import { accounts, accountWithoutBalance, holdings, transactionPage } from "../fixtures/sample";
import { AccountsScreen, type AccountsScreenProps } from "./AccountsScreen";

afterEach(cleanup);

function show(props: Partial<AccountsScreenProps>) {
  const handlers = { onChoose: vi.fn(), onOpenRegister: vi.fn(), onOpenHoldings: vi.fn(), onConnect: vi.fn() };
  render(<AccountsScreen accounts={accounts} chosenId={null} detail={null} {...handlers} {...props} />);
  return handlers;
}

function rowOf(name: string): HTMLElement {
  return screen.getByRole("button", { name: new RegExp(`^${name}`) }).closest("tr") as HTMLElement;
}

test("lists every account by kind with its latest balance and date", () => {
  // 1 checking account, 1 credit card and 2 investment accounts.
  const four: Account[] = [accounts[0], accounts[3], accounts[4], accounts[5]];
  show({ accounts: four });

  const groups = screen.getAllByRole("region").map((group) => group.getAttribute("aria-label")).filter(Boolean);
  expect(groups).toEqual(["Checking", "Credit cards", "Investments"]);
  expect(within(screen.getByRole("region", { name: "Investments" })).getAllByRole("row").length).toBe(1 + 2 + 1);

  const checking = rowOf("Everyday Checking");
  expect(checking.textContent).toContain("Lakeshore Bank");
  expect(checking.textContent).toContain("12 Dec");
  expect(checking.textContent).toContain("$4,812.36");
  const card = rowOf("Rewards Card");
  expect(card.textContent).toContain("Summit Card Services");
  expect(card.textContent).toContain("9 Dec");
  expect(card.textContent).toContain("−$1,284.19");
  expect(screen.getByText("Total investments").closest("tr")?.textContent).toContain("$231,224.59");
});

test("says there are no accounts yet and points to the connections", () => {
  const { onConnect } = show({ accounts: [] });

  expect(screen.getByText("No accounts yet.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Connect an institution in Settings" }));
  expect(onConnect).toHaveBeenCalledTimes(1);
});

test("a balance the institution did not give is shown as not given, and leaves the net out", () => {
  show({ accounts: [...accounts, accountWithoutBalance] });

  expect(rowOf("Health Savings").textContent).toContain("not given");
  expect(screen.queryByText("Net of all accounts")).toBeNull();
});

test("the chosen account shows its latest transactions, and an investment account its positions", () => {
  const handlers = show({ chosenId: 1, detail: { kind: "transactions", page: transactionPage } });

  expect(screen.getByRole("heading", { name: "Everyday Checking …4417" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Latest transactions" })).toBeTruthy();
  expect(screen.getByText("Payroll, Ridgeline Design")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Open in Register" }));
  expect(handlers.onOpenRegister).toHaveBeenCalledWith(1);
  fireEvent.click(screen.getByRole("button", { name: /^Rewards Card/ }));
  expect(handlers.onChoose).toHaveBeenCalledWith(4);
  cleanup();

  show({ chosenId: 5, detail: { kind: "holdings", account: holdings[0] } });
  expect(screen.getByRole("heading", { name: "Holdings" })).toBeTruthy();
  expect(screen.getByText("Northfield Total Stock Index")).toBeTruthy();
});

// Placeholders for tests that the fuller-views change's requirements name; the build writes them.
test.todo("takes what is owed away in the net");
test.todo("shows the chosen account's last 12 months");
