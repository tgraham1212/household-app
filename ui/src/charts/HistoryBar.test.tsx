// The history bars (requirement 10.25): each account's months from Plaid and from imports on one
// month scale, named in a legend, with a pointer note on each part and the same figures as a table.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { history } from "../fixtures/history";
import { HistoryBar, monthLabels, share } from "./HistoryBar";

afterEach(cleanup);

const rows = history.accounts.map((account) => ({
  key: String(account.id),
  name: `${account.name} ...${account.mask}`,
  plaidFrom: account.plaid_from,
  plaidTo: account.plaid_to,
  imports: account.imports,
}));

const bar = () => (
  <HistoryBar title="History by account" fromMonth={history.from_month} toMonth={history.to_month} rows={rows} />
);

test("the legend names both sources and the axis labels a month every 6 months", () => {
  render(bar());
  const chart = screen.getByRole("figure", { name: "History by account" });
  expect(within(chart).getAllByRole("listitem").map((item) => item.textContent)).toEqual(["From Plaid", "Imported"]);
  expect(monthLabels("2024-06", "2026-12")).toEqual([
    { month: 0, text: "Jun 24" },
    { month: 6, text: "Dec 24" },
    { month: 12, text: "Jun 25" },
    { month: 18, text: "Dec 25" },
    { month: 24, text: "Jun 26" },
    { month: 30, text: "Dec 26" },
  ]);
  expect(within(chart).getByText("Dec 25")).toBeTruthy();
});

test("every part has a pointer note with its days and, for an import, its count", () => {
  render(bar());
  const parts = Array.from(document.querySelectorAll("rect[data-source]"));
  // Four accounts from Plaid and one import.
  expect(parts.filter((part) => part.getAttribute("data-source") === "plaid")).toHaveLength(4);
  const imported = parts.filter((part) => part.getAttribute("data-source") === "imported");
  expect(imported).toHaveLength(1);
  expect(imported[0].querySelector("title")?.textContent).toBe(
    "Imported: 18 Dec 2024 to 15 Oct 2026, 1,284 transactions",
  );
  const first = parts[0].querySelector("title")?.textContent;
  expect(first).toBe("From Plaid: 17 Dec 2024 to 13 Dec 2026");
});

test("the imported part sits before Plaid's part on one shared scale", () => {
  render(bar());
  const rewards = Array.from(document.querySelectorAll('g[data-row="3"] rect[data-source]'));
  const [plaid, imported] = [
    rewards.find((part) => part.getAttribute("data-source") === "plaid")!,
    rewards.find((part) => part.getAttribute("data-source") === "imported")!,
  ];
  const left = (part: Element) => parseFloat(part.getAttribute("x") ?? "");
  expect(left(imported)).toBeLessThan(left(plaid));
  // The scale is June 2024 to December 2026: 31 months, so mid-December 2024 is about 6 months in.
  expect(share("2024-06", "2026-12", "2024-12-17")).toBeCloseTo(6.5 / 31, 2);
  // A 2px surface-coloured edge separates neighbouring parts.
  expect(imported.getAttribute("stroke-width")).toBe("2");
});

test("the table view gives the same figures", () => {
  render(bar());
  fireEvent.click(screen.getByRole("button", { name: "Show as a table" }));
  const table = screen.getByRole("table", { name: "History by account" });
  const cells = within(table).getAllByRole("row").map((row) => Array.from(row.children).map((cell) => cell.textContent));
  expect(cells[0]).toEqual(["Account", "Source", "From", "To", "Transactions"]);
  expect(cells).toContainEqual(["Rewards Card ...7702", "Imported", "18 Dec 2024", "15 Oct 2026", "1,284"]);
  expect(cells).toContainEqual(["Rewards Card ...7702", "From Plaid", "16 Oct 2026", "12 Dec 2026", ""]);
  fireEvent.click(screen.getByRole("button", { name: "Show as a chart" }));
  expect(screen.queryByRole("table")).toBeNull();
});
