// Requirement 11.16: the calendar shows spending by day.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { CalendarMonth } from "../api/client";
import { calendarMonth } from "../fixtures/sample";
import { formatMoney } from "../format/money";
import { CalendarScreen, CalendarStepper } from "./CalendarScreen";

afterEach(cleanup);

const usd = (minor: number) => ({ minor, currency: "USD" });

// November 2026, a whole month before today: an invented amount each day, none on Sundays.
const november: CalendarMonth = {
  month: "2026-11",
  today: "2026-12-13",
  days: Array.from({ length: 30 }, (_, index) => ({
    on: `2026-11-${String(index + 1).padStart(2, "0")}`,
    spent: usd(index % 7 === 0 ? 0 : 1000 + index * 137),
    groups: [],
    to_sort: usd(0),
    income: usd(0),
    due: 0,
  })),
  total: usd(0),
  before: "2026-10",
  after: "2026-12",
  history_begins_on: "2025-06-14",
  transactions: [],
  groups: [],
  usual_month: null,
  usual_rests_on: 0,
  usual_to_day: null,
  through: "2026-11-30",
  still_to_come: null,
};
november.total = usd(november.days.reduce((sum, day) => sum + day.spent.minor, 0));

test("shows each day's spending", () => {
  const { container } = render(<CalendarScreen month={november} />);

  // Each of its 30 days shows that day's spending.
  const cells = container.querySelectorAll("td[data-day]");
  expect(cells).toHaveLength(30);
  november.days.forEach((day, index) => {
    const cell = cells[index] as HTMLElement;
    expect(cell.getAttribute("data-day")).toBe(day.on);
    expect(cell.textContent).toBe(`${index + 1}${formatMoney(day.spent.minor, "USD")}`);
  });
  // 1 November 2026 is a Sunday, so the month begins in the first column.
  const firstWeek = within(screen.getByRole("table")).getAllByRole("row")[1];
  expect(within(firstWeek).getAllByRole("cell")[0].getAttribute("data-day")).toBe("2026-11-01");

  // The month's total is shown once with the days (the chart beside them ends on it too).
  const days = screen.getByRole("region", { name: "November 2026" });
  expect(within(days).getAllByText(formatMoney(november.total.minor, "USD"))).toHaveLength(1);

  // Choosing a day is a real button inside its cell, reachable by keyboard.
  const buttons = within(days).getAllByRole("button");
  expect(buttons).toHaveLength(30);
  expect(buttons[0].closest("td")).toBe(cells[0]);
  expect(buttons[0].tabIndex).toBe(0);
  // No colour legend under the month.
  expect(within(days).queryByRole("list")).toBeNull();
});

test("a day's bar is split by spending group, in each group's colour", () => {
  // 5 December holds 120.00 of Food (first group) and 40.00 of Transportation (second), and 10.00 to sort.
  const day = { ...november.days[4], on: "2026-11-05", spent: usd(17000), groups: [{ group_id: 7, spent: usd(12000) }, { group_id: 9, spent: usd(4000) }], to_sort: usd(1000) };
  const month: CalendarMonth = {
    ...november,
    days: november.days.map((each, index) => (index === 4 ? day : each)),
    groups: [{ id: 7, name: "Food" }, { id: 9, name: "Transportation" }],
  };
  const { container } = render(<CalendarScreen month={month} />);
  const parts = [...container.querySelectorAll('td[data-day="2026-11-05"] [data-part]')] as HTMLElement[];
  expect(parts.map((part) => part.getAttribute("data-color"))).toEqual(["category-1", "category-2", "mark-muted"]);
  // Widths follow the money: 3 to 1 between the groups.
  expect(parts.map((part) => part.style.flexGrow)).toEqual(["12000", "4000", "1000"]);
});

test("days still to come show no spending, and the stepper stops at this month", () => {
  const december: CalendarMonth = {
    ...november,
    month: "2026-12",
    days: Array.from({ length: 31 }, (_, index) => ({
      on: `2026-12-${String(index + 1).padStart(2, "0")}`,
      spent: usd(index < 13 ? 500 : 0),
      groups: [],
      to_sort: usd(0),
      income: usd(0),
      due: 0,
    })),
    total: usd(13 * 500),
    before: "2026-11",
    after: "2027-01",
  };
  const { container } = render(<CalendarScreen month={december} />);
  const later = container.querySelector('td[data-day="2026-12-14"]') as HTMLElement;
  expect(later.textContent).toBe("14");
  expect(screen.getByText(/spent so far/)).toBeTruthy();

  const onChoose = vi.fn();
  render(<CalendarStepper month={december} onChoose={onChoose} />);
  expect((screen.getByRole("button", { name: "Next month" }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Previous month" }));
  expect(onChoose).toHaveBeenCalledWith("2026-11");
});

// Requirements 11.29 to 11.31, written test first by the calendar piece of cash-flow-views.
const cell = (container: HTMLElement, on: string) => container.querySelector(`td[data-day="${on}"]`) as HTMLElement;

test("marks money in and bills to come", () => {
  const { container } = render(<CalendarScreen month={calendarMonth} />);

  // A paycheck of 2,940.00 arrived on 1 December: shown as money in, apart from the spending.
  expect(cell(container, "2026-12-01").textContent).toContain("+$2,940.00 in");
  expect(cell(container, "2026-12-02").textContent).not.toContain(" in");

  // Items next due after today (the 13th) show "N due"; no day up to the 13th does.
  const dueDays = calendarMonth.days.filter((day) => day.due > 0);
  expect(dueDays.length).toBeGreaterThan(0);
  for (const day of dueDays) expect(cell(container, day.on).textContent).toContain(`${day.due} due`);
  for (let on = 1; on <= 13; on++) {
    expect(cell(container, `2026-12-${String(on).padStart(2, "0")}`).textContent).not.toContain("due");
  }
  // A day after today with nothing due shows its number alone.
  expect(cell(container, "2026-12-14").textContent).toBe("14");
});

const heading = (list: HTMLElement) =>
  [...list.querySelectorAll("[data-heading]")].map((row) => row.getAttribute("data-heading"));

test("lists the chosen day by group", () => {
  const { container } = render(<CalendarScreen month={calendarMonth} />);
  const panel = () => container.querySelector("[data-day-list]") as HTMLElement;

  // At first, the latest day with a transaction: 12 December, the day before today.
  expect(within(panel()).getByRole("heading", { name: "Saturday 12 December" })).toBeTruthy();
  expect(panel().textContent).toContain("1 transaction, by group");

  // The busy Saturday: 14 transactions, 13 of them spending in groups, and a transfer.
  fireEvent.click(within(cell(container, "2026-12-05")).getByRole("button"));
  expect(within(panel()).getByRole("heading", { name: "Saturday 5 December" })).toBeTruthy();
  expect(panel().textContent).toContain("14 transactions, by group");

  const day = calendarMonth.transactions.filter((transaction) => transaction.posted_on === "2026-12-05");
  expect(day).toHaveLength(14);
  const spendingGroups = calendarMonth.groups.filter((group) =>
    day.some((transaction) => transaction.counts_as === "spending" && transaction.group_id === group.id),
  );
  expect(spendingGroups.length).toBe(4);
  // The groups come in the owner's order, then "Not counted: transfers" last.
  expect(heading(panel())).toEqual([...spendingGroups.map((group) => group.name), "Not counted: transfers"]);

  // Each group carries its colour by its place in the owner's order, and its subtotal.
  for (const group of spendingGroups) {
    const row = panel().querySelector(`[data-heading="${group.name}"]`) as HTMLElement;
    const place = calendarMonth.groups.indexOf(group);
    expect(row.querySelector("[data-color]")?.getAttribute("data-color")).toBe(`category-${place + 1}`);
    const subtotal = day
      .filter((transaction) => transaction.group_id === group.id && transaction.counts_as === "spending")
      .reduce((total, transaction) => total + (transaction.amount?.minor ?? 0), 0);
    expect(row.textContent).toContain(formatMoney(subtotal, "USD"));
  }
  // Every purchase is listed with its description and category, and the transfer is there too.
  for (const transaction of day) expect(within(panel()).getAllByText(transaction.description).length).toBeGreaterThan(0);

  // The foot gives the day's spending.
  const foot = panel().querySelector("tfoot") as HTMLElement;
  expect(foot.textContent).toBe(`Spent${formatMoney(-calendarMonth.days[4].spent.minor, "USD")}`);

  // A day with nothing says so in one line.
  fireEvent.click(within(cell(container, "2026-12-03")).getByRole("button"));
  expect(within(panel()).getByRole("heading", { name: "Thursday 3 December" })).toBeTruthy();
  expect(within(panel()).getByText("No transactions this day.")).toBeTruthy();
  expect(heading(panel())).toEqual([]);

  // The chosen day is marked on its button, and only that one.
  expect(cell(container, "2026-12-03").querySelector("button")?.getAttribute("aria-pressed")).toBe("true");
  expect(container.querySelectorAll('button[aria-pressed="true"]')).toHaveLength(1);
});

test("lists money in after spending and to sort between", () => {
  const { container } = render(<CalendarScreen month={calendarMonth} />);
  const panel = container.querySelector("[data-day-list]") as HTMLElement;
  // 1 December: the paycheck is money in; no spending groups.
  fireEvent.click(within(cell(container, "2026-12-01")).getByRole("button"));
  expect(heading(panel)).toEqual(["Money in"]);
  // 9 December holds a purchase not yet in a category.
  fireEvent.click(within(cell(container, "2026-12-09")).getByRole("button"));
  expect(heading(panel)).toEqual(["To sort"]);
});

const usual = calendarMonth.usual_month!;

test("compares the month with a usual month", () => {
  const { container } = render(<CalendarScreen month={calendarMonth} />);
  const figure = (label: string) => within(container.querySelector("dl") as HTMLElement).getByText(label).closest("div") as HTMLElement;

  // Partway through December: spent so far against the usual month spread evenly by day.
  expect(figure("Spent so far").textContent).toContain(formatMoney(calendarMonth.total.minor, "USD"));
  expect(figure("Spent so far").textContent).toContain("1 to 13 Dec");
  const byNow = calendarMonth.usual_to_day![12].minor;
  expect(figure("Usual by now").textContent).toContain(formatMoney(byNow, "USD"));
  expect(figure("Usual by now").textContent).toContain(`a usual month ${formatMoney(usual.minor, "USD")}`);
  // The biggest day, with its date: the mortgage on Wednesday 2 December.
  const biggest = [...calendarMonth.days].sort((a, b) => b.spent.minor - a.spent.minor)[0];
  expect(biggest.on).toBe("2026-12-02");
  expect(figure("Biggest day").textContent).toContain(formatMoney(biggest.spent.minor, "USD"));
  expect(figure("Biggest day").textContent).toContain("Wed 2 Dec");
  // Still to come, with the number of bills due.
  const due = calendarMonth.days.reduce((total, day) => total + day.due, 0);
  expect(figure("Still to come").textContent).toContain(formatMoney(calendarMonth.still_to_come!.minor, "USD"));
  expect(figure("Still to come").textContent).toContain(`${due} bills to 31 Dec`);

  // The chart adds up spending through today against the usual line, which ends on the whole usual month.
  const chart = container.querySelector('figure[aria-label="Spending added up by day, December 2026"]') as HTMLElement;
  expect(chart.textContent).toContain("usual month");
  expect(chart.textContent).toContain(formatMoney(calendarMonth.total.minor, "USD"));
  expect(calendarMonth.usual_to_day![30].minor).toBe(usual.minor);
  expect(screen.queryByText(/not yet a whole month/i)).toBeNull();
});

test("a past month shows its whole spending against the whole usual month, and nothing to come", () => {
  const past: CalendarMonth = {
    ...november,
    usual_month: usd(300000),
    usual_rests_on: 11,
    usual_to_day: november.days.map((_, index) => usd(Math.round((300000 * (index + 1)) / 30))),
  };
  const { container } = render(<CalendarScreen month={past} />);
  const figure = (label: string) => within(container.querySelector("dl") as HTMLElement).getByText(label).closest("div") as HTMLElement;
  expect(screen.queryByText("Spent so far")).toBeNull();
  expect(figure("Spent").textContent).toContain(formatMoney(past.total.minor, "USD"));
  expect(figure("Spent").textContent).toContain("1 to 30 Nov");
  expect(figure("Usual by now").textContent).toContain(formatMoney(300000, "USD"));
  expect(screen.queryByText("Still to come")).toBeNull();
});

test("with no usual month, no usual figure or line is shown and the view says why", () => {
  const { container } = render(<CalendarScreen month={november} />);
  expect(screen.queryByText("Usual by now")).toBeNull();
  expect(container.textContent).not.toContain("usual month");
  expect(screen.getByText("Not yet a whole month of history.")).toBeTruthy();
  // The spending is still added up.
  expect(container.querySelector('figure[aria-label="Spending added up by day, November 2026"]')).toBeTruthy();
});
