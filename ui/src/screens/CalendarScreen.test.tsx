// Requirement 11.16: the calendar shows spending by day.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { CalendarMonth } from "../api/client";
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
test.todo("lists the chosen day by group");
test.todo("marks money in and bills to come");
test.todo("compares the month with a usual month");
