// Requirement 11.17: By category shows one group or category over time.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { Amount, ByCategory, Transaction } from "../api/client";
import { cashFlowMonths, categoryChoices, categoryRef } from "../fixtures/sample";
import { formatMoney, formatWholeUnits, MINUS } from "../format/money";
import { ByCategoryChoice, type ByCategoryPick, ByCategoryScreen } from "./ByCategoryScreen";

afterEach(cleanup);

const usd = (minor: number): Amount => ({ minor, currency: "USD" });
const row = (values: number[]) => ({ months: values.map(usd), total: usd(values.reduce((a, b) => a + b, 0)) });

const bought = (id: number, on: string, vendor: string, category: string, minor: number): Transaction => ({
  id,
  account_id: 4,
  posted_on: on,
  description: vendor,
  merchant: null,
  vendor,
  bank_label: null,
  category: categoryRef(category),
  category_from: "bank",
  repeats: null,
  pending: false,
  amount: usd(-minor),
});

const dining = [23100, 19800, 25400, 21000, 24600, 22800, 30100, 20500, 21900, 23300, 22200, 8900];
const groceries = [61000, 58800, 63400, 60200, 59100, 64800, 62300, 60900, 61700, 59500, 63100, 24100];
const fastFood = [5200, 6100, 4800, 5900, 6300, 5000, 5600, 6200, 4900, 5300, 5800, 1900];

const diningOut: ByCategory = {
  name: "Dining out",
  group_id: 3,
  category_id: categoryRef("Dining out").id,
  counts_as: "spending",
  months: cashFlowMonths,
  spent: row(dining),
  usual: usd(22800),
  usual_rests_on: 11,
  categories: [],
  transactions: [
    bought(31, "2026-12-11", "Noodle Garden", "Dining out", 2910),
    bought(27, "2026-12-03", "Harbor Grill", "Dining out", 5980),
    bought(12, "2026-11-26", "Taqueria Sol", "Dining out", 3565),
  ],
};

const food: ByCategory = {
  name: "Food",
  group_id: 3,
  category_id: null,
  counts_as: "spending",
  months: cashFlowMonths,
  spent: row(dining.map((value, month) => value + groceries[month] + fastFood[month])),
  usual: usd(90000),
  usual_rests_on: 11,
  categories: [
    { id: categoryRef("Groceries").id, name: "Groceries", ...row(groceries) },
    { id: categoryRef("Dining out").id, name: "Dining out", ...row(dining) },
    { id: categoryRef("Fast food & coffee").id, name: "Fast food & coffee", ...row(fastFood) },
  ],
  transactions: [
    bought(32, "2026-12-12", "Saturday Market", "Groceries", 4833),
    bought(31, "2026-12-11", "Noodle Garden", "Dining out", 2910),
    bought(29, "2026-12-08", "Corner Coffee", "Fast food & coffee", 640),
  ],
};

function cellsOf(table: HTMLElement, name: string): string[] {
  const line = within(table).getByRole("rowheader", { name }).closest("tr") as HTMLElement;
  return within(line)
    .getAllByRole("cell")
    .map((cell) => cell.textContent ?? "");
}

function transactionDates(): string[] {
  const table = screen.getByRole("table", { name: /^Transactions of/ });
  return within(table)
    .getAllByRole("row")
    .slice(1)
    .map((line) => within(line).getAllByRole("cell")[0].textContent ?? "");
}

/** Each month against the usual, as the table shows it: 11 whole months and the one so far. */
function expectedEachMonth(spent: Amount[], usual: Amount): string[][] {
  return spent.map((amount, index) => {
    if (index === spent.length - 1) return [formatWholeUnits(amount.minor, "USD"), "so far"];
    const away = Math.round((amount.minor - usual.minor) / 100);
    return [formatWholeUnits(amount.minor, "USD"), away === 0 ? "0" : `${away > 0 ? "+" : MINUS}${formatWholeUnits(Math.abs(away) * 100, "USD")}`];
  });
}

test("shows one group's or category's months and transactions", { timeout: 30000 }, () => {
  // A category is chosen: its 12 months against its usual month, and its transactions newest first.
  const { rerender } = render(<ByCategoryScreen data={diningOut} />);
  expect(screen.getByText("Usual month", { selector: "dt" })).toBeTruthy();
  expect(screen.getByRole("figure", { name: "Dining out" })).toBeTruthy();
  const months = screen.getByRole("table", { name: /^Dining out by month/ });
  const lines = within(months).getAllByRole("row").slice(1);
  expect(lines.map((line) => within(line).getAllByRole("cell").map((cell) => cell.textContent))).toEqual(
    expectedEachMonth(diningOut.spent.months, diningOut.usual!),
  );
  expect(within(lines[11]).getByRole("rowheader").textContent).toBe("Dec so far");
  // A category has no shares: it is the whole.
  expect(screen.queryByRole("table", { name: /^Shares of/ })).toBeNull();
  expect(transactionDates()).toEqual(["11 Dec 2026", "3 Dec 2026", "26 Nov 2026"]);

  // A group is chosen: its categories stacked by month, their shares, each month against the usual,
  // and the transactions of all 3.
  rerender(<ByCategoryScreen data={food} />);
  const chart = screen.getByRole("figure", { name: "Food" });
  expect(
    within(chart)
      .getAllByRole("listitem")
      .map((item) => item.textContent),
  ).toEqual(["Groceries", "Dining out", "Fast food & coffee"]);
  const shares = screen.getByRole("table", { name: /^Shares of Food/ });
  expect(
    within(shares)
      .getAllByRole("rowheader")
      .map((cell) => cell.textContent),
  ).toEqual(["Groceries", "Dining out", "Fast food & coffee", "Food"]);
  const groceryShare = (groceries.reduce((a, b) => a + b, 0) / food.spent.total.minor) * 100;
  expect(cellsOf(shares, "Groceries").slice(0, 2)).toEqual([
    formatMoney(groceries.reduce((a, b) => a + b, 0), "USD"),
    `${groceryShare.toFixed(1)}%`,
  ]);
  const eachMonth = screen.getByRole("table", { name: /^Food by month/ });
  expect(
    within(eachMonth)
      .getAllByRole("row")
      .slice(1)
      .map((line) => within(line).getAllByRole("cell").map((cell) => cell.textContent)),
  ).toEqual(expectedEachMonth(food.spent.months, food.usual!));
  const shown = within(screen.getByRole("table", { name: /^Transactions of/ }))
    .getAllByRole("row")
    .slice(1)
    .map((line) => within(line).getAllByRole("cell").map((cell) => cell.textContent));
  expect(shown.map((cells) => cells[1])).toEqual(["Groceries", "Dining out", "Fast food & coffee"]);
});

test("the header choice offers Income first, above the spending groups", () => {
  const picked: ByCategoryPick[] = [];
  const groups = categoryChoices.groups;
  const { rerender } = render(<ByCategoryChoice groups={groups} value={{ kind: "group", id: 3 }} onChange={(pick) => picked.push(pick)} />);
  const choice = screen.getByRole("combobox", { name: "Group or category" }) as HTMLSelectElement;
  expect(choice.options[0].textContent).toBe("Income");
  // The first spending group follows, and no other income group is offered beside it.
  expect(choice.querySelector("optgroup")?.getAttribute("label")).toBe(groups.find((group) => group.counts_as === "spending")!.name);
  expect(within(choice).queryByRole("group", { name: "Income" })).toBeNull();

  fireEvent.change(choice, { target: { value: "leading" } });
  expect(picked).toEqual([{ kind: "income" }]);

  rerender(<ByCategoryChoice groups={groups} value={{ kind: "income" }} onChange={() => {}} />);
  expect((screen.getByRole("combobox", { name: "Group or category" }) as HTMLSelectElement).value).toBe("leading");
});
