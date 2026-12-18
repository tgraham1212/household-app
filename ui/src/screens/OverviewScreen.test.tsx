// Requirement 11.27: the Overview shows the chosen period at a glance.

import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Overview } from "../api/client";
import { categoryChoices, overviewMtd, overviewYear, recentTransactions, toSortTransactions } from "../fixtures/sample";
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

// Requirements 11.38 and 11.39 (overview-categories, #18): categories changed in place,
// and the transactions to sort marked, counted and listed.

const GROUPS = categoryChoices.groups;
const idOf = (name: string) => GROUPS.flatMap((group) => group.categories).find((category) => category.name === name)!.id;

function drawPicking(overview: Overview = overviewMtd) {
  const onSave = vi.fn();
  const onReach = vi.fn(async () => 6);
  const view = render(<OverviewScreen overview={overview} groups={GROUPS} onReach={onReach} onSave={onSave} />);
  return { onSave, onReach, view };
}

const latestTable = () => screen.getByRole("table", { name: /The latest transactions|still to sort/ });
const pickerOf = (vendor: string) => within(latestTable()).getByRole("button", { name: new RegExp(`^Category of ${vendor}`) });

test("changes a category in the transactions list", async () => {
  const { onSave, onReach } = drawPicking();
  const noodles = recentTransactions.find((row) => row.vendor === "Noodle Garden")!;

  // Changed once: Noodle Garden, in Dining out, to Groceries.
  expect(pickerOf("Noodle Garden").textContent).toContain("Dining out");
  fireEvent.click(pickerOf("Noodle Garden"));
  expect(screen.getByRole("checkbox", { name: "Every time for Noodle Garden" })).toBeTruthy();
  fireEvent.click(screen.getByRole("option", { name: "Groceries" }));
  expect(onSave).toHaveBeenCalledTimes(1);
  expect(onSave).toHaveBeenLastCalledWith(noodles.id, idOf("Groceries"), false);

  // Changed every time: ticked, the list says how far it reaches before the pick.
  fireEvent.click(pickerOf("Noodle Garden"));
  await act(async () => fireEvent.click(screen.getByRole("checkbox", { name: "Every time for Noodle Garden" })));
  expect(onReach).toHaveBeenLastCalledWith(noodles.id, idOf("Dining out"));
  expect(screen.getByText("6 other transactions change too")).toBeTruthy();
  fireEvent.click(screen.getByRole("option", { name: "Dining out" }));
  expect(onSave).toHaveBeenLastCalledWith(noodles.id, idOf("Dining out"), true);

  // Closed without a pick: nothing saved, the focus back on the control.
  onSave.mockClear();
  fireEvent.keyDown(pickerOf("Noodle Garden"), { key: "ArrowDown" });
  fireEvent.keyDown(screen.getByRole("listbox"), { key: "ArrowDown" });
  fireEvent.keyDown(screen.getByRole("listbox"), { key: "Escape" });
  expect(screen.queryByRole("listbox")).toBeNull();
  expect(onSave).not.toHaveBeenCalled();
  expect(document.activeElement).toBe(pickerOf("Noodle Garden"));

  // A transaction to sort asks for a category; "To sort" is not a choice.
  expect(pickerOf("Corner Pantry, 9 Dec 2026").textContent).toContain("Choose a category");
  fireEvent.click(pickerOf("Corner Pantry, 9 Dec 2026"));
  expect(screen.queryByRole("option", { name: /To sort/ })).toBeNull();
});

test("marks and lists the transactions to sort", () => {
  const { onSave, view } = drawPicking();
  const rows = () => within(latestTable()).getAllByRole("row").slice(1);
  const described = () => rows().map((row) => within(row).getByRole("rowheader").textContent);

  // Some to sort: counted in the note, their rows marked, "Only to sort" offered.
  expect(screen.getByText("10 most recent, 3 to sort")).toBeTruthy();
  const marked = rows().filter((row) => row.hasAttribute("data-marked"));
  expect(marked.map((row) => within(row).getByRole("rowheader").textContent)).toEqual(["Corner Pantry"]);
  expect(rows().filter((row) => row.textContent?.includes("Choose a category"))).toEqual(marked);

  // Only to sort: the 3 still to sort, newest first.
  fireEvent.click(screen.getByRole("checkbox", { name: "Only to sort" }));
  expect(described()).toEqual(toSortTransactions.map((row) => row.description));
  expect(rows().every((row) => row.hasAttribute("data-marked"))).toBe(true);

  // A save there: the focus goes to the next row's control once the new answer is in.
  const [first, second, third] = toSortTransactions;
  fireEvent.click(pickerOf("Bigbox Superstore"));
  fireEvent.click(screen.getByRole("option", { name: "Furniture & household" }));
  expect(onSave).toHaveBeenLastCalledWith(second.id, idOf("Furniture & household"), false);
  const twoLeft: Overview = { ...overviewMtd, to_sort_count: 2, latest_to_sort: [first, third] };
  view.rerender(<OverviewScreen overview={twoLeft} groups={GROUPS} onReach={vi.fn()} onSave={onSave} />);
  expect(screen.getByText("10 most recent, 2 to sort")).toBeTruthy();
  expect(described()).toEqual([first.description, third.description]);
  expect(document.activeElement).toBe(pickerOf(third.vendor));

  // The last one sorted: no count, no "Only to sort", the 10 latest again.
  const sortedNow = recentTransactions.map((row) => (row.category ? row : { ...row, category: recentTransactions[0].category }));
  const none: Overview = { ...overviewMtd, latest: sortedNow, to_sort_count: 0, latest_to_sort: [] };
  view.rerender(<OverviewScreen overview={none} groups={GROUPS} onReach={vi.fn()} onSave={onSave} />);
  expect(screen.getByText("10 most recent")).toBeTruthy();
  expect(screen.queryByRole("checkbox", { name: "Only to sort" })).toBeNull();
  expect(rows()).toHaveLength(10);
  expect(rows().some((row) => row.hasAttribute("data-marked"))).toBe(false);
});
