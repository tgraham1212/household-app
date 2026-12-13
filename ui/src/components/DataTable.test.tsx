// Requirement 7.9: a total row is set apart by a double rule.

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { categories, CURRENCY, latest } from "../fixtures/sample";
import { DataTable, type Column } from "./DataTable";
import { Money } from "./Money";

afterEach(cleanup);

// The table's stylesheet as written, to check where the double rule is drawn.
const sheet = readFileSync(join(import.meta.dirname, "DataTable.module.css"), "utf8");

interface Line {
  name: string;
  amount: number;
}

const lines: Line[] = categories.map((name) => ({ name, amount: latest(name) }));
const sum = lines.reduce((running, line) => running + line.amount, 0);

const columns: Column<Line>[] = [
  { id: "name", header: "Category", rowHeader: true, cell: (line) => line.name },
  {
    id: "amount",
    header: "November",
    align: "right",
    cell: (line) => <Money minor={line.amount} currency={CURRENCY} />,
  },
];

const table = (extra: { total?: boolean; selectedKey?: string } = {}) => (
  <DataTable
    caption="Spending by category"
    columns={columns}
    rows={lines}
    rowKey={(line) => line.name}
    selectedKey={extra.selectedKey}
    total={extra.total ? { name: "Total", amount: <Money minor={sum} currency={CURRENCY} /> } : undefined}
  />
);

test("the total row is set apart as a total", () => {
  // The double rule is drawn on the row marked as the total, and nowhere else.
  const doubleRules = sheet.split("}").filter((rule) => rule.includes("double"));
  expect(doubleRules).toHaveLength(1);
  expect(doubleRules[0]).toContain("[data-total]");
  expect(doubleRules[0]).toMatch(/border-bottom:\s*3px double/);

  // A table of 7 category rows and 1 total row: the total is the last row.
  const { container, unmount } = render(table({ total: true }));
  const rows = screen.getAllByRole("row");
  expect(rows).toHaveLength(1 + 7 + 1); // headings, categories, total
  const marked = container.querySelectorAll("[data-total]");
  expect(marked).toHaveLength(1);
  expect(marked[0]).toBe(rows[rows.length - 1]);
  expect(within(rows[rows.length - 1]).getByText("Total")).toBeTruthy();
  expect(within(rows[rows.length - 1]).getByText("$3,412.00")).toBeTruthy();
  unmount();

  // A table without a total: no row carries the mark.
  const plain = render(table());
  expect(screen.getAllByRole("row")).toHaveLength(1 + 7);
  expect(plain.container.querySelectorAll("[data-total]")).toHaveLength(0);
});

test("a table is named, and its headings label its columns and rows", () => {
  render(table({ total: true }));

  const named = screen.getByRole("table", { name: "Spending by category" });
  expect(within(named).getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual([
    "Category",
    "November",
  ]);
  expect(within(named).getAllByRole("rowheader").map((cell) => cell.textContent)).toEqual([
    ...categories,
    "Total",
  ]);
});

test("figure columns are set to the right", () => {
  render(table());

  const groceries = screen.getByRole("row", { name: /Groceries/ });
  const [amount] = within(groceries).getAllByRole("cell");
  expect(amount.getAttribute("data-align")).toBe("right");
  expect(within(groceries).getByRole("rowheader").getAttribute("data-align")).toBe("left");
});

test("only the selected row is marked", () => {
  render(table({ selectedKey: "Dining" }));

  const current = screen.getAllByRole("row").filter((row) => row.getAttribute("aria-current") === "true");
  expect(current).toHaveLength(1);
  expect(within(current[0]).getByText("Dining")).toBeTruthy();
});

test("can leave its headings undrawn while screen readers still have them", () => {
  render(
    <DataTable
      caption="Savings"
      columns={[{ id: "name", header: "Account", rowHeader: true, cell: (row: { name: string }) => row.name }]}
      rows={[{ name: "Rainy Day Savings" }]}
      rowKey={(row) => row.name}
      showHeadings={false}
    />,
  );

  const heading = screen.getByRole("columnheader", { name: "Account" });
  expect(heading.closest("thead")?.className).not.toBe("");
});
