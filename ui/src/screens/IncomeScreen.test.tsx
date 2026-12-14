// Requirement 11.19: income from each source by month, with totals and the latest deposits.

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { income } from "../fixtures/sample";
import { IncomeScreen } from "./IncomeScreen";

afterEach(cleanup);

test("shows each source by month", () => {
  // Paychecks and interest, the two sources of the sample.
  const { rerender } = render(<IncomeScreen income={income} show="table" />);

  const months = screen.getByRole("table", { name: "Income by source and month" });
  expect(within(months).getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual([
    "Source",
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
    "Dec",
    "12 months",
  ]);
  const rows = within(months).getAllByRole("row");
  // Headings, the two sources, and all income.
  expect(rows).toHaveLength(4);
  expect(within(rows[1]).getByRole("rowheader").textContent).toBe("Payroll, Ridgeline Design");
  expect(within(rows[1]).getAllByRole("cell").map((cell) => cell.textContent)).toEqual([
    ...Array(11).fill("5,880"),
    "2,940",
    "67,620",
  ]);
  expect(within(rows[2]).getByRole("rowheader").textContent).toBe("Interest");
  expect(within(rows[3]).getByRole("rowheader").textContent).toBe("All income");
  expect(within(rows[3]).getAllByRole("cell").at(-1)?.textContent).toBe("67,727");

  // Each source's 12-month total, and nothing that is spending.
  const sources = screen.getByRole("table", { name: "Income by source over the last 12 months" });
  expect(within(sources).getAllByRole("rowheader").map((cell) => cell.textContent)).toEqual([
    "Payroll, Ridgeline Design",
    "Interest",
    "All income",
  ]);
  expect(screen.queryByText(/Groceries|Dining out|Mortgage/)).toBeNull();

  // The deposits of the latest month.
  const deposits = screen.getByRole("table", { name: "Deposits in December" });
  expect(within(deposits).getAllByRole("row")[1].textContent).toBe(
    "1 Dec 2026Payroll, Ridgeline DesignEveryday Checking$2,940.00",
  );

  // As charts, the months become one stacked chart.
  rerender(<IncomeScreen income={income} show="charts" />);
  expect(screen.queryByRole("table", { name: "Income by source and month" })).toBeNull();
  expect(screen.getByRole("figure", { name: "Income by source and month" })).toBeTruthy();
});
