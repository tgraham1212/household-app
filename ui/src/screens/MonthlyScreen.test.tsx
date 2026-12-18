// Requirement 14.10: Projections › Monthly shows a usual month, the cushion, cash ahead and
// the one-time costs.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { monthly, monthlyAddedLoan, monthlyNoHistory, monthlyThreeMonths } from "../fixtures/projections";
import { MonthlyScreen } from "./MonthlyScreen";

afterEach(cleanup);

/** Each figure's label with what is written under it. */
const figures = () =>
  Object.fromEntries(screen.getAllByRole("term").map((term) => [term.textContent, term.nextElementSibling?.textContent]));

const panel = (name: string) => screen.getByRole("region", { name });

/** The names in a chart's legend. */
const legend = (chart: HTMLElement) => within(chart).getAllByRole("listitem").map((item) => item.textContent);

test("shows the usual month, the cushion, cash ahead and one-time costs", () => {
  // The view is opened: the five figures, each part of the screen, and the cushion's words.
  render(<MonthlyScreen monthly={monthly} />);
  expect(figures()).toEqual({
    "Income, a usual month": "$6,240recurring money in",
    Spending: "$4,531$3,350 essential",
    "Left over": "$1,70927.4% of income",
    "One-time, set aside": "$490a month, 12-month average",
    Cushion: "7.2 monthsof essential spending",
  });
  expect(screen.getAllByRole("heading", { level: 2 }).map((heading) => heading.textContent)).toEqual([
    "Each month",
    "A usual month",
    "Cash, the next 12 months",
    "Cushion",
    "One-time costs",
  ]);

  // Each month by kind, with income, 12 months and 6 ahead.
  const eachMonth = within(panel("Each month"));
  expect(eachMonth.getByText("12 months and 6 ahead")).toBeTruthy();
  expect(legend(eachMonth.getByRole("figure", { name: "Spending by kind in each month, against income" }))).toEqual([
    "Scheduled bills",
    "Everyday",
    "One-time",
    "Income",
  ]);

  // The steps of a usual month, split into Essential and Discretionary.
  const steps = within(panel("A usual month")).getByRole("figure", { name: "A usual month, from income to what is left" });
  expect(steps.textContent).toContain("Essentials covered");
  expect(steps.textContent).toContain("Moved to investments");
  expect(steps.textContent).toContain("+$709");

  // Cash for the next 12 months, with the line at 3 months of essentials, the months with
  // bills beyond the usual marked by one key, and no bill named on the chart (14.21).
  const cash = within(panel("Cash, the next 12 months"));
  expect(cash.getByText("from $24,120 today")).toBeTruthy();
  const cashChart = cash.getByRole("figure", { name: "Cash over the next 12 months" });
  expect(cashChart.textContent).toContain("3 months of essentials");
  for (const bill of ["Home insurance", "Property taxes", "Auto insurance"]) expect(cashChart.textContent).not.toContain(bill);
  expect(cash.getByText("A month with bills beyond the usual, sized by their total")).toBeTruthy();

  // The cushion against the usual 3 to 6 months.
  const cushion = within(panel("Cushion"));
  expect(cushion.getByText("7.2 months")).toBeTruthy();
  expect(
    cushion.getByRole("figure", { name: "Cash covers 7.2 months of essential spending; the usual range is 3 to 6" })
      .textContent,
  ).toContain("usual 3 to 6 months");
});

test("a cushion far past the usual range still shows on the bar", () => {
  const long = { ...monthly, cushion: { ...monthly.cushion, months: 24.1 } };
  render(<MonthlyScreen monthly={long} />);
  const bar = within(panel("Cushion")).getByRole("figure", {
    name: "Cash covers 24.1 months of essential spending; the usual range is 3 to 6",
  });
  // The scale reaches the figure, so the bar is not cut short.
  expect(bar.textContent).toContain("27");
});

test("the usual month's steps as a table", () => {
  render(<MonthlyScreen monthly={monthly} />);
  const usual = within(panel("A usual month"));
  expect(usual.getByRole("button", { name: "Steps" }).getAttribute("aria-pressed")).toBe("true");
  fireEvent.click(usual.getByRole("button", { name: "Table" }));

  // The same six kinds of spending as rows, with income, left over, investments and cash growth.
  expect(usual.queryByRole("figure")).toBeNull();
  const table = usual.getByRole("table", { name: "A usual month, from income to what is left" });
  const rows = within(table)
    .getAllByRole("row")
    .slice(1)
    .map((row) => [...row.children].map((cell) => cell.textContent));
  expect(rows).toEqual([
    ["Income, scheduled", "$6,240"],
    ["Scheduled bills, essential", "−$2,450"],
    ["Everyday, essential", "−$720"],
    ["One-time, essential", "−$180"],
    ["Essentials covered", "$2,890"],
    ["Scheduled bills, discretionary", "−$310"],
    ["Everyday, discretionary", "−$561"],
    ["One-time, discretionary", "−$310"],
    ["Left over", "$1,709"],
    ["Moved to investments", "−$1,000"],
    ["Cash grows by", "+$709"],
  ]);

  fireEvent.click(usual.getByRole("button", { name: "Steps" }));
  expect(usual.getByRole("figure", { name: "A usual month, from income to what is left" })).toBeTruthy();
  expect(usual.queryByRole("table")).toBeNull();
});

test("small one-time costs show as one row below the large ones", () => {
  render(<MonthlyScreen monthly={monthly} />);
  const costs = within(panel("One-time costs"));
  expect(costs.getByText("31 in the last 12 months")).toBeTruthy();
  const table = costs.getByRole("table", { name: "One-time costs of the last 12 months" });
  const rows = within(table)
    .getAllByRole("row")
    .slice(1)
    .map((row) => [...row.children].map((cell) => cell.textContent));
  expect(rows).toEqual([
    ["14 Aug 2026", "Ridgeline Roofing", "Maintenance & repairs", "essential", "$1,860"],
    ["2 Jul 2026", "Coastline Air", "Travel & vacation", "discretionary", "$1,420"],
    ["21 Apr 2026", "Brightway Appliances", "Furniture & household", "discretionary", "$645"],
    ["14 payments", "Gifts", "Gifts", "discretionary", "$985"],
    ["9 payments", "Clothing", "Clothing", "discretionary", "$670"],
    ["5 payments", "Doctor & dentist", "Doctor & dentist", "essential", "$300"],
    ["12 months", "", "", "", "$5,880"],
  ]);
});

test("three months of history are named as such", () => {
  render(<MonthlyScreen monthly={monthlyThreeMonths} />);
  expect(figures()["One-time, set aside"]).toBe("$490a month, 3-month average");
  expect(within(panel("Each month")).getByText("3 months and 6 ahead")).toBeTruthy();
  expect(within(panel("A usual month")).getByText("last 3 months")).toBeTruthy();
  expect(within(panel("One-time costs")).getByText("10 in the last 3 months")).toBeTruthy();
});

test("with no whole month of history, one line says so", () => {
  render(<MonthlyScreen monthly={monthlyNoHistory} />);
  expect(screen.getByText("Not yet a whole month of history.")).toBeTruthy();
  expect(screen.queryByRole("figure")).toBeNull();
  expect(screen.queryByRole("table")).toBeNull();
});

test("names the loans whose payment was added as a bill", () => {
  render(<MonthlyScreen monthly={monthlyAddedLoan} />);
  expect(within(panel("A usual month")).getByText("Home Mortgage: payment added as a bill.")).toBeTruthy();
  cleanup();
  render(<MonthlyScreen monthly={monthly} />);
  expect(screen.queryByText(/payment added as a bill/)).toBeNull();
});
