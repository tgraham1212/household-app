// Requirement 11.17: By category shows one group or category over time.

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { Amount, ByCategory, Transaction } from "../api/client";
import { cashFlowMonths, categoryRef } from "../fixtures/sample";
import { formatWholeUnits } from "../format/money";
import { ByCategoryScreen } from "./ByCategoryScreen";

afterEach(cleanup);

const usd = (minor: number): Amount => ({ minor, currency: "USD" });
const row = (values: number[]) => ({ months: values.map(usd), total: usd(values.reduce((a, b) => a + b, 0)) });
const whole = (amounts: Amount[]) => amounts.map((amount) => formatWholeUnits(amount.minor, amount.currency));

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

test("shows one group's or category's months and transactions", () => {
  // A category is chosen: its 12 months with its usual month, and its transactions newest first.
  const { rerender } = render(<ByCategoryScreen data={diningOut} show="table" />);
  const months = screen.getByRole("table", { name: /^Dining out by month/ });
  const headings = within(months)
    .getAllByRole("columnheader")
    .map((heading) => heading.textContent);
  expect(headings.slice(-3)).toEqual(["Dec so far", "Usual", "12 months"]);
  expect(cellsOf(months, "Dining out")).toEqual([...whole(diningOut.spent.months), "228", whole([diningOut.spent.total])[0]]);
  expect(screen.getByText("Usual month")).toBeTruthy();
  expect(transactionDates()).toEqual(["11 Dec 2026", "3 Dec 2026", "26 Nov 2026"]);

  // As charts, the months stand against the usual month's line.
  rerender(<ByCategoryScreen data={diningOut} show="charts" />);
  expect(screen.getByRole("figure", { name: "Dining out" })).toBeTruthy();
  expect(screen.queryByRole("table", { name: /^Dining out by month/ })).toBeNull();

  // A group is chosen: its months split into its 3 categories, and the transactions of all 3.
  rerender(<ByCategoryScreen data={food} show="table" />);
  const split = screen.getByRole("table", { name: /^Food by month/ });
  const names = within(split)
    .getAllByRole("rowheader")
    .map((cell) => cell.textContent);
  expect(names).toEqual(["Groceries", "Dining out", "Fast food & coffee", "Food"]);
  for (const category of food.categories) {
    expect(cellsOf(split, category.name).slice(0, 12)).toEqual(whole(category.months));
  }
  expect(cellsOf(split, "Food").slice(0, 12)).toEqual(whole(food.spent.months));
  // Each category's share of the group.
  const groceryShare = (groceries.reduce((a, b) => a + b, 0) / food.spent.total.minor) * 100;
  expect(cellsOf(split, "Groceries").at(-1)).toBe(`${groceryShare.toFixed(1)}%`);
  const shown = within(screen.getByRole("table", { name: /^Transactions of/ }))
    .getAllByRole("row")
    .slice(1)
    .map((line) => within(line).getAllByRole("cell").map((cell) => cell.textContent));
  expect(shown.map((cells) => cells[1])).toEqual(["Groceries", "Dining out", "Fast food & coffee"]);

  rerender(<ByCategoryScreen data={food} show="charts" />);
  const chart = screen.getByRole("figure", { name: "Food" });
  expect(
    within(chart)
      .getAllByRole("listitem")
      .map((item) => item.textContent),
  ).toEqual(["Groceries", "Dining out", "Fast food & coffee"]);
  expect(screen.getByRole("table", { name: /^Shares of Food/ })).toBeTruthy();
});
