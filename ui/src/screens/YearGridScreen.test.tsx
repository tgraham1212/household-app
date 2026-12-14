// Requirement 11.15: the year grid shows spending by group and month.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { Amount } from "../api/client";
import { yearGrid } from "../fixtures/sample";
import { formatWholeUnits } from "../format/money";
import { YearGridScreen } from "./YearGridScreen";

afterEach(cleanup);

const whole = (amounts: Amount[]) => amounts.map((amount) => formatWholeUnits(amount.minor, amount.currency));

/** The 12 month cells of the row headed `name`. */
function monthsOf(table: HTMLElement, name: string): string[] {
  const row = within(table).getByRole("rowheader", { name }).closest("tr") as HTMLElement;
  return within(row)
    .getAllByRole("cell")
    .slice(0, 12)
    .map((cell) => cell.textContent ?? "");
}

test("shows each group in each of 12 months", () => {
  const { rerender } = render(<YearGridScreen grid={yearGrid} show="table" />);

  // As a table: a row for each spending group and a total row, 12 months each,
  // the current month marked "so far".
  const table = screen.getByRole("table");
  const headings = within(table)
    .getAllByRole("columnheader")
    .map((heading) => heading.textContent);
  expect(headings).toEqual([
    "Group",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec so far",
    "Usual",
    "12 months",
  ]);
  const names = within(table)
    .getAllByRole("rowheader")
    .map((cell) => cell.textContent);
  expect(names).toEqual([...yearGrid.groups.map((group) => group.name), "To sort", "All spending"]);
  expect(yearGrid.groups).toHaveLength(14);
  for (const group of yearGrid.groups) {
    expect(monthsOf(table, group.name)).toEqual(whole(group.months));
  }
  expect(monthsOf(table, "All spending")).toEqual(whole(yearGrid.total.months));

  // Food opened: its three categories appear beneath it and add up to its row.
  const food = yearGrid.groups.find((group) => group.name === "Food")!;
  expect(within(table).queryByRole("rowheader", { name: "Groceries" })).toBeNull();
  const opener = within(table).getByRole("button", { name: "Food" });
  expect(opener.getAttribute("aria-expanded")).toBe("false");
  fireEvent.click(opener);
  expect(opener.getAttribute("aria-expanded")).toBe("true");
  const after = within(table)
    .getAllByRole("rowheader")
    .map((cell) => cell.textContent);
  const at = after.indexOf("Food");
  expect(after.slice(at + 1, at + 4)).toEqual(["Groceries", "Dining out", "Fast food & coffee"]);
  for (const category of food.categories) {
    expect(monthsOf(table, category.name)).toEqual(whole(category.months));
  }
  food.months.forEach((month, index) => {
    expect(food.categories.reduce((sum, category) => sum + category.months[index].minor, 0)).toBe(month.minor);
  });
  fireEvent.click(opener);
  expect(within(table).queryByRole("rowheader", { name: "Groceries" })).toBeNull();

  // As charts: the groups stacked by month, every group named.
  rerender(<YearGridScreen grid={yearGrid} show="charts" />);
  expect(screen.queryByRole("table")).toBeNull();
  const chart = screen.getByRole("figure", { name: "Spending by group" });
  const legend = within(chart)
    .getAllByRole("listitem")
    .map((item) => item.textContent);
  expect(legend).toEqual([...yearGrid.groups.slice(0, 7).map((group) => group.name), "Other"]);
  expect(screen.getByText(`Other: ${yearGrid.groups.slice(7).map((group) => group.name).join(", ")}`)).toBeTruthy();
});
