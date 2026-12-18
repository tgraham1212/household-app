// Requirements 11.20, 11.32, 11.33 and 11.34: the recurring items by rhythm with their due days,
// the figures across the top and the bills ahead by month.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Amount, Recurring, RecurringItem } from "../api/client";
import { recurring, recurringSorted } from "../fixtures/sample";
import { formatMoney } from "../format/money";
import { RecurringScreen } from "./RecurringScreen";

afterEach(cleanup);

test("groups items by how often they come", () => {
  const onMark = vi.fn();
  const { rerender } = render(<RecurringScreen recurring={recurring} onMark={onMark} />);

  // The rhythms, in order, each with its items.
  expect(screen.getAllByRole("heading", { level: 3 }).map((heading) => heading.textContent)).toEqual([
    "Every week",
    "Twice a month",
    "Every month",
    "Every three months",
  ]);
  const monthly = screen.getByRole("table", { name: "Recurring every month" });
  const power = within(monthly).getByRole("rowheader", { name: "City Power & Light" }).closest("tr");
  expect(power?.textContent).toBe(
    "City Power & LightElectricityabout −$112.40−$1,348.80",
  );

  // Vendors wait to be sorted: a "To sort (2)" list, each with Recurring and One-time.
  expect(screen.getByRole("heading", { name: "To sort (2)" })).toBeTruthy();
  const toSort = screen.getByRole("table", { name: "Vendors to sort as recurring or one-time" });
  const [pantry, fuel] = within(toSort).getAllByRole("row").slice(1);
  expect(pantry.textContent).toContain("About every week");
  fireEvent.click(within(pantry).getByRole("button", { name: "Recurring" }));
  fireEvent.click(within(fuel).getByRole("button", { name: "One-time" }));
  expect(onMark.mock.calls).toEqual([
    ["Corner Pantry", "recurring"],
    ["Northwind Fuel", "one_time"],
  ]);

  // A transfer: "not counted" in place of its amount over a year.
  const transfer = within(monthly).getByRole("rowheader", { name: "Transfer to Rainy Day Savings" }).closest("tr");
  expect(transfer?.lastElementChild?.textContent).toBe("not counted");

  // Nothing to sort: no to-sort list.
  rerender(<RecurringScreen recurring={recurringSorted} onMark={onMark} />);
  expect(screen.queryByRole("heading", { name: /To sort/ })).toBeNull();
  expect(screen.queryByRole("button", { name: "Recurring" })).toBeNull();
});

const usd = (minor: number): Amount => ({ minor, currency: "USD" });

/** A recurring item as the engine answers it, with the fields a test cares about. */
function item(vendor: string, counts_as: RecurringItem["counts_as"], minor: number, due: string[]): RecurringItem {
  const template = recurring.groups[0].items[0];
  return {
    ...template,
    vendor,
    counts_as,
    direction: counts_as === "income" ? "in" : "out",
    amount: usd(minor),
    a_year: counts_as === "not_counted" ? null : usd(minor * 12),
    due,
  };
}

const MONTHS = Array.from({ length: 12 }, (_, step) => new Date(Date.UTC(2026, 11 + step, 1)).toISOString().slice(0, 7));
const monthly = (day: string) => MONTHS.map((month) => `${month}-${day}`).filter((on) => on > "2026-12-13");

function answer(items: RecurringItem[], extra: Partial<Recurring> = {}): Recurring {
  return {
    ...recurring,
    to_sort: [],
    groups: [{ rhythm: "monthly", items }],
    months_ahead: MONTHS.map((month) => ({ month, bills: usd(0) })),
    ...extra,
  };
}

const dotsOf = (row: HTMLElement) => [...row.querySelectorAll("circle")];

test("shows what comes in, goes out and is due soon", () => {
  // 65.00 on 18 Dec and 1,612.47 on 2 Jan fall in the 30 days; 186.00 on 15 Jan does not.
  render(
    <RecurringScreen
      recurring={answer([], {
        in_a_month: usd(571237),
        out_a_month: usd(199544),
        bills: 12,
        due_soon: { amount: usd(167747), count: 2, through: "2027-01-12" },
      })}
      onMark={vi.fn()}
    />,
  );
  const figures = screen.getAllByRole("definition").map((figure) => figure.textContent);
  expect(figures).toEqual([
    `+${formatMoney(571237, "USD")}`,
    `${formatMoney(-199544, "USD")}12 bills`,
    formatMoney(571237 - 199544, "USD"),
    `${formatMoney(-167747, "USD")}2 bills, to 12 Jan`,
  ]);
  expect(screen.getByText("Due in the next 30 days")).toBeTruthy();
  expect(formatMoney(571237 - 199544, "USD")).toBe("$3,716.93");
});

test("draws each item's due days over 12 months", () => {
  const twiceMonthly = MONTHS.flatMap((month) => [`${month}-01`, `${month}-15`]).filter(
    (on) => on > "2026-12-13" && on <= "2027-11-30",
  );
  const rows = [
    item("Monthly bill", "spending", 6500, monthly("18")),
    item("Paycheck", "income", 285000, twiceMonthly),
    item("Yearly bill", "spending", 95000, ["2027-08-20"]),
    item("Transfer to savings", "not_counted", 40000, monthly("05")),
  ];
  render(<RecurringScreen recurring={answer(rows)} onMark={vi.fn()} />);
  const rowOf = (name: string) => screen.getByRole("rowheader", { name }).closest("tr") as HTMLElement;

  // A monthly bill: 12 dots, the first on 18 December 2026 and the last on 18 November 2027.
  const bill = dotsOf(rowOf("Monthly bill"));
  expect(bill).toHaveLength(12);
  expect([bill[0], bill[11]].map((dot) => dot.getAttribute("data-on"))).toEqual(["2026-12-18", "2027-11-18"]);

  // A paycheck twice a month: 23 dots from 15 December 2026 to 15 November 2027, drawn as money in.
  const paycheck = dotsOf(rowOf("Paycheck"));
  expect(paycheck).toHaveLength(23);
  expect([paycheck[0], paycheck[22]].map((dot) => dot.getAttribute("data-on"))).toEqual(["2026-12-15", "2027-11-15"]);
  expect(paycheck[0].closest("svg")?.getAttribute("data-kind")).toBe("in");

  // A yearly item: 1 dot, larger than the dots of a monthly bill.
  const yearly = dotsOf(rowOf("Yearly bill"));
  expect(yearly).toHaveLength(1);
  expect(yearly[0].getAttribute("data-on")).toBe("2027-08-20");
  const radius = (dot: Element) => Number(dot.getAttribute("r"));
  expect(radius(yearly[0])).toBeGreaterThan(radius(bill[0]));
  expect(radius(yearly[0])).toBeLessThanOrEqual(8);
  expect(radius(bill[0])).toBeGreaterThanOrEqual(2.5);

  // A transfer: hollow rings, apart from the filled dots of money in and of bills.
  const transfer = rowOf("Transfer to savings").querySelector("svg");
  expect(transfer?.getAttribute("data-kind")).toBe("transfer");
  expect(bill[0].closest("svg")?.getAttribute("data-kind")).toBe("bill");

  // One small drawing for each row, under 60 pixels tall, and the months across the heading.
  for (const svg of document.querySelectorAll("tbody svg")) expect(Number(svg.getAttribute("height"))).toBeLessThan(60);
  const heading = screen.getByRole("table", { name: "Recurring every month" }).querySelector("thead");
  expect(heading?.textContent).toContain("DecJanFebMarAprMayJunJulAugSepOctNov");
  expect(screen.getByText("A transfer, not counted")).toBeTruthy();
});

test("charts the bills ahead by month", () => {
  // A 65.00 bill every month and a 186.00 bill every three months, from January 2027.
  const bills = [6500, 25100, 6500, 6500, 25100, 6500, 6500, 25100, 6500, 6500, 25100, 6500];
  const { container } = render(
    <RecurringScreen
      recurring={answer([], { months_ahead: MONTHS.map((month, step) => ({ month, bills: usd(bills[step]) })) })}
      onMark={vi.fn()}
    />,
  );
  expect(screen.getByRole("heading", { name: "Bills ahead by month" })).toBeTruthy();
  const chart = container.querySelector('figure[aria-label="Bills ahead by month"]') as HTMLElement;
  expect(chart).toBeTruthy();
  for (const label of ["Dec", "Jan", "Apr", "Jul", "Oct", "Nov"]) expect(within(chart).getAllByText(label).length).toBeGreaterThan(0);
  // 12 columns; January, April, July and October are the tall ones.
  const heights = [...chart.querySelectorAll("svg rect[rx]")].map((bar) => Number(bar.getAttribute("height")));
  expect(heights).toHaveLength(12);
  const tall = heights.map((height, step) => (height > heights[0] ? MONTHS[step] : null)).filter(Boolean);
  expect(tall).toEqual(["2027-01", "2027-04", "2027-07", "2027-10"]);
});
