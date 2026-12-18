// Requirement 11.27: the Overview shows the chosen period at a glance.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Overview } from "../api/client";
import { overviewMtd, overviewYear } from "../fixtures/sample";
import { OverviewScreen } from "./OverviewScreen";

afterEach(cleanup);

const usd = (minor: number) => ({ minor, currency: "USD" });

/** Six months on 13 December, from the longer-period sample. */
const sixMonths: Overview = {
  ...overviewYear,
  period: "6M",
  starts_on: "2026-07-01",
  net_worth_change: usd(2436000),
  spent: usd(1964540),
  usual_period: usd(1876180),
  income: usd(3485600),
  saved: usd(1521060),
  by_month: overviewYear.by_month!.slice(6),
};

function figures(): Record<string, string> {
  const terms = screen.getAllByRole("term");
  return Object.fromEntries(terms.map((term) => [term.textContent!, term.nextElementSibling!.textContent!]));
}

function headings(): string[] {
  return screen.getAllByRole("heading", { level: 2 }).map((heading) => heading.textContent!);
}

test("shows the period at a glance", () => {
  // MTD: net worth, spent so far, still to come, usual month, income so far and left at month end.
  const { unmount } = render(<OverviewScreen overview={overviewMtd} />);
  expect(Object.keys(figures())).toEqual([
    "Net worth",
    "Spent so far",
    "Still to come",
    "Usual month",
    "Income so far",
    "Left at month end",
  ]);
  expect(figures()["Spent so far"]).toContain("1 to 13 Dec");
  expect(headings()).toEqual(["Net worth", "Spending by group", "Coming up", "Transactions"]);
  const coming = within(screen.getByRole("table", { name: "Recurring items still to come this month" }));
  expect(coming.getAllByRole("row")).toHaveLength(1 + overviewMtd.coming_up!.length + 1);
  expect(coming.getByText("Tunebox")).toBeTruthy();
  expect(coming.getByText("17 Dec")).toBeTruthy();
  const latest = within(screen.getByRole("table", { name: "The latest transactions" }));
  expect(latest.getAllByRole("row")).toHaveLength(1 + 10);
  unmount();

  // 6M: net worth with its change since the period began, spent with its change against usual,
  // usual for the period, income and saved; spending by month in place of Coming up.
  render(<OverviewScreen overview={sixMonths} />);
  const shown = figures();
  expect(Object.keys(shown)).toEqual(["Net worth", "Spent", "Usual for the period", "Income", "Saved"]);
  expect(shown["Net worth"]).toContain("+$24,360 since 1 Jul");
  expect(shown["Spent"]).toContain("+4.7% against usual");
  expect(shown["Usual for the period"]).toContain("5 months and 13 days");
  expect(shown["Saved"]).toContain("43.6% of income");
  expect(headings()).toEqual(["Net worth", "Spending by group", "Spending by month", "Transactions"]);
  expect(screen.queryByText("Coming up")).toBeNull();
  // The groups total to what was spent, against the usual for the period.
  const groups = within(screen.getByRole("table", { name: "Spending by group against the usual for the period" }));
  const total = groups.getAllByRole("row").at(-1)!;
  expect(total.textContent).toContain("$19,645.40");
  expect(total.textContent).toContain("$18,761.80");
  // The account its balance was not given for is named (requirement 11.26).
  expect(shown["Net worth"]).toContain("leaves out Health Savings");
});

test("a group's name opens it", () => {
  const onOpenGroup = vi.fn();
  render(<OverviewScreen overview={overviewMtd} onOpenGroup={onOpenGroup} />);

  fireEvent.click(screen.getByRole("button", { name: "Food" }));

  expect(onOpenGroup).toHaveBeenCalledWith(overviewMtd.groups.find((group) => group.name === "Food")!.id);
});

test("a transfer still to come is listed but not counted in Coming up's sums", () => {
  const coming = overviewMtd.coming_up!;
  const transfer = {
    ...coming[1],
    vendor: "Payment to Rewards Card",
    direction: "out" as const,
    counts_as: "not_counted" as const,
    category: null,
    amount: usd(124074),
    a_year: null,
  };
  const into = coming.filter((item) => item.direction === "in").reduce((sum, item) => sum + item.amount.minor, 0);
  const out = coming.filter((item) => item.direction === "out").reduce((sum, item) => sum + item.amount.minor, 0);
  render(<OverviewScreen overview={{ ...overviewMtd, coming_up: [...coming, transfer] }} />);

  const table = screen.getByRole("table", { name: "Recurring items still to come this month" });
  expect(within(table).getByText("Payment to Rewards Card")).toBeTruthy();
  expect(within(table).getByText(/not counted/)).toBeTruthy();
  const net = within(table).getAllByRole("row").at(-1)!;
  const dollars = (minor: number) => (minor / 100).toLocaleString("en-US", { minimumFractionDigits: 2 });
  expect(net.textContent).toContain(dollars(into - out));
});

// overview-categories (#18): written in the build, test first.
test.todo("changes a category in the transactions list");
test.todo("marks and lists the transactions to sort");
