// Requirement 14.18: Projections, Long term shows where net worth is heading.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { longTerm, longTermHeld } from "../fixtures/projections";
import { LongTermScreen } from "./LongTermScreen";

afterEach(cleanup);

const MONEY = /^\$[\d.,]+[kM]$/;

/** The figure of the top row with this label: its value and its note. */
function figure(label: string) {
  const term = screen.getByText(label, { selector: "dt" });
  const body = term.nextElementSibling as HTMLElement;
  return { value: body.children[0].textContent, note: body.children[1]?.textContent ?? "" };
}

test("shows net worth ahead with its range, each part and the table", () => {
  render(<LongTermScreen longTerm={longTerm} />);

  // The view opens on 20 years.
  expect(screen.getByRole("button", { name: "20 years" }).getAttribute("aria-pressed")).toBe("true");

  // The figures: today, then 5, 10 and 20 years each with its range, and the mortgage.
  expect(figure("Net worth today").value).toBe("$520k");
  for (const label of ["In 5 years", "In 10 years", "In 20 years"]) {
    expect(figure(label).value).toMatch(MONEY);
    expect(figure(label).note).toMatch(/^\$[\d.,]+[kM] to \$[\d.,]+[kM]$/);
  }
  expect(figure("Mortgage paid off")).toEqual({ value: "2041", note: "on its schedule" });

  // Net worth as a line with low and high lines, each series named in words.
  const net = screen.getByRole("figure", { name: "Net worth over 20 years" });
  expect(within(net).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "Expected",
    "Low and high",
    "Range",
  ]);

  // Each part on its own chart.
  for (const name of ["Cash", "Investments", "Retirement", "Homes", "Loans"]) {
    expect(screen.getByRole("figure", { name: `${name} over 20 years` })).toBeTruthy();
  }

  // The table of the parts: today and 5, 10 and 20 years, with net worth under it.
  const table = within(screen.getByRole("region", { name: "By part" })).getByRole("table");
  expect(within(table).getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual([
    "Part",
    "Today",
    "In 5 years",
    "In 10 years",
    "In 20 years",
  ]);
  const rows = within(table).getAllByRole("row").slice(1);
  expect(rows.map((row) => within(row).getByRole("rowheader").textContent)).toEqual([
    "Cash",
    "Investments",
    "Retirement",
    "Homes",
    "Loans",
    "Net worth",
  ]);
  // Today's dollars sit under each figure ahead.
  const investments = within(table).getByRole("row", { name: /^Investments/ });
  expect(within(investments).getAllByRole("cell")[3].textContent).toMatch(/\$[\d.,]+[kM]\$[\d.,]+[kM]/);
});

test("a shorter horizon draws the charts to 5 years ahead", () => {
  render(<LongTermScreen longTerm={longTerm} />);
  fireEvent.click(screen.getByRole("button", { name: "5 years" }));

  expect(screen.getByRole("button", { name: "5 years" }).getAttribute("aria-pressed")).toBe("true");
  expect(screen.getByRole("figure", { name: "Net worth over 5 years" })).toBeTruthy();
  expect(screen.getByRole("figure", { name: "Cash over 5 years" })).toBeTruthy();
  expect(screen.queryByRole("figure", { name: "Net worth over 20 years" })).toBeNull();
  // The figures and the table keep their fixed columns.
  expect(figure("In 20 years").value).toMatch(MONEY);
});

test("says once that investments and retirement are before tax", () => {
  render(<LongTermScreen longTerm={longTerm} />);
  const said = screen.getAllByText(/before tax/i);
  expect(said).toHaveLength(1);
  expect(said[0].closest("section")).toBe(screen.getByRole("region", { name: "Each part" }));
});

test("the assumptions used are one line with a way to change them", () => {
  const open = vi.fn();
  render(<LongTermScreen longTerm={longTerm} onOpenAssumptions={open} />);
  const panel = screen.getByRole("region", { name: "Assumptions" });
  expect(panel.textContent).toContain("4.5% low, 7.5% expected, 9.5% high");
  expect(panel.textContent).toContain("rises 3.5% a year");
  expect(panel.textContent).toContain("Inflation 2.5%");
  expect(panel.textContent).toContain("stays in cash");
  fireEvent.click(within(panel).getByRole("button", { name: /Settings/ }));
  expect(open).toHaveBeenCalledTimes(1);
});

test("names parts held level and cash falling below zero", () => {
  render(<LongTermScreen longTerm={longTermHeld} />);
  expect(figure("Cash below zero")).toEqual({ value: "2040", note: "in 14 years" });
  const held = screen.getByRole("list", { name: "Held at today's value" });
  expect(within(held).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "Lake Cabin is held at today's value: it has no growth figures.",
    "Car Loan is held at today's balance: it has no payment schedule.",
  ]);
  expect(screen.getByText("Home values: Zillow")).toBeTruthy();
});

test("a profile with nothing to project says so", () => {
  render(<LongTermScreen longTerm={{ ...longTerm, points: [] }} />);
  expect(screen.getByText("Nothing to project yet.")).toBeTruthy();
});
