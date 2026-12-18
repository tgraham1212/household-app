// Requirement 10.13: the accounts view lists every account by kind.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Account } from "../api/client";
import { formatMoney } from "../format/money";
import { accountMonths, accounts, accountWithoutBalance, holdings, transactionPage } from "../fixtures/sample";
import { AccountsScreen, type AccountsScreenProps } from "./AccountsScreen";

afterEach(cleanup);

function show(props: Partial<AccountsScreenProps>) {
  const handlers = { onChoose: vi.fn(), onOpenRegister: vi.fn(), onOpenHoldings: vi.fn(), onConnect: vi.fn() };
  render(<AccountsScreen accounts={accounts} chosenId={null} detail={null} months={null} {...handlers} {...props} />);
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
  expect(checking.textContent).toContain("$4,812.36");
  // Its 12-month line and its change, in whole percent: 398,000 to 481,236 is +20.9%.
  expect(checking.querySelector("svg")).not.toBeNull();
  expect(checking.textContent).toContain("+21%");
  const card = rowOf("Rewards Card");
  expect(card.textContent).toContain("Summit Card Services");
  // What a card owes is shown as the balance, not as a minus.
  expect(card.textContent).toContain("$1,284.19");
  expect(card.textContent).not.toContain("−$1,284.19");
  expect(card.textContent).toContain("−4%");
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

const usd = (minor: number) => ({ minor, currency: "USD" });

test("takes what is owed away in the net", () => {
  // 100.00 held, less 30.00 owed on a card.
  const held = { ...accounts[0], balance: usd(10000) };
  const owed = { ...accounts[3], balance: usd(3000) };
  show({ accounts: [held, owed] });
  expect(screen.getByText("Net of all accounts").parentElement?.textContent).toContain("$70.00");
  cleanup();

  // A loan is taken away too: 100.00 less 30.00 and 20.00.
  show({ accounts: [held, owed, { ...accounts[6], balance: usd(2000) }] });
  expect(screen.getByText("Net of all accounts").parentElement?.textContent).toContain("$50.00");
  cleanup();

  // More owed than held reads below 0: 100.00 less 30.00 and 200.00.
  show({ accounts: [held, owed, { ...accounts[6], balance: usd(20000) }] });
  expect(screen.getByText("Net of all accounts").parentElement?.textContent).toContain("−$130.00");
  cleanup();

  // The sample profile: 256,427.03 held, less 1,284.19 and 186,410.72 owed.
  show({});
  expect(screen.getByText("Net of all accounts").parentElement?.textContent).toContain("$68,732.12");
});

test("shows the chosen account's last 12 months", () => {
  const checking = accounts[0];
  const first = checking.months[0].balance.minor;
  const months = {
    account_id: 1,
    months: [
      { month: "2026-12", in: usd(285000), out: usd(-214448), balance: usd(5125453), so_far: true },
      { month: "2026-11", in: usd(570000), out: usd(-377043), balance: usd(5054901), so_far: false },
      ...accountMonths.months.slice(2),
    ],
  };
  const handlers = show({
    chosenId: 1,
    detail: { kind: "transactions", page: transactionPage },
    months,
  });

  // Its balance and the day it was read, and its change over the months as money.
  const facts = screen.getByRole("heading", { name: "Everyday Checking …4417" }).closest("section") as HTMLElement;
  expect(facts.textContent).toContain("$4,812.36");
  expect(facts.textContent).toContain("12 Dec 2026");
  const gained = checking.balance!.minor - first;
  expect(facts.textContent).toContain(`+$${Math.round(gained / 100).toLocaleString("en-US")}`);
  expect(facts.textContent).toContain(`from $${Math.round(first / 100).toLocaleString("en-US")}`);
  // The balance chart, above the months.
  expect(within(facts).getByRole("figure", { name: "Balance at each month end" })).toBeTruthy();

  const table = screen.getByRole("table", { name: "In and out by month" });
  const rows = within(table).getAllByRole("row");
  expect(rows.length).toBe(1 + 12);
  expect(within(rows[0]).getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual([
    "Month",
    "In",
    "Out",
    "Balance at end",
  ]);
  const cells = (row: HTMLElement) => Array.from(row.children).map((cell) => cell.textContent);
  expect(cells(rows[1])).toEqual(["Dec 2026 so far", "$2,850.00", "−$2,144.48", "$51,254.53"]);
  expect(cells(rows[2])[0]).toBe("Nov 2026");

  // 6 of its transactions, and the way into the Register.
  expect(screen.getByRole("heading", { name: "Latest transactions" })).toBeTruthy();
  expect(within(screen.getByRole("table", { name: "Latest transactions of Everyday Checking" })).getAllByRole("row").length).toBe(1 + 6);
  fireEvent.click(screen.getByRole("button", { name: "Open in Register" }));
  expect(handlers.onOpenRegister).toHaveBeenCalledWith(1);
});

test("writes the balance chart's latest figure without cents, and keeps them in the pointer box", () => {
  // Requirement 7.25: the end of the line has little room, so its figure is in whole dollars.
  const latest = { ...accounts[0].months[11], balance: { minor: 4485453, currency: "USD" } };
  const checking = { ...accounts[0], months: [...accounts[0].months.slice(0, 11), latest] };
  show({ accounts: [checking, ...accounts.slice(1)], chosenId: 1, detail: null, months: accountMonths });

  const chart = screen.getByRole("figure", { name: "Balance at each month end" });
  const texts = [...chart.querySelectorAll("text")].map((text) => text.textContent);
  expect(texts).toContain("$44,855");
  expect(texts).not.toContain("$44,854.53");

  // The box that follows the pointer, here reached by the keyboard, keeps the cents.
  fireEvent.focus(chart.querySelector("svg[tabindex]") as SVGElement);
  const box = document.querySelector(".recharts-tooltip-wrapper") as HTMLElement;
  expect(box.textContent).toContain(formatMoney(checking.months[0].balance.minor, "USD"));
  expect(box.textContent).toMatch(/\.\d\d/);
});

test("a card's months show what was owed, and an account with no transactions shows no in or out", () => {
  const card = accounts[3];
  show({
    chosenId: 4,
    detail: { kind: "transactions", page: transactionPage },
    months: {
      account_id: 4,
      months: [
        { month: "2026-12", in: usd(0), out: usd(-20000), balance: usd(128419), so_far: true },
        { month: "2026-11", in: usd(107616), out: usd(-116602), balance: usd(108419), so_far: false },
      ],
    },
  });
  const table = screen.getByRole("table", { name: "In and out by month" });
  const november = within(table).getAllByRole("row")[2];
  expect(november.textContent).toContain("$1,076.16");
  expect(november.textContent).toContain("−$1,166.02");
  expect(november.textContent).toContain("$1,084.19");
  expect(card.balance?.minor).toBe(128419);
  cleanup();

  show({
    chosenId: 5,
    detail: { kind: "holdings", account: holdings[0] },
    months: {
      account_id: 5,
      months: [{ month: "2026-12", in: null, out: null, balance: usd(14291844), so_far: true }],
    },
  });
  const row = within(screen.getByRole("table", { name: "In and out by month" })).getAllByRole("row")[1];
  expect(Array.from(row.children).map((cell) => cell.textContent)).toEqual(["Dec 2026 so far", "—", "—", "$142,918.44"]);
  expect(screen.getByRole("button", { name: "Open in Investments" })).toBeTruthy();
});