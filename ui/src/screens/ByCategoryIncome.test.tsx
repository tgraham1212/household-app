// Requirement 11.19: By category with Income chosen shows each source by month.

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { income } from "../fixtures/sample";
import { formatMoney, formatWholeUnits, MINUS } from "../format/money";
import { ByCategoryIncome } from "./ByCategoryIncome";

afterEach(cleanup);

/** A figure across the top: its label's value and note. */
function figure(label: string): string {
  return screen.getByText(label, { selector: "dt" }).nextElementSibling!.textContent!;
}

test("shows each income source by month", { timeout: 30000 }, () => {
  render(<ByCategoryIncome income={income} />);
  const usual = income.usual_month!.minor;
  const total = income.total.total;

  // Figures across the top.
  expect(figure("Income in December")).toBe(`${formatMoney(income.total.months[11].minor, "USD")}1 deposit so far`);
  expect(figure("Usual month")).toBe(`${formatMoney(usual, "USD")}over 11 months`);
  expect(figure("12 months")).toBe(`${formatMoney(total.minor, "USD")}2 sources`);

  // The chart: both sources by month, each named, and no spending.
  const chart = screen.getByRole("figure", { name: "Income" });
  expect(
    within(chart)
      .getAllByRole("listitem")
      .map((item) => item.textContent),
  ).toEqual(income.sources.map((source) => source.source));
  expect(screen.queryByText(/Groceries|Dining out|Mortgage/)).toBeNull();

  // Shares: each source's 12 months and share, and the whole.
  const shares = screen.getByRole("table", { name: /^Shares of income/ });
  expect(
    within(shares)
      .getAllByRole("rowheader")
      .map((cell) => cell.textContent),
  ).toEqual([...income.sources.map((source) => source.source), "Income"]);
  const pay = income.sources[0];
  const payRow = within(shares).getByRole("rowheader", { name: pay.source }).closest("tr") as HTMLElement;
  expect(
    within(payRow)
      .getAllByRole("cell")
      .map((cell) => cell.textContent),
  ).toEqual([formatMoney(pay.total.minor, "USD"), `${((pay.total.minor * 100) / total.minor).toFixed(1)}%`, ""]);

  // Each month against the usual month; the month under way is "so far" and not compared.
  const months = screen.getByRole("table", { name: /^Income by month/ });
  const lines = within(months).getAllByRole("row").slice(1);
  expect(lines).toHaveLength(12);
  const cells = (line: HTMLElement) =>
    within(line)
      .getAllByRole("cell")
      .map((cell) => cell.textContent);
  expect(within(lines[0]).getByRole("rowheader").textContent).toBe("Jan 2026");
  const gap = (minor: number) => {
    const away = Math.round((minor - usual) / 100);
    return away === 0 ? "0" : `${away > 0 ? "+" : MINUS}${formatWholeUnits(Math.abs(away) * 100, "USD")}`;
  };
  income.total.months.slice(0, 11).forEach((month, index) => {
    expect(cells(lines[index])).toEqual([formatWholeUnits(month.minor, "USD"), gap(month.minor)]);
  });
  expect(within(lines[11]).getByRole("rowheader").textContent).toBe("Dec so far");
  expect(cells(lines[11])).toEqual([formatWholeUnits(income.total.months[11].minor, "USD"), "so far"]);

  // Deposits of the 12 months, newest first.
  const deposits = screen.getByRole("table", { name: "Deposits of the last 12 months" });
  const rows = within(deposits).getAllByRole("row").slice(1);
  expect(rows).toHaveLength(income.deposits.length);
  expect(rows[0].textContent).toBe("1 Dec 2026Payroll, Ridgeline DesignEveryday Checking$2,940.00");
  expect(rows[1].textContent).toBe("30 Nov 2026InterestRainy Day Savings$10.50");
});

test("says so when there is no usual month", () => {
  render(<ByCategoryIncome income={{ ...income, usual_month: null, usual_rests_on: 0 }} />);
  expect(figure("Usual month")).toBe("not yetno whole month of history yet");
  const months = screen.getByRole("table", { name: /^Income by month/ });
  expect(within(months).queryByRole("columnheader", { name: "Against usual" })).toBeNull();
});
